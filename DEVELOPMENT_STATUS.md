# Development Status

Updated: 7 December 2026. The project is **not complete**.

### GitHub import update

Public and private GitHub repositories can now be imported from the project page,
with optional branch/tag/commit and a one-time token (fine-grained Contents read).
The server downloads a bounded snapshot using GitHub's API; it does not retain
credentials or execute Git hooks. ZIP safety checks apply after removing GitHub's
wrapper directory. This does not implement Git push, OAuth, or repository sync.
MERN manifests in client/server folders are detected and source browsing works;
Node/MongoDB execution and autonomous MERN repair remain pending.
Validation: seven GitHub tests passed, repository safety tests passed, frontend
production build passed, and a real public GitHub snapshot download succeeded.
Private-token routing was tested with HTTP fixtures; no real private token was used.

## Current milestone

A runnable Python-first engineering workflow is implemented. The full repair
path has been tested using explicitly labeled mock LLM fixtures and real
PostgreSQL/Docker execution. Live Gemini repair has not been verified: the user
must configure an available model and API key through Settings.

## Implemented and checked

| Area | Implemented behavior |
|---|---|
| Foundation | React/Vite/TypeScript/Tailwind, FastAPI, PostgreSQL, Alembic, Docker Compose |
| Authentication | Registration, Argon2id hashing, JWT sessions, server-side revocation, protected routes |
| Projects | Create/list/edit/delete, ownership checks, pagination |
| Repositories | Bounded ZIP extraction, path/symlink validation, immutable snapshots, language inventory, source APIs |
| Explorer | Expandable/searchable file tree and locally bundled read-only Monaco |
| Gateway | Configurable Gemini/Groq/OpenRouter HTTP adapters, timeouts, bounded backoff/fallback, JSON validation and usage tracking |
| Settings | Encrypted per-user API keys, sanitized responses and real provider connection test endpoint |
| Agents | Eight modular roles, shared LangGraph state, actual persisted run history and structured outputs |
| Python analysis | Bounded AST symbols, dependency manifest context, suspected findings with source evidence |
| Repair | Exact-source validation, unified diffs, existing-test protection, isolated working copies |
| Execution | Non-root, read-only rootfs, private tmpfs, no network/host mounts/socket, CPU/memory/PID/time/log limits |
| Self-correction | Failed execution evidence feeds a bounded repair loop; repeated patches are rejected |
| Verification | Separate review context and deterministic evidence gates; unavailable evidence receives no points |
| Approval | Explicit approval creates a new managed snapshot; original uploads remain unchanged; rollback detects conflicts |
| Live history | Authenticated SSE with persisted events and replay, polling fallback, React Flow |
| Memory | Project-scoped summaries, keyword retrieval, inspection/search/deletion (no model training) |
| Reports/dashboard | Actual database metrics, test logs, review evidence and JSON exports |

## Actual validation record

- Python 3.12.14 isolated environment installed; Node 24 and Docker Desktop used.
- PostgreSQL 16 is healthy. Application and separate test databases were created.
- Four Alembic revisions applied; `alembic check` reports no schema drift.
- Backend suite with `RUN_SANDBOX_TESTS=1`: **34 passed**.
- The Docker integration suite checks non-root identity, blocked egress,
  missing host socket/secrets, read-only root, real pytest failures, retry
  feedback, independent rejection, approval, immutable originals and rollback.
- Frontend Vitest: **3 passed**. TypeScript/production build: passed.
- Browser tests: registration/login/logout and reload protection, mobile
  landing/auth, project upload/exploration/edit/delete passed. The separate
  workflow browser test passed inspection of actual execution evidence,
  Monaco diff, approval, JSON download and rollback. The final full Compose
  browser run passed: **4 passed**.
- An additional provider-settings browser test passed secure save/field clearing,
  key removal and missing-credential error handling, for **5 browser scenarios**
  verified in total. Test provider environments explicitly clear live keys.
- npm audit: **0 vulnerabilities** at the last dependency installation.
- Backend Ruff passed. Production frontend has large-chunk notices for
  Monaco and chart/workflow code; these are build warnings, not test failures.
- Screenshots of repository and repair workspaces were visually inspected.
- The eight-node workflow screenshot was inspected. A discovered repair-attempt
  display offset was fixed and covered by the workflow integration test.
- API keys and managed repositories are ignored by Git; no keys were printed.
- Compose API/frontend/worker images built successfully. PostgreSQL and API are
  healthy; frontend and worker are running. API readiness and frontend return
  HTTP 200. Two additional sandbox tests passed from inside the trusted worker
  container, verifying its Docker access and Unix source-transfer path.

The workflow fixture deliberately produces a failed first repair. Its later
passing compile/tests are real Docker results; its agent responses are test
fixtures. The sample has actual non-critical Ruff findings: the verifier reports
75/85 available points (88.2%), not a fabricated perfect score. Requirement
coverage is qualitative and is not awarded the missing 15 points.

## Remaining work and limitations

- **Live Gemini integration gate:** configure a model/key in Settings, test
  connection, then run a real repair before extending the language pipeline.
- Java/JavaScript/TypeScript repository viewing works; their engineering
  adapters explicitly report unsupported execution. Phase 7 remains pending.
- Git clone/branch workflows are not implemented. Approval/rollback operate on
  managed snapshots only, not external original repositories.
- Feature, standalone test-generation and refactoring tasks are explicitly
  unavailable. Bug fixing, analysis-only review and explanation routing exist.
- PDF exports, coverage measurement, full benchmark collection/experiments,
  literature review, deployment hardening and final academic report are pending.
- Numeric requirement-coverage mapping is incomplete. Scores are normalized
  transparently over actual available signals; hard failures still block repair.
- Python execution images provide stdlib, pytest and Ruff. Arbitrary repository
  dependency installation/build hooks are not enabled. Upload project files at
  the ZIP root; nested build roots/custom configurations need further support.
- Workers persist state after agents but do not automatically replay checkpoints.
  Stale interrupted tasks are conservatively marked for human intervention.
- The local trusted worker controls Docker through its socket. Untrusted
  containers never receive it. A separate restricted execution service/host is
  still required for hostile production workloads.
- Browser access tokens are memory-only; reload requires login. Auth throttling
  is per-process. Production identity, edge limits, retention/cleanup jobs,
  secret rotation and stronger database constraints need further work.
- Projects with engineering history cannot yet be deleted; the API returns 409.
- API output types are maintained manually; automated OpenAPI type generation,
  broader contract tests and CI are pending.

## Phase tracking

Phase 0 approved. Phase 1 complete. Phase 2 ZIP milestone complete, Git pending.
Phases 3-6 have a tested fixture-driven Python vertical slice; live LLM
acceptance remains open. Phase 8 has selected integrated features. Phases 7/9
and the remaining advanced features are pending. No benchmark results exist.

## Changed file groups

Backend: configuration/security, routes/services/schemas, 17 SQLAlchemy tables,
four migrations, gateway/providers/prompts, agents/LangGraph/worker, repository
manager, adapters, patch validator, Docker runner and tests.

Frontend: centralized typed API services, auth/session handling, dashboard,
projects/explorer, tasks/workflow/findings/diffs/testing/review/reports,
memory/settings, responsive themes and browser tests.

Infrastructure/documentation: Compose, Dockerfiles, sandbox runner/loader,
bootstrap/encryption/test scripts, dependency lockfiles and project guides.
