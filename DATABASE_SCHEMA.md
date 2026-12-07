# Database Schema Proposal

Status: PostgreSQL, SQLAlchemy and four Alembic migrations are implemented.
The 14 domain tables plus auth_sessions, user_settings and task_events exist.
The detailed table below retains the target design; authoritative installed
columns are in `backend/app/database/models.py` and the migrations.

Current differences: workspace paths are derived privately from UUIDs rather
than stored as source blobs; tasks store compact state without the source
inventory text; there are no automatic workflow-checkpoint replay/lease tables.
Interrupted tasks are stopped conservatively for intervention. Approval audit
details and LLM usage are structured JSONB records. More database-level check
constraints and production retention policies remain pending.

All domain IDs use UUIDs; timestamps use UTC `timestamptz`. Mutable tables have
created/updated timestamps. Sensitive fields never appear in response schemas.

```mermaid
erDiagram
  users ||--o{ auth_sessions : authenticates
  users ||--o{ user_settings : configures
  users ||--o{ projects : owns
  projects ||--o{ repositories : snapshots
  projects ||--o{ tasks : contains
  repositories ||--o{ tasks : input_revision
  tasks ||--o{ agent_runs : executes
  agent_runs ||--o{ agent_messages : emits
  tasks ||--o{ bugs : identifies
  tasks ||--o{ patches : proposes
  patches ||--o{ test_runs : tested_by
  patches ||--o{ code_reviews : reviewed_by
  projects ||--o{ memory_items : retains
  tasks ||--o{ execution_logs : records
  agent_runs ||--o{ llm_usage : consumes
  patches ||--o{ approval_records : audited_by
  users ||--o{ approval_records : decides
  tasks ||--o{ task_events : streams
  tasks ||--o{ workflow_checkpoints : resumes
```

| Table | Main fields in addition to ID/timestamps |
|---|---|
| users | normalized email (unique), password_hash, active |
| auth_sessions | user_id FK, JWT session identifier, expires_at, revoked_at |
| user_settings | user_id FK unique, provider, model, encrypted_api_key, preferences JSONB |
| projects | owner_id FK, name, description, deletion_state |
| repositories | project_id FK, source_type, sanitized origin, revision, content_digest, private storage_key, languages JSONB, metadata JSONB |
| tasks | project_id FK, repository_id FK, type, requirements, expected_behavior, autonomy, status, max_attempts, current_attempt, worker lease, start/end/error |
| agent_runs | task_id FK, role, attempt, status, start/end, validated output JSONB, error |
| agent_messages | agent_run_id FK, sender_role, message_type, structured payload JSONB |
| bugs | task_id FK, status (suspected/confirmed), path, line range, severity, confidence, evidence JSONB |
| patches | task_id FK, repository_id FK, attempt, version, status, base_digest, patch_digest, unified_diff, modified paths JSONB, application revision |
| test_runs | task_id FK, patch_id FK nullable for baseline, category, operation, framework, content_digest, status, exit_code, counts JSONB, duration, artifact reference |
| code_reviews | task_id FK, patch_id FK, verifier_run_id FK, status, score, available_weight, signals JSONB, blockers JSONB |
| memory_items | project_id FK, task_id FK nullable, kind, language, content JSONB, retrieval metadata; optional vector added later |
| execution_logs | task_id FK, agent_run_id FK nullable, test_run_id FK nullable, stream, sequence, redacted bounded text or artifact reference |
| llm_usage | task_id FK, agent_run_id FK, provider, model, input/output tokens nullable, duration, outcome |
| approval_records | patch_id FK, actor_id FK, action, reason, expected revision, outcome JSONB |
| task_events | task_id FK, monotonically increasing sequence, type, payload JSONB |
| workflow_checkpoints | task_id FK, checkpoint sequence, schema_version, validated state JSONB |

The final four supporting concepts (sessions, settings, task events and
checkpoints) supplement the 14 required domain tables. LangGraph checkpoint
storage may use its PostgreSQL saver tables instead of a custom table; choose
one implementation in Phase 3, with application task ownership enforced.

## Constraints and lifecycle

- Index every FK; index `(owner_id, created_at)` on projects,
  `(project_id, status, created_at)` on tasks, and `(task_id, attempt)` on runs.
- Unique `(task_id, version)` on patches and `(task_id, sequence)` on events.
  Attempts must be 1..3. Passed/failed counts cannot be negative.
- Repository IDs on tasks/patches must belong to the same project; enforce
  composite unique/FK relationships and ownership checks in services.
- Agent history, approvals and logs are append-oriented. Approval is performed
  transactionally against the current patch digest/status and user ownership.
- A project deletion request cannot race running work. Stop/reconcile active
  tasks, apply the retention policy, and clean managed files through a queued
  cleanup operation. Do not delete arbitrary user paths.
- API serializers exclude password hashes, ciphertext, internal storage keys,
  lease details and unsanitized repository credentials.
- Phase 1 migrations create only foundation tables. Each later phase adds
  tables with migration tests against PostgreSQL rather than substituting
  SQLite for JSONB/constraint validation.
