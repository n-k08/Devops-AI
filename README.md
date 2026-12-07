# DevOpsAI

A Python-first autonomous engineering workspace with evidence-driven repair,
independent verification and explicit human approval.

**Current status:** a working vertical slice, not the complete cross-language
project. Live Gemini repair still needs your model/API key and a real-provider
acceptance run. See [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md).

## What works

Register and sign in, create a project, upload a ZIP, explore its source, and
configure Gemini. Submit a Python bug-fix/review/explanation task and inspect
persisted agent runs, proposed changes, actual sandbox tests and independent
review. Verified repairs require approval to create a new managed snapshot;
the original upload stays unchanged. JSON reports, rollback, project memory
and real dashboard metrics are connected to the backend.

The tested repair/retry demonstration uses clearly labeled mock agent fixtures
with actual Docker tests. Production requests never silently use mock responses.

## Run with Docker (Windows PowerShell)

Prerequisites: Docker Desktop running Linux containers, Git, Node 24, and uv.

```powershell
uv python install 3.12
uv venv --python 3.12 backend/.venv
uv pip install --python backend/.venv/Scripts/python.exe -r backend/requirements-dev.txt
backend/.venv/Scripts/python.exe scripts/bootstrap.py
docker compose build backend frontend worker
docker build -t devopsai-sandbox-python:local sandbox/images/python
docker compose up -d db
docker compose run --rm backend alembic upgrade head
docker compose --profile agents up -d
```

Open **http://localhost:5173**. API docs: **http://localhost:8000/docs**.
Create your own account; there are no default credentials.

Bootstrap generates ignored local secrets and preserves an existing `.env`.
For an older Phase 1 configuration without an encryption key, run
`backend/.venv/Scripts/python.exe scripts/configure_encryption.py` once.

In Settings select Gemini, enter a model ID available to your account and your
API key, save, then test the connection. Keys are encrypted server-side and
never returned in responses. No permanent free model/quota is assumed.

The optional `agents` profile runs the trusted local worker with Docker access.
Untrusted execution containers have no host socket, mounts, credentials or
network. This local setup requires a separate restricted execution host/service
before accepting hostile production workloads.

## Local development alternative

Start only PostgreSQL with Compose, apply migrations, then run the API and
worker from `backend/` in separate terminals:

```powershell
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
.venv/Scripts/python.exe -m app.worker
```

From `frontend/`, run `npm ci` and `npm run dev -- --host localhost`.
Use either the local processes or the full Compose stack to avoid port/storage
conflicts. Host database settings come from root `.env`; Compose overrides
database/storage addresses for its services.

## Tests

Create the separate test database once:

```powershell
docker compose exec -T db createdb -U devopsai devopsai_test
```

From `backend/`:

```powershell
$env:RUN_SANDBOX_TESTS='1'
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m ruff check app tests
.venv/Scripts/python.exe -m alembic check
```

From `frontend/`:

```powershell
npm ci
npm run build
npm test -- --run
npx playwright test
```

Browser tests use Microsoft Edge on this Windows setup. The workflow test
launches a test-only API on port 8011 against a guarded `_test` database,
creates labeled fixtures and executes real Docker tests. Its fixture endpoint
does not exist in the application deployed by Compose.

## Limits and next milestones

The repair pipeline currently supports Python source changes and pytest with
the reviewed sandbox image. Put project files at the ZIP root. External package
installation is not automatic. Java/JS/TS source viewing is available, but their
execution adapters, Git clone/branches, feature/refactor/test-generation
workflows, PDF export and benchmark experiments remain pending. Browser sessions
are memory-only; reloading requires login.

## Documentation

- [Architecture](ARCHITECTURE.md)
- [API contract](API_DOCUMENTATION.md)
- [Database schema](DATABASE_SCHEMA.md)
- [Agent workflow](AGENT_WORKFLOW.md)
- [Security](SECURITY.md)
- [Testing](TESTING_GUIDE.md)
- [Deployment](DEPLOYMENT_GUIDE.md)
- [Team checklist](CONTRIBUTING.md)
- [Development status](DEVELOPMENT_STATUS.md)
