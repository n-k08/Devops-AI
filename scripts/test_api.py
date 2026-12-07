"""Local browser-test API, bound to a separate test database. Never used in deployment."""
import os
from pathlib import Path
import secrets
import sys
import uuid

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))
from dotenv import dotenv_values

values = dotenv_values(root / ".env")
url = values.get("TEST_DATABASE_URL", "")
if not url.rsplit("/", 1)[-1].endswith("_test"):
    raise SystemExit("A separate TEST_DATABASE_URL ending in _test is required")
os.environ["DATABASE_URL"] = url
os.environ["APP_ENV"] = "test"
for provider in ("GEMINI", "GROQ", "OPENROUTER"):
    os.environ[f"{provider}_API_KEY"] = ""
os.environ["LLM_FALLBACK_PROVIDER"] = ""
os.environ["LLM_FALLBACK_MODEL"] = ""
os.environ["JWT_ACCESS_TTL_MINUTES"] = "15"
os.environ["WORKSPACE_ROOT"] = str(root / ".local" / "browser_workspaces")
os.environ["JWT_SECRET"] = secrets.token_hex(48)

from alembic import command
from alembic.config import Config
from fastapi import Depends
from sqlalchemy.orm import Session
import uvicorn

from app.main import app
from app.database.models import Project, Repository, Task, User
from app.database.session import get_db
from app.core.security import password_hash
from app.orchestration.graph import Workflow
from app.repository.manager import extract_archive, repository_root
from tests.test_workflow import ORIGINAL, fixture_gateway
from tests.test_repositories import archive

os.chdir(root / "backend")
command.upgrade(Config("alembic.ini"), "head")


@app.post("/__test__/fixture")
def fixture(db: Session = Depends(get_db)):
    email, password = f"browser-workflow-{uuid.uuid4().hex}@example.com", secrets.token_urlsafe(24)
    user = User(email=email, password_hash=password_hash.hash(password))
    db.add(user)
    db.flush()
    project = Project(owner_id=user.id, name="Test fixture: independently verified Python repair", description="Mock LLM outputs; actual Docker execution")
    db.add(project)
    db.flush()
    repo_id = uuid.uuid4()
    content = {"calc.py": ORIGINAL, "test_calc.py": "from calc import divide\n\ndef test_normal():\n    assert divide(8, 2) == 4\n\ndef test_zero():\n    assert divide(5, 0) == 0\n"}
    inventory, languages, revision, total = extract_archive(archive(content), repository_root(project.id, repo_id))
    repo = Repository(id=repo_id, project_id=project.id, revision=revision, languages=languages, inventory=inventory, file_count=len(inventory), total_bytes=total)
    db.add(repo)
    db.flush()
    task = Task(project_id=project.id, repository_id=repo.id, type="bug_fix", description="Test fixture: return zero when denominator is zero", autonomy="repair_with_approval", status="running", max_attempts=3)
    db.add(task)
    db.commit()
    state = Workflow(db, task, fixture_gateway()).run()
    return {"email": email, "password": password, "task_id": str(task.id), "project_id": str(project.id), "verification": state["verification"]}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8011)
