# DevOpsAI Architecture Proposal

> Historical first proposal. Superseded by [../ARCHITECTURE.md](../ARCHITECTURE.md)
> and the root-level API, database and workflow documents after the updated
> development brief. Earlier endpoint names and phase numbering below are not
> the current implementation contract.

## Scope and operating model

DevOpsAI keeps the original repository immutable during analysis and repair.
Every task operates on a task-scoped working copy. A patch can be applied to
the original repository or an approved Git branch only after an authenticated
user explicitly approves it.

The initial implementation will deliver a complete vertical slice for Python,
then add JavaScript and Java adapters behind the same interface. Unsupported
project layouts will be reported as unavailable rather than simulated.

## System architecture

```text
React + TypeScript dashboard
  | HTTPS, JWT, SSE
  v
FastAPI API (authorization, validation, rate limits)
  |-- PostgreSQL + pgvector (metadata, audit history, retrieval memory)
  |-- managed workspace storage (repository archives and checked-out files)
  |-- Git service (clone, diff, approved branch, rollback metadata)
  |-- task worker / LangGraph orchestration
  |     |-- requirement -> codebase -> detection -> root cause -> repair
  |     |-- sandbox testing -> independent verification -> report
  |     `-- structured retry feedback (maximum three attempts)
  |-- LLM gateway (Gemini / Groq / OpenRouter / mock; no provider lock-in)
  `-- sandbox service (restricted, non-root Docker execution)
```

The API process does not execute repository commands. The sandbox accepts only
allowlisted operations selected by language adapters, creates a disposable
workspace, and returns bounded logs and structured evidence.

## Repository structure

```text
Devops-AI/
├── backend/
│   ├── app/
│   │   ├── api/routes/             # thin FastAPI endpoints
│   │   ├── agents/                 # eight role implementations
│   │   ├── orchestration/          # LangGraph state, nodes, routing
│   │   ├── llm/providers/          # provider adapters and mock provider
│   │   ├── repository/             # ingest, scan, index, language detection
│   │   ├── language_adapters/      # base, Python, Java, JavaScript
│   │   ├── debugging/              # evidence, patch generation/validation
│   │   ├── testing/                # runners, generation, regression
│   │   ├── sandbox/                # execution policies and Docker client
│   │   ├── memory/                 # retrieval-based project memory
│   │   ├── git/                    # diffs, approved branches, rollback
│   │   ├── database/               # SQLAlchemy models/session
│   │   ├── evaluation/             # benchmark runners and metrics
│   │   ├── prompts/                # one constrained prompt per agent
│   │   ├── schemas/                # Pydantic API/domain contracts
│   │   └── services/               # application services
│   ├── alembic/
│   └── tests/
├── frontend/
│   └── src/
│       ├── api/                    # typed Axios service modules
│       ├── components/ pages/ hooks/ types/ routes/
│       └── features/               # dashboard, projects, tasks, patches, etc.
├── docker/
│   ├── api/                        # API image
│   └── sandbox/                    # restricted runner images
├── docs/
├── compose.yaml
├── .env.example
└── DEVELOPMENT_STATUS.md
```

## Shared workflow state and agent responsibilities

LangGraph carries a Pydantic-validated task state containing task metadata,
repository facts, selected files, findings, patches, test evidence, retries,
LLM usage, and audit events. Repository text, logs, and agent output are
untrusted data and never become executable instructions.

```text
Supervisor
   ├─ Requirement analysis ────────────────┐
   ├─ Codebase understanding ──────────────┼─> task plan
   ├─ Bug detection (bug-fix/review only) ─┤
   ├─ Root-cause analysis (as needed) ─────┤
   ├─ Code repair / generation ────────────┤
   ├─ Patch validator ─> isolated sandbox ─┼─> Testing
   └─ Independent verification <───────────┘
             | verified                         | rejected with evidence
             v                                  v
       awaiting human approval             repair retry (max 3)
             |                                  |
             v                                  v
     approved Git/original change      human intervention + report
```

The repair agent cannot approve its own patch. Verification requires actual
adapter/sandbox evidence. Compilation failures, required-test failures, or
critical security findings block verification regardless of a numeric score.

## Data model (ER diagram)

```mermaid
erDiagram
  users ||--o{ projects : owns
  projects ||--o{ repositories : has
  projects ||--o{ tasks : contains
  tasks ||--o{ agent_runs : records
  agent_runs ||--o{ agent_messages : emits
  tasks ||--o{ bugs : finds
  tasks ||--o{ patches : proposes
  patches ||--o{ test_runs : validates
  patches ||--o{ code_reviews : receives
  projects ||--o{ memory_items : retains
  tasks ||--o{ execution_logs : produces
  tasks ||--o{ llm_usage : consumes
  patches ||--o{ approval_records : requires
  repositories ||--o{ patches : source
```

