import os
import secrets
from pathlib import Path

import pytest
from dotenv import dotenv_values

local_env = dotenv_values(Path(__file__).resolve().parents[2] / ".env")
test_url = os.environ.get("TEST_DATABASE_URL") or local_env.get("TEST_DATABASE_URL")
os.environ["JWT_SECRET"] = secrets.token_hex(48)
os.environ["APP_ENV"] = "test"
for provider in ("GEMINI", "GROQ", "OPENROUTER"):
    os.environ[f"{provider}_API_KEY"] = ""
os.environ["LLM_FALLBACK_PROVIDER"] = ""
os.environ["LLM_FALLBACK_MODEL"] = ""
os.environ["DATABASE_URL"] = (
    test_url or "postgresql+psycopg://unavailable@localhost:1/devopsai_test"
)

from app.core.config import get_settings  # noqa: E402
from app.database.session import get_engine  # noqa: E402


@pytest.fixture(scope="session")
def client():
    if not test_url:
        pytest.skip("TEST_DATABASE_URL required for PostgreSQL integration tests")
    from alembic import command
    from alembic.config import Config
    from fastapi.testclient import TestClient

    from app.main import app

    # No database drop/truncate: use unique fixture identities in a separate DB.
    if not get_engine().url.database.endswith("_test"):
        pytest.fail("Integration tests require a database name ending in _test")
    command.upgrade(Config("alembic.ini"), "head")
    with TestClient(app) as test_client:
        yield test_client
    get_engine().dispose()
    get_engine.cache_clear()
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def reset_auth_limiter():
    from app.services.auth import limiter

    limiter.buckets.clear()
