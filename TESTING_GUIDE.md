# Testing Plan

Status: the Python-first suite is implemented. With Docker opt-in enabled,
34 backend tests pass, including actual sandbox and repair/retry/approval tests.
Three frontend unit tests pass. Browser tests cover auth, mobile layout, ZIP
management and the fixture-driven repair review/approval/export/rollback path.
See `DEVELOPMENT_STATUS.md` for the latest complete run and remaining gaps.

Run the commands in `README.md`. Without `RUN_SANDBOX_TESTS=1`, three Docker
tests are explicitly skipped; a skipped run is not sandbox verification.
Playwright launches `scripts/test_api.py` on 8011 for its guarded `_test` DB
fixture. That endpoint is never registered by the production app. Mock agent
responses are labeled; compilation, lint and tests are actual executions.

## Verification layers

| Layer | Required checks |
|---|---|
| Unit | config validation, output schemas, gateway errors/backoff, adapter detection, diff validation, verifier scoring and gates |
| Integration | real PostgreSQL migrations, authentication/revocation, ownership, ingest, agent persistence, event replay, approval state transitions |
| Sandbox | non-root identity, no network/secrets/socket, CPU/memory/PID/time/output caps, cleanup after failure, real compile/lint/test exit codes |
| Frontend | generated API types, Query invalidation, protected routes, loading/error/empty states and API errors |
| End-to-end | acceptance A-H from the brief, including failed repair feedback and report exports |
| Security | traversal, archive bombs, clone SSRF, prompt injection, cross-user access, secret redaction, stale patch approval and rollback conflicts |

Mocks support deterministic unit/integration scenarios but do not establish
real provider availability, Docker isolation or repair accuracy. Run a separate
opt-in provider smoke test using environment credentials; it may consume quota.

## Phase 1 planned commands

From the project root after implementation:

```powershell
docker compose up -d db
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend pytest -q
docker compose run --rm backend ruff check app tests
docker compose run --rm backend alembic check
Push-Location frontend
npm ci
npm run typecheck
npm test -- --run
npm run build
Pop-Location
docker compose up --build -d
Invoke-RestMethod http://localhost:8000/api/v1/health/ready
```

Use a separate test database; never run migration teardown against a user's
database. Phase 1 integration tests must demonstrate duplicate registration,
password hashing, invalid login, protected access, expiration and logout
revocation. Browser smoke testing must prove the frontend reaches the backend.

## Repair acceptance and research evaluation

Use small fixture repositories with a known failing original test and a repair
that must pass it. Run baselines and patches in the same pinned environment.
Add an intentionally failing first patch to demonstrate evidence-driven retry,
and a malicious or weakened-test patch to demonstrate verifier rejection.

Compare A single-agent, B multi-agent without verifier, C with verifier, and
D with verifier/memory using the same tasks, tools, model configuration and
budgets. Keep memory evaluation on held-out tasks to avoid answer leakage.
Record source commit, dataset license, expected failing/passing tests, seeds,
model/settings, elapsed time, attempts, actual token counts and outcomes.

Compute localization precision/recall only with labeled ground truth. Report
test pass rate separately from independently correct repair rate. Define
regression rate on originally passing tests and human-intervention rate on
all attempted tasks. Include failed/blocked cases and denominators rather
than dropping them. Conduct a literature review before novelty claims.

For each phase, append dated commands, outcomes, counts and blockers to
`DEVELOPMENT_STATUS.md`; do not report unrun checks as passed.
