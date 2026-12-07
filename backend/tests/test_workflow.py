import os

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.models import AgentRun, Patch, Task
from app.database.session import get_engine
from app.llm.providers.mock_provider import MockGateway
from app.orchestration.graph import Workflow
from app.repository.manager import repository_root
from tests.test_repositories import archive, identity

ORIGINAL = "def divide(numerator, denominator):\n    return numerator / denominator\n"
FIXED = (
    "def divide(numerator, denominator):\n"
    "    return numerator / denominator if denominator else 0\n"
)


def fixture_gateway():
    def changes(text):
        return {
            "changes": [
                {
                    "path": "calc.py",
                    "before": ORIGINAL,
                    "after": text,
                    "explanation": "Test-only proposed repair",
                }
            ],
            "explanation": "Test-only repair",
            "risks": [],
        }

    return MockGateway(
        {
            "requirements": [
                {
                    "summary": "Handle zero denominator",
                    "acceptance_criteria": ["Zero returns zero"],
                    "edge_cases": ["zero"],
                    "clarification": None,
                }
            ],
            "bug_detection": [
                {
                    "findings": [
                        {
                            "path": "calc.py",
                            "line": 2,
                            "severity": "major",
                            "confidence": 0.9,
                            "status": "suspected",
                            "description": "Zero division",
                            "evidence": "return numerator / denominator",
                        }
                    ]
                }
            ],
            "root_cause": [
                {
                    "explanation": "No guard on denominator",
                    "evidence": ["calc.py:2"],
                    "repair_strategy": "Guard zero",
                }
            ],
            "code_repair": [
                changes(ORIGINAL + "# First test-only ineffective patch\n"),
                changes(FIXED),
            ],
            "testing": [
                {
                    "content": (
                        "from calc import divide\n\ndef test_zero():\n"
                        "    assert divide(5, 0) == 0\n"
                    ),
                    "covered_criteria": ["Zero returns zero"],
                    "explanation": "Check zero denominator",
                }
            ],
            "verification": [
                {
                    "recommendation": "accept",
                    "requirement_results": ["Zero returns zero"],
                    "critical_security_issue": False,
                    "findings": [],
                    "evidence": ["actual sandbox results"],
                }
            ],
        }
    )


@pytest.mark.skipif(
    os.environ.get("RUN_SANDBOX_TESTS") != "1", reason="Opt-in Docker workflow integration"
)
def test_real_sandbox_feedback_retries_and_independent_verification(client, tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "workspace_root", tmp_path)
    owner = identity(client)
    project = client.post(
        "/api/v1/projects", json={"name": "Workflow fixture"}, headers=owner
    ).json()
    source = {
        "calc.py": ORIGINAL,
        "test_calc.py": (
            "from calc import divide\n\ndef test_normal():\n"
            "    assert divide(8, 2) == 4\n\ndef test_zero():\n"
            "    assert divide(5, 0) == 0\n"
        ),
    }
    repo = client.post(
        f"/api/v1/projects/{project['id']}/upload",
        files={"file": ("repo.zip", archive(source))},
        headers=owner,
    ).json()
    import uuid

    with Session(get_engine()) as db:
        task = Task(
            project_id=uuid.UUID(project["id"]),
            repository_id=uuid.UUID(repo["id"]),
            type="bug_fix",
            description="Return zero on denominator zero",
            autonomy="repair_with_approval",
            status="running",
            max_attempts=3,
        )
        db.add(task)
        db.commit()
        state = Workflow(db, task, fixture_gateway()).run()
        assert state["status"] == "awaiting_approval"
        assert state["attempt"] == 2
        assert state["feedback"][0]["blockers"]
        assert state["results"]["existing_tests"]["counts"]["passed"] == 2
        assert state["verification"]["available_weight"] == 85
        patches = list(
            db.scalars(select(Patch).where(Patch.task_id == task.id).order_by(Patch.version))
        )
        assert [patch.status for patch in patches] == ["failed", "verified"]
        assert (
            repository_root(task.project_id, task.repository_id) / "calc.py"
        ).read_text() == ORIGINAL
        runs = list(db.scalars(select(AgentRun).where(AgentRun.task_id == task.id)))
        assert len({run.role for run in runs}) == 8
        assert sorted(run.attempt for run in runs if run.role == "code_repair") == [1, 2]
        response = client.get(f"/api/v1/tasks/{task.id}/report", headers=owner)
        assert response.status_code == 200
        assert len(response.json()["test_runs"]) == 12
        assert response.json()["state"]["execution_mode"] == "mock"
        terminal_events = client.get(f"/api/v1/tasks/{task.id}/events", headers=owner)
        assert terminal_events.status_code == 200
        assert "event: workflow" in terminal_events.text
        replay = client.get(
            f"/api/v1/tasks/{task.id}/events", headers={**owner, "Last-Event-ID": "999999"}
        )
        assert "event: workflow" not in replay.text
        failed, verified = patches
        rejected = client.post(
            f"/api/v1/patches/{failed.id}/approve",
            headers=owner,
            json={"expected_digest": failed.patch_digest, "expected_revision": failed.base_digest},
        )
        assert rejected.status_code == 409
        other = identity(client)
        assert client.get(f"/api/v1/tasks/{task.id}", headers=other).status_code == 404
        assert client.get(f"/api/v1/patches/{verified.id}", headers=other).status_code == 404
        applied = client.post(
            f"/api/v1/patches/{verified.id}/approve",
            headers=owner,
            json={
                "expected_digest": verified.patch_digest,
                "expected_revision": verified.base_digest,
            },
        )
        assert applied.status_code == 200, applied.text
        viewed = client.get(
            f"/api/v1/projects/{project['id']}/files", headers=owner, params={"path": "calc.py"}
        )
        assert viewed.json()["content"] == FIXED
        assert (
            repository_root(task.project_id, task.repository_id) / "calc.py"
        ).read_text() == ORIGINAL
        restored = client.post(
            f"/api/v1/patches/{verified.id}/rollback",
            headers=owner,
            json={"expected_applied_revision": applied.json()["revision"]},
        )
        assert restored.status_code == 200, restored.text
        assert (
            client.get(
                f"/api/v1/projects/{project['id']}/files", headers=owner, params={"path": "calc.py"}
            ).json()["content"]
            == ORIGINAL
        )
