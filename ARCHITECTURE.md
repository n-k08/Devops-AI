# DevOpsAI Architecture

Status: approved for implementation. Phase 1 is implemented; see
`DEVELOPMENT_STATUS.md` for tested features. This document supersedes the
earlier proposal in `docs/ARCHITECTURE.md` and describes the target architecture.

Current implementation: a Python-first vertical slice is runnable. For the
local demonstration the trusted worker calls the Docker manager directly; the
separate restricted execution service/host shown in the target design remains
a production deployment requirement. Queue claims use PostgreSQL row locks,
agent state/events persist, and interrupted stale tasks stop for intervention.
Automatic checkpoint resume, Git operations and Java/JS execution are pending.
Live Gemini acceptance requires user-supplied runtime model/key configuration.

## Delivery strategy

Build and measure the complete Python debugging and repair path first. Extend
the same contracts to Java and JavaScript/TypeScript after Python verification
works. Target a three-person academic team over 24 weeks; the schedule is a
planning estimate, not an assertion of completed work.

## Components and boundaries

```mermaid
flowchart TD
  UI[React / Vite / TypeScript] -->|HTTPS / JSON / authenticated SSE| API[FastAPI]
  API --> AUTH[Authentication and ownership checks]
  API --> DB[(PostgreSQL: metadata / task queue / events)]
  API --> REPO[Repository management and managed storage]
  DB --> WORKER[Task worker / LangGraph]
  WORKER --> GATEWAY[Provider-independent LLM gateway]
  GATEWAY --> PROVIDERS[Gemini / Groq / OpenRouter / test mock]
  WORKER --> ADAPTER[Python / Java / JS-TS adapters]
  WORKER --> SANDBOX[Restricted execution service]
  SANDBOX --> RUNNER[Disposable Docker runner]
  WORKER --> VERIFY[Independent verification policy]
  VERIFY --> DB
  API --> APPROVAL[Human approval service]
  APPROVAL --> GIT[Approved branch or managed-source application]
```

The API accepts requests and reads persisted state. A separate worker claims
queued tasks using database leases; Redis is unnecessary initially. Workflow
checkpoints and transitions persist in PostgreSQL. Expired leases trigger
recovery from safe checkpoints; external operations use idempotency keys and
reconcile execution IDs before retrying. A restart never invents a successful
test or blindly reapplies a patch.

The worker submits predefined operations to a sandbox service running on a
restricted execution host. Only that trusted service may control its Docker
daemon. Untrusted runners receive neither the daemon socket nor credentials.
For a local demonstration the service can share a machine, but this weaker
boundary must be recorded in reports and deployment documentation.

## Frontend

React Router handles public and protected routes. Axios centralizes base URL,
timeouts, authentication and error translation. TanStack Query handles server
state and mutation invalidation. Monaco displays source/diffs, React Flow
shows persisted agent state, and Recharts displays API aggregates. Tailwind
and Lucide support accessible dark/light layouts. Empty datasets remain empty.

The 14 screens in the brief are delivered incrementally: landing/authentication,
dashboard/projects, repository explorer, task creation/workflow, debugging,
repair/testing/review, memory/reports/settings. Unimplemented actions are absent
or explicitly unavailable. No simulated execution appears in production.

## Final folder structure

This tree is the intended implementation layout, not a list of files already
created. Directories will be created as their phase starts.

```text
Devops-AI/
  backend/
    app/
      main.py
      core/                 config.py, security.py, logging.py
      api/                  dependencies.py, routes/{auth,projects,repositories,
                            tasks,agents,debugging,patches,testing,reviews,
                            memory,reports,settings,dashboard}.py
      database/             session.py, models/, migrations/
      schemas/              validated API and domain models
      services/             application use cases, worker, authorization
      agents/               supervisor.py, requirement_analysis.py,
                            codebase_understanding.py, bug_detection.py,
                            root_cause_analysis.py, code_repair.py,
                            testing.py, verification.py
      orchestration/        graph.py, state.py, nodes.py, routing.py
      llm/                  gateway.py, schemas.py, providers/, prompts/
      repository/           manager.py, scanner.py, indexer.py, file_manager.py
      language_adapters/    base.py, python_adapter.py, java_adapter.py,
                            javascript_adapter.py
      debugging/            patch_generator.py, patch_validator.py, root_cause.py
      testing/              test_generator.py, test_runner.py, regression.py
      sandbox/              docker_manager.py, execution_policy.py, resource_limits.py
      memory/               project_memory.py, retrieval.py
      git/                  git_manager.py, diff_manager.py, rollback.py
      evaluation/           benchmark.py, metrics.py
      utils/
    tests/                  unit/, integration/, security/, fixtures/
    requirements.txt        resolved and pinned during implementation
    requirements-dev.txt
    alembic.ini
    Dockerfile
  frontend/
    src/
      api/                  client.ts, auth.api.ts, projects.api.ts,
                            repositories.api.ts, tasks.api.ts, agents.api.ts,
                            debugging.api.ts, patches.api.ts, tests.api.ts,
                            reviews.api.ts, memory.api.ts, reports.api.ts,
                            settings.api.ts, dashboard.api.ts
      components/ features/ hooks/ layouts/ pages/ routes/ types/ utils/
    tests/
    Dockerfile
    package.json
    package-lock.json
  sandbox/                  service/, images/{python,java,javascript}/
  evaluation/               manifests/, results/ (no fabricated results)
  tests/e2e/
  docs/                     historical proposal and supporting references
  compose.yaml
  .env.example
  README.md                 and the planning documents linked there
```

## Domain contracts

Pydantic validates agent output and API input/output. JSONB is used for
structured evidence, while source files remain in managed workspace storage.
Repository revisions and patch digests make execution evidence traceable to
exact source bytes. A test run references a patch ID and content digest.

Each language adapter implements `detect_project`, `parse_files`,
`extract_symbols`, `extract_dependencies`, `compile_project`, `run_linter`,
`run_tests`, and `validate_patch`. Execution methods produce allowlisted
operation specifications, never host shell strings. Parser tools consuming
untrusted configuration also run within bounded isolation when appropriate.

The Python adapter uses AST, pytest, Ruff and actual dependency manifests.
Java detects Maven/Gradle and JUnit. JS/TS detects package manager, lockfile,
scripts and Jest/Vitest; TypeScript checks use the compiler API. Unsupported
configurations have an explicit result, never a passing result.

## Phase 1 implementation plan

1. Create isolated dependencies, ignore rules, validated configuration and
   secret-free examples. Use Python 3.12 as the initial compatibility target.
2. Add PostgreSQL, backend and frontend Compose services with health checks.
3. Add SQLAlchemy session management and Alembic migrations for users and
   authentication sessions; add later domain tables in their own phases.
4. Implement Argon2id password hashing, short-lived JWT access tokens,
   revocable authentication sessions, registration/login/logout/me, ownership
   dependencies, consistent validation errors and safe logs.
5. Add React/Vite, central Axios, Query and Router setup; implement landing,
   registration, login, protected shell and authenticated health connectivity.
6. Run migrations against actual PostgreSQL, auth/API integration tests,
   frontend typecheck/build and a browser authentication/connectivity smoke
   test. Record the actual output and any environment blockers.

Phase 1 excludes repository execution and task agents. Its exit criterion is
a running frontend/backend/database with tested authentication and connectivity.
See the API, database, workflow, security and roadmap documents for details.
