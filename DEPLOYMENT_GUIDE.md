# Setup and Deployment Plan

Status: Dockerfiles, Compose services and locked dependencies are implemented.
Use the current full startup commands in `README.md`; older Phase 1 examples
below are retained for background. API/frontend/database/trusted-worker images
have been built, and the Python sandbox has executed actual tests.

Current setup requires `scripts/bootstrap.py`, the Python sandbox image,
Alembic upgrade and `docker compose --profile agents up -d`. Set Gemini model/
key through the protected Settings screen. The API and worker share a private
workspace volume; untrusted containers receive no host volumes or secrets.
The worker's socket access is for the local demonstration and must be replaced
by a separately restricted execution boundary for production hostile workloads.

Environment update: Python 3.12.14 is now installed in `backend/.venv`, Docker
Desktop is running, PostgreSQL is healthy, and generated local secrets are in
ignored `.env`. The following inventory records the original inspection.

## Observed environment (7 December 2026)

| Tool | Observation |
|---|---|
| Shell/workspace | Windows PowerShell; `D:\VS directory\Devops-AI` |
| Git | 2.52.0.windows.1 |
| Node / npm | v24.13.0 / 11.6.2 |
| Python on PATH | 3.10.8 (below project minimum) |
| Other Python installations | uv lists local 3.14.6 and 3.14.0 installations |
| uv | 0.12.13 |
| Docker client | 29.7.2; desktop-linux engine connection failed |
| PostgreSQL client | `psql` unavailable in PATH |
| Java tools | java, javac, Maven and Gradle unavailable in PATH |

Global Python 3.10 has FastAPI 0.141.1, Pydantic 2.12.3, SQLAlchemy 2.0.55,
Alembic 1.20.1, LangGraph 1.2.17, pytest 8.4.2 and Ruff 0.17.2. These are
inventory observations, not tested project dependencies. Pip reports an invalid
global `-treamlit` distribution. Use an isolated environment rather than
modifying that installation. Python 3.12 is the proposed initial project target;
resolve and pin compatible packages during Phase 1. Existing Python 3.14 can be
evaluated later. Java tooling will be provided in runner images in Phase 7.

## Proposed environment variables

Create `.env.example` with names and safe placeholders in Phase 1; create a
local ignored `.env` during setup. No credentials are required for Phase 0.

| Variable | Purpose / planned default |
|---|---|
| APP_ENV | development/test/production |
| DATABASE_URL | PostgreSQL connection for the current process; Docker host `db`, local host `localhost` |
| POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD | Compose database bootstrap; password required |
| TEST_DATABASE_URL | separate disposable PostgreSQL test database |
| JWT_SECRET | high-entropy server-only signing secret, required |
| JWT_ACCESS_TTL_MINUTES | short access lifetime, proposed 15 |
| SECRET_ENCRYPTION_KEY | server-only provider-key encryption key |
| CORS_ORIGINS | explicit frontend origins, e.g. http://localhost:5173 |
| VITE_API_BASE_URL | public API base, http://localhost:8000/api/v1 locally |
| WORKSPACE_ROOT | private managed storage root (never exposed in APIs) |
| LLM_PROVIDER, LLM_MODEL | explicitly selected provider/model; no permanent free-tier assumption |
| GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY | optional server-only provider credentials; never `VITE_` variables |
| LLM_FALLBACK_PROVIDER, LLM_FALLBACK_MODEL | optional fallback with configured credentials |
| LLM_TIMEOUT_SECONDS, LLM_MAX_RETRIES | bounded provider request policy |
| MAX_REPAIR_ATTEMPTS | proposed 3; validated 1..3 |
| SANDBOX_SERVICE_URL, SANDBOX_SERVICE_TOKEN | trusted internal execution-service connection |
| SANDBOX_PYTHON_IMAGE, SANDBOX_JAVA_IMAGE, SANDBOX_JS_IMAGE | reviewed pinned image references |
| SANDBOX_TIMEOUT_SECONDS, SANDBOX_MEMORY_MB, SANDBOX_CPUS | enforced execution limits |
| MAX_UPLOAD_BYTES, MAX_EXTRACTED_BYTES, MAX_ARCHIVE_FILES | ingestion limits |
| MAX_LOG_BYTES, RETENTION_DAYS | output cap and data retention policy |

Defaults and exact names are validated/finalized in implementation. Settings
responses expose only provider/model and `key_configured`, never secret values.

## Phase 1 setup sequence

Start Docker Desktop with Linux containers and verify `docker info` succeeds.
Then, after Phase 1 creates the referenced files:

```powershell
Copy-Item .env.example .env
# Populate the required secrets in .env using a local editor.
docker compose config --quiet
docker compose up -d db
docker compose run --rm backend alembic upgrade head
docker compose up --build -d backend frontend
Invoke-RestMethod http://localhost:8000/api/v1/health/ready
```

Planned local URLs: frontend http://localhost:5173, backend OpenAPI
http://localhost:8000/docs. Compose will be the reference database environment;
a host PostgreSQL client is optional.

For local backend development after dependency files exist:

```powershell
uv python install 3.12
uv venv --python 3.12 backend/.venv
uv pip install --python backend/.venv/Scripts/python.exe -r backend/requirements.txt -r backend/requirements-dev.txt
Push-Location backend
.venv/Scripts/python.exe -m uvicorn app.main:app --reload --port 8000
Pop-Location
```

In another terminal:

```powershell
Push-Location frontend
npm ci
npm run dev
Pop-Location
```

Local backend configuration uses localhost database addressing; Compose backend
configuration uses the service hostname. Do not print a resolved Compose
configuration containing secrets into shared logs.

## Production gate (Phase 9)

Choose the hosting environment before provisioning resources. Use TLS/reverse
proxy, explicit CORS, private PostgreSQL, least-privilege database users,
separate migration credentials, encrypted backups with restore testing,
server-side secret management, log retention and a separate restricted sandbox
host. Restrict the trusted execution-service API to authenticated workers.
Pin and review images, apply migrations as a deployment step, then verify
readiness and the full demonstration workflow. No deployment is authorized or
performed during Phase 0.
