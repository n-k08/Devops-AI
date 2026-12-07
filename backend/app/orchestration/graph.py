import copy
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from langgraph.graph import END, START, StateGraph
from sqlalchemy import func, select

from app.agents.bug_detection import BugDetectionAgent
from app.agents.code_repair import CodeRepairAgent
from app.agents.codebase_understanding import CodebaseAgent
from app.agents.requirement_analysis import RequirementAgent
from app.agents.root_cause_analysis import RootCauseAgent
from app.agents.supervisor import SupervisorAgent
from app.agents.testing import TestingAgent
from app.agents.verification import VerificationAgent, evaluate_evidence
from app.database.models import (
    AgentMessage,
    AgentRun,
    Bug,
    CodeReview,
    ExecutionLog,
    LLMUsage,
    MemoryItem,
    Patch,
    TaskEvent,
    TestRun,
)
from app.debugging.patch_validator import validate_and_diff
from app.orchestration.state import WorkflowState
from app.repository.manager import remove_managed, repository_root
from app.sandbox.docker_manager import run_operation
from app.schemas.engineering import Repair

ROLES = [
    "supervisor",
    "requirements",
    "codebase",
    "bug_detection",
    "root_cause",
    "code_repair",
    "testing",
    "verification",
]


def event(db, task, kind, data):
    sequence = (
        db.scalar(select(func.max(TaskEvent.sequence)).where(TaskEvent.task_id == task.id)) or 0
    ) + 1
    db.add(TaskEvent(task_id=task.id, sequence=sequence, payload={"type": kind, "data": data}))


def compact(value):
    result = copy.deepcopy(value)
    if "codebase" in result:
        for metadata in result["codebase"].get("files", {}).values():
            metadata.pop("source", None)
    return result