All primary keys are UUIDs. Rows include `created_at` and `updated_at`; task,
patch, and agent-run histories are append-oriented. User ownership is enforced
at service-query level and database foreign-key level. Structured evidence is
stored as PostgreSQL JSONB; repository contents remain in managed storage.

## REST API outline

All endpoints are versioned under `/api/v1`, require JWT except auth health,
and return a consistent `{detail, code, request_id}` error shape.

| Area | Core endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` |
| Projects | `GET/POST /projects`, `GET/PATCH/DELETE /projects/{id}` |
| Repositories | `POST /projects/{id}/upload`, `POST /projects/{id}/clone`, `GET /projects/{id}/structure`, `GET /projects/{id}/files/{path}` |
| Tasks | `POST /tasks`, `GET /tasks/{id}`, `GET /tasks/{id}/events`, `GET /tasks/{id}/agents` |
| Debugging | `GET /tasks/{id}/bugs`, `GET /tasks/{id}/root-cause` |
| Patches | `GET /tasks/{id}/patches`, `GET /patches/{id}`, `POST /patches/{id}/approve`, `reject`, `rollback` |
| Testing/review | `POST /tasks/{id}/tests`, `GET /tasks/{id}/tests`, `GET /tasks/{id}/review` |
| Memory/reports | `GET/DELETE /projects/{id}/memory`, `GET /tasks/{id}/report`, `GET /tasks/{id}/report.{json,pdf}` |
| Settings | `GET/PATCH /settings`, `POST /settings/providers/test` |

Server-sent events stream task status only after authorization. File paths are
normalised and resolved beneath the project root; traversal and symlinks that
escape it are rejected.

## Verification scoring

The verifier weighs only actual available evidence: compilation/syntax (20),
existing tests (30), regression tests (25), static analysis (10), and
requirement coverage (15). Missing categories are explicitly marked
unavailable and the score is normalized over available categories. The report
retains raw signals, denominator, logs, and blocking conditions.

## Phased delivery checklist

1. **Foundation:** compose services; FastAPI/React setup; database, Alembic,
   JWT; project CRUD; health checks; tests.
2. **Project UI:** protected routes; projects, upload/clone, repository
   explorer; typed API services and live backend metrics.
3. **Orchestration:** configurable LLM gateway, mock provider, eight agents,
   LangGraph shared state, SSE task updates.
4. **Repository intelligence:** adapters, parsing/symbol/dependency data, and
   safe detection for Python, JavaScript, Java.
5. **Repair:** evidence/finding services, unified-diff generation and
   validation, temporary patch application, repair UI.
6. **Verification:** sandbox runner, tests/lint/compile, retry feedback,
   independent scoring and reports.
7. **Advanced features:** review, retrieval memory, Git approval/rollback,
   reports, workflow visualization.
8. **Evaluation/deployment:** security/integration/e2e tests, benchmark
   harness (without fabricated results), deployment and user documentation.

Every phase ends with test execution, API connectivity verification, status
update, and documentation of functional limitations.

## Required configuration and external decisions

- PostgreSQL 16+ with pgvector; a workspace volume or object-store adapter.
- Docker Engine for local isolated runners; production execution should use a
  separately restricted worker environment.
- `JWT_SECRET`, encryption key for provider secrets, database URL, allowed
  origins, workspace path, and sandbox image digests.
- Optional provider credentials and configurable model IDs for Gemini, Groq,
  or OpenRouter. A deterministic mock provider supports development/tests.
- Deployment URL/domain, CORS origins, retention policy, rate limits, and
  production secret-store choice.

## Principal security risks and mitigations

| Risk | Required control |
|---|---|
| Malicious archives/path traversal | file-size/type limits, archive inspection, path normalization, reject escaping symlinks |
| Untrusted-code execution | disposable non-root containers, no network, CPU/memory/time/output caps, no Docker socket/host mounts |
| Prompt injection in repositories/logs | label as untrusted data, fixed agent prompts/output schemas, never execute model-proposed shell commands |
| Credential disclosure | server-side encrypted secrets, redacted logs, no browser storage or API echo, environment-based bootstrap |
| Cross-user access | JWT authorization, ownership filters, opaque UUIDs, audit records |
| Unsafe patch application | isolated working copies, patch file-boundary validation, explicit approval before Git/original mutation |
| Supply-chain attacks | pinned images/dependencies, allowlisted commands, no automatic install scripts, dependency scanning |
