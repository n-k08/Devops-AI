# Frontend-Backend API Contract

Status: a Python-first subset is implemented and tested. FastAPI OpenAPI at
`/docs` describes the installed routes. Prefix: `/api/v1`. The table retains
the target contract; explicitly pending entries below are not implemented.

Implemented: auth/health, project CRUD, ZIP upload/structure/files, task
create/list/detail/clarification/agents/events/findings/root-cause, patch
inspection/download/approval/rejection/rollback, test result reads, review,
JSON reports, encrypted provider settings, dashboard, memory search/delete.

Pending: Git clone/ingest operations, manual test rerun POST, PDF exports,
non-Python execution, feature/refactor/standalone test-generation workflows.
Unsupported task types return 422. No route simulates a successful operation.

## Common conventions

JSON uses snake_case, UUID strings and UTC ISO-8601 timestamps. Lists return
`{items: T[], total: number, page: number, page_size: number}`; default page
size 20, maximum 100. Error envelope:

```json
{"error":{"code":"validation_error","message":"Invalid request","details":[]},"request_id":"opaque-id"}
```

Use 401 for absent/expired/revoked authentication, 404 for missing or
non-owned resources, 409 for invalid transitions or stale revisions, 413 for
upload limits, 422 for invalid input, 429 for rate limits and 503 for unavailable
dependencies. Error details must not contain submitted passwords/API keys.

The browser keeps its access token in memory and sends `Authorization: Bearer`.
JWT includes a revocable session ID; logout revokes it server-side. Reload
requires login in the first version; persistent refresh is a later explicit
enhancement. SSE uses an authenticated streaming request through the central
API layer, so tokens never appear in event-stream URLs.

## Endpoint catalog

Paths below are relative to the prefix. All require authentication except
registration, login and health. Mutations validate ownership and input.

| Method | Path | Request / success response | Phase |
|---|---|---|---|
| GET | `/health/live` | 200 `{status}` | 1 |
| GET | `/health/ready` | 200 dependency readiness; 503 when not ready | 1 |
| POST | `/auth/register` | `{email,password}` -> 201 User | 1 |
| POST | `/auth/login` | `{email,password}` -> 200 `{access_token,token_type,expires_in,user}` | 1 |
| POST | `/auth/logout` | revoke current session -> 204 | 1 |
| GET | `/auth/me` | 200 User | 1 |
| GET | `/projects` | paginated Project list | 2 |
| POST | `/projects` | `{name,description?}` -> 201 Project | 2 |
| GET | `/projects/{project_id}` | Project and latest repository summary | 2 |
| PATCH | `/projects/{project_id}` | `{name?,description?}` -> Project | 2 |
| DELETE | `/projects/{project_id}` | 204, or 409 when engineering history exists (retention deletion pending) | 2 |
| POST | `/projects/{project_id}/upload` | multipart `file` ZIP -> 201 Repository | 2 |
| POST | `/projects/{project_id}/clone` | Pending: `{url,ref?}` -> ingest operation ID | pending |
| GET | `/projects/{project_id}/repository-operations/{id}` | ingest status/error/result | 2 |
| GET | `/projects/{project_id}/structure` | `{repository_id,entries:[{path,type,language,size}],truncated}` | 2 |
| GET | `/projects/{project_id}/files?path=...` | `{repository_id,path,language,content,sha256}` | 2 |
| POST | `/tasks` | CreateTask -> 202 Task (queued) | 3 |
| GET | `/tasks` | filters: project_id/status/type; paginated Tasks | 3 |
| GET | `/tasks/{task_id}` | Task including current attempt/status | 3 |
| GET | `/tasks/{task_id}/agents` | `{items:AgentRun[]}` | 3 |
| GET | `/tasks/{task_id}/events` | `text/event-stream` with replay cursor | 3 |
| POST | `/tasks/{task_id}/clarification` | `{answer}` -> 202 resumed Task | 3 |
| GET | `/tasks/{task_id}/bugs` | findings with evidence and confidence | 4 |
| GET | `/tasks/{task_id}/root-cause` | evidence-backed analysis | 4 |
| GET | `/tasks/{task_id}/patches` | ordered Patch summaries | 5 |
| GET | `/patches/{patch_id}` | Patch, modified files and explanations | 5 |
| GET | `/patches/{patch_id}/download` | text/x-diff attachment | 5 |
| POST | `/patches/{patch_id}/approve` | `{expected_digest,expected_revision}` -> 200 new managed snapshot | 5 |
| POST | `/patches/{patch_id}/reject` | `{reason?}` -> Patch | 5 |
| POST | `/patches/{patch_id}/rollback` | `{expected_applied_revision}` -> 200 restored managed snapshot or 409 conflict | 8 |
| POST | `/tasks/{task_id}/tests` | Pending manual rerun; workflow tests already execute automatically | pending |
| GET | `/tasks/{task_id}/tests` | TestRun[] with counts/log artifacts | 5 |
| GET | `/tasks/{task_id}/review` | independent verification result or pending status | 6 |
| GET | `/projects/{project_id}/memory` | paginated searchable `q` memory records | 8 |
| DELETE | `/projects/{project_id}/memory/{memory_id}` | 204 | 8 |
| GET | `/tasks/{task_id}/report` | structured report, unfinished sections marked pending | 6/8 |
| GET | `/tasks/{task_id}/report/export?format=json\|pdf` | attachment; PDF in Phase 8 | 8 |
| GET | `/settings/llm` | `{provider,model,key_configured,default_max_attempts}` | 3/8 |
| PUT | `/settings/llm` | `{provider,model,api_key?,default_max_attempts}` -> sanitized settings | 3/8 |
| POST | `/settings/llm/test` | test saved configuration -> `{ok,latency_ms,error_code?}` | 3 |
| GET | `/dashboard` | owner-scoped counts, recent activity, status/language distributions | 8 |