class Workflow:
    def __init__(self, db, task, gateway, *, runner=run_operation):
        self.db, self.task, self.gateway, self.runner = db, task, gateway, runner
        self.root = repository_root(task.project_id, task.repository_id)
        self.plan = SupervisorAgent().run(task)

    def node(self, role, action):
        def execute(state):
            start_usage = len(self.gateway.usage)
            run = AgentRun(
                task_id=self.task.id,
                role=role,
                attempt=state.get("attempt", 0)
                + (1 if role in ("root_cause", "code_repair") else 0),
                status="running",
                started_at=datetime.now(UTC),
            )
            self.db.add(run)
            event(self.db, self.task, "agent", {"role": role, "status": "running"})
            self.db.commit()
            try:
                output = action(state)
                run.output = compact(output)
                run.status = "completed"
                run.completed_at = datetime.now(UTC)
                self.task.attempt = output.get("attempt", state.get("attempt", 0))
                self.task.state = compact({**state, **output})
                for usage in self.gateway.usage[start_usage:]:
                    self.db.add(
                        LLMUsage(
                            task_id=self.task.id, agent_run_id=run.id, usage=usage.model_dump()
                        )
                    )
                self.db.add(
                    AgentMessage(
                        task_id=self.task.id,
                        agent_run_id=run.id,
                        payload={"role": role, "status": "completed", "output_keys": list(output)},
                    )
                )
                if role == "verification":
                    self.db.add(
                        CodeReview(
                            task_id=self.task.id,
                            patch_id=output.get("patch_id") or state.get("patch_id"),
                            verifier_run_id=run.id,
                            result=output.get("verification", {}),
                        )
                    )
                event(self.db, self.task, "agent", {"role": role, "status": "completed"})
                self.db.commit()
                return output
            except Exception as error:
                self.db.rollback()
                run = self.db.get(AgentRun, run.id)
                run.status, run.completed_at = "failed", datetime.now(UTC)
                run.output = {"error": type(error).__name__}
                self.db.commit()
                raise

        return execute

    def context(self, state, *, independent=False):
        keys = ["description", "task_type", "requirements", "codebase", "memory_references"]
        if not independent:
            keys += ["findings", "root_cause", "feedback"]
        return {key: state[key] for key in keys if key in state}

    def requirements(self, state):
        result = RequirementAgent().run(self.gateway, self.context(state))
        return {
            "requirements": result,
            "status": "awaiting_clarification" if result["clarification"] else "running",
        }

    def codebase(self, state):
        result = CodebaseAgent().run(self.root)
        if not result["files"]:
            raise ValueError("No supported Python source files were found within analysis limits")
        return {"codebase": result}

    def detection(self, state):
        result = BugDetectionAgent().run(self.gateway, self.context(state))
        for finding in result["findings"]:
            source = state["codebase"]["files"].get(finding["path"], {}).get("source", "")
            lines = source.splitlines()
            if finding["line"] > len(lines) or finding["evidence"] not in source:
                raise ValueError("Bug finding lacks matching source evidence")
            # A model assertion alone cannot establish a confirmed bug.
            finding["status"] = "suspected"
            self.db.add(Bug(task_id=self.task.id, finding=finding))
        return {"findings": result}

    def root_cause(self, state):
        return {"root_cause": RootCauseAgent().run(self.gateway, self.context(state))}

    def repair(self, state):
        attempt = state.get("attempt", 0) + 1
        result = CodeRepairAgent().run(self.gateway, self.context(state))
        try:
            diff, digest = validate_and_diff(
                Repair.model_validate(result), state["codebase"]["files"]
            )
        except ValueError as error:
            return self.invalid_attempt(state, attempt, str(error))
        previous = self.db.scalar(
            select(Patch).where(Patch.task_id == self.task.id, Patch.patch_digest == digest)
        )
        if previous:
            return self.invalid_attempt(state, attempt, "Repeated an earlier unsuccessful patch")
        from app.database.models import Repository

        repo = self.db.get(Repository, self.task.repository_id)
        patch = Patch(
            task_id=self.task.id,
            version=attempt,
            base_digest=repo.revision,
            patch_digest=digest,
            unified_diff=diff,
            files=result["changes"],
            explanation=result["explanation"],
        )
        self.db.add(patch)
        self.db.flush()
        return {
            "repair": result,
            "patch_id": str(patch.id),
            "attempt": attempt,
            "results": {},
            "verification": {},
        }

    def invalid_attempt(self, state, attempt, reason):
        return {
            "attempt": attempt,
            "patch_id": "",
            "feedback": state.get("feedback", [])
            + [{"attempt": attempt, "patch_validation_error": reason}],
            "status": "human_intervention" if attempt >= self.task.max_attempts else "running",
        }

    def testing(self, state):
        generated = TestingAgent().run(self.gateway, self.context(state, independent=True))
        if not generated["content"].strip():
            raise ValueError("No focused regression test was generated")
        from app.core.config import get_settings

        workspace = get_settings().workspace_root.resolve()
        workspace.mkdir(parents=True, exist_ok=True)
        temporary = Path(tempfile.mkdtemp(prefix="task-", dir=workspace))
        results = {}
        try:
            original, patched = temporary / "original", temporary / "patched"
            shutil.copytree(self.root, original)
            shutil.copytree(self.root, patched)
            for root in (original, patched):
                tests = root / ".devopsai_tests"
                if tests.exists():
                    raise ValueError("Reserved regression-test directory already exists")
                tests.mkdir()
                (tests / "test_regression.py").write_text(
                    generated["content"], encoding="utf-8", newline=""
                )
            for change in state["repair"]["changes"]:
                (patched / change["path"]).write_text(change["after"], encoding="utf-8", newline="")
            operations = [
                ("baseline_existing", original, "existing_tests"),
                ("baseline_regression", original, "regression_tests"),
                ("compile", patched, "compile"),
                ("existing_tests", patched, "existing_tests"),
                ("regression_tests", patched, "regression_tests"),
                ("lint", patched, "lint"),
            ]
            for category, root, operation in operations:
                result = self.runner(root, operation)
                results[category] = result
                record = TestRun(
                    task_id=self.task.id,
                    patch_id=state["patch_id"],
                    category=category,
                    result=result,
                )
                self.db.add(record)
                self.db.flush()
                self.db.add(
                    ExecutionLog(
                        task_id=self.task.id,
                        test_run_id=record.id,
                        text=(result["stdout"] + "\n" + result["stderr"])[:262144],
                    )
                )
                self.db.commit()
        finally:
            remove_managed(temporary)
        patch = self.db.get(Patch, state["patch_id"])
        patch.status = "tested"
        return {"results": results, "generated_tests": generated}

    def verify(self, state):
        context = self.context(state, independent=True)
        context.update(
            {
                "patch": state.get("repair"),
                "actual_execution_results": state.get("results", {}),
                "generated_tests": state.get("generated_tests"),
            }
        )
        review = VerificationAgent().run(self.gateway, context)
        if self.plan["analysis_only"]:
            return {
                "verification": {"status": "analysis_reviewed", "independent_review": review},
                "status": "completed",
            }
        result = evaluate_evidence(state["results"], review)
        patch = self.db.get(Patch, state["patch_id"])
        patch.status = "verified" if result["status"] == "verified" else "failed"
        feedback = state.get("feedback", []) + [
            {
                "attempt": state["attempt"],
                "results": state["results"],
                "blockers": result["blockers"],
            }
        ]
        return {
            "verification": result,
            "feedback": feedback,
            "status": "awaiting_approval"
            if result["status"] == "verified"
            else "human_intervention"
            if state["attempt"] >= self.task.max_attempts
            else "running",
        }

    def build(self):
        graph = StateGraph(WorkflowState)
        actions = {
            "supervisor": lambda state: {"status": "running", "plan": self.plan},
            "requirements": self.requirements,
            "codebase": self.codebase,
            "bug_detection": self.detection,
            "root_cause": self.root_cause,
            "code_repair": self.repair,
            "testing": self.testing,
            "verification": self.verify,
        }
        for role, action in actions.items():
            graph.add_node(role, self.node(role, action))
        graph.add_edge(START, "supervisor")
        graph.add_edge("supervisor", "requirements")
        graph.add_conditional_edges(
            "requirements",
            lambda state: END if state["status"] == "awaiting_clarification" else "codebase",
        )
        graph.add_conditional_edges(
            "codebase",
            lambda state: (
                "verification"
                if self.task.type == "explanation"
                else "bug_detection"
                if self.task.type in ("bug_fix", "review")
                else "verification"
                if self.plan["analysis_only"]
                else "code_repair"
            ),
        )
        graph.add_edge("bug_detection", "root_cause")
        graph.add_conditional_edges(
            "root_cause",
            lambda state: "verification" if self.plan["analysis_only"] else "code_repair",
        )
        graph.add_conditional_edges(
            "code_repair",
            lambda state: (
                "testing"
                if state.get("patch_id")
                else END
                if state["status"] == "human_intervention"
                else "root_cause"
            ),
        )
        graph.add_edge("testing", "verification")
        graph.add_conditional_edges(
            "verification", lambda state: "root_cause" if state["status"] == "running" else END
        )
        return graph.compile()

    def run(self):
        from app.memory.retrieval import retrieve

        initial = {
            "memory_references": retrieve(self.db, self.task.project_id, self.task.description),
            "execution_mode": "live" if hasattr(self.gateway, "config") else "mock",
            "task_id": str(self.task.id),
            "project_id": str(self.task.project_id),
            "description": self.task.description,
            "task_type": self.task.type,
            "attempt": 0,
            "feedback": [],
            "status": "running",
        }
        state = self.build().invoke(initial, {"recursion_limit": 40})
        self.task.state = compact(state)
        self.task.status = state["status"]
        self.task.completed_at = datetime.now(UTC)
        self.db.add(
            MemoryItem(
                task_id=self.task.id,
                project_id=self.task.project_id,
                content={
                    "description": self.task.description,
                    "root_cause": state.get("root_cause"),
                    "outcome": state["status"],
                    "attempts": state.get("attempt", 0),
                },
            )
        )
        executed = set(
            self.db.scalars(select(AgentRun.role).where(AgentRun.task_id == self.task.id))
        )
        for role in set(ROLES) - executed:
            self.db.add(
                AgentRun(
                    task_id=self.task.id,
                    role=role,
                    attempt=0,
                    status="skipped",
                    output={"reason": "Not required for this workflow"},
                    started_at=datetime.now(UTC),
                    completed_at=datetime.now(UTC),
                )
            )
        event(self.db, self.task, "status", {"status": self.task.status})
        self.db.commit()
        return state