Git ingestion is pending. Its planned initial scope is public HTTPS URLs;
private credentials need a separate secure flow. Execution operations never
accept arbitrary shell commands.

## Shared schemas

```text
User: id, email, created_at
Project: id, name, description, created_at, updated_at, repository?
Repository: id, source_type, revision, languages[], file_count, total_bytes, status
CreateTask: project_id, repository_id, type, description, expected_behavior?,
            language? (auto by default), max_attempts (1..3), autonomy
Task: id, project_id, repository_id, type, description, status, current_attempt,
      max_attempts, created_at, started_at?, completed_at?, error?
AgentRun: id, role, attempt, status, activity, summary?, started_at?,
          completed_at?, duration_ms?, error?
Evidence: id, kind, repository_digest, path?, start_line?, end_line?,
          test_run_id?, artifact_id?, excerpt?, observed_at
Patch: id, task_id, version, status, base_digest, patch_digest, unified_diff,
       files[{path,before,after,explanation}], risks[], verification?
TestRun: id, patch_id?, category, framework, operation, status, exit_code?,
         passed?, failed?, skipped?, coverage_percent?, duration_ms?,
         stdout?, stderr?, truncated, evidence[]
Verification: status, confidence_score?, available_weight, signals[],
              blockers[], requirement_results[], evidence[]
```

Null test counts/coverage mean unavailable, never zero. Provider token counts
are nullable if not supplied. Source viewing is UTF-8 text only with byte limits;
binary/oversized files return a clear unsupported response. Repository IDs
select immutable revisions; the UI must not silently mix revisions.

Task types: `bug_fix`, `feature`, `review`, `test_generation`, `refactor`,
`explanation`. Autonomy: `analysis_only`, `repair_with_approval`,
`isolated_autonomous`. Every source application requires human approval.

## Live events and generated types

SSE envelopes include an increasing `id`, event type and JSON data with task
ID, attempt and timestamp. Reconnection uses `Last-Event-ID`; retained events
are replayed after authorization. Events contain summaries, not secrets or
unbounded raw logs. Terminal events stop UI reconnects.

TypeScript service types currently live in `frontend/src/types/` and are
maintained with the backend schemas and integration tests. Automated OpenAPI
type generation and CI are pending. Query invalidation updates affected keys.
