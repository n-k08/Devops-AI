# Team Development Plan

## Ownership

| Workstream | Primary owner | Contract with other workstreams |
|---|---|---|
| LLM gateway, prompts, LangGraph, memory, agent evaluation | Developer 1 | validated state/output schemas, evidence IDs, gateway interface |
| Repository scanner, language adapters, root cause/repair tools, testing/sandbox | Developer 2 | repository revision/digest, execution operations and actual results |
| React, FastAPI, auth, PostgreSQL, infrastructure | Developer 3 | versioned API, ownership dependencies, persistence/event contracts |

Developer 1 owns agent orchestration for bug detection/root cause/repair;
Developer 2 owns deterministic analysis and repair tools used by those agents.
Developer 3 owns API routes; business logic stays in services. All three review
security, integration tests, evaluation and documentation.

## Parallel development sequence

Agree Pydantic schemas, API names, patch/evidence structures and task states
before parallel implementation. Developer 3 establishes Phase 1. In Phase 2,
Developer 2 can build archive/scanner services against the repository contract
while Developer 3 integrates APIs/UI. Developer 1 can then implement gateway
unit tests and prompts against fixed state schemas. These are team assignments;
no additional automated coding agents are required by this plan.

Use small feature branches and reviewable pull requests. Preserve user changes,
never commit `.env`, archives, workspace copies or provider keys. A contract
change requires matching backend/frontend types, migration if needed, and
tests in the same change. Test-only fixtures must be clearly labeled.

Every phase ends with an integrated demonstration from the main branch,
documented actual test outcomes, and an updated `DEVELOPMENT_STATUS.md`.
Do not declare a phase complete when a required check is blocked or unrun.

## Six-month checklist (24 weeks)

| Weeks | Phase and outcome | Primary team activity |
|---|---|---|
| 1 | 0: approved architecture, environment inventory, contracts | all |
| 2-3 | 1: running auth/frontend/backend/PostgreSQL | D3 lead; D1/D2 review contracts |
| 4-5 | 2: ZIP/public Git ingestion, Python explorer | D2 repository; D3 API/UI |
| 6-8 | 3: configurable gateway, LangGraph, persisted actual agent runs | D1 agents; D2 context; D3 task UI |
| 9-10 | 4: Python bug findings/root cause with evidence | D1/D2 pipeline; D3 debugging UI |
| 11-13 | 5: diffs, sandbox tests, bounded retries and approval | D2 execution; D1 feedback; D3 repair UI |
| 14-15 | 6: independent verification and Python end-to-end acceptance | all |
| 16-18 | 7: Java and JS/TS adapters with real tests | D2 adapters; D1/D3 integration |
| 19-20 | 8: memory, review, Git rollback, reports and analytics | split by ownership |
| 21-24 | 9: benchmark, literature review, security, deployment, demo | all |

### Phase gates

- [x] Inspect existing files and local dependencies.
- [x] Document architecture, API, ER/workflow diagrams and risks.
- [ ] Obtain architecture approval before Phase 1.
- [ ] Phase 1: demonstrate registration/login/logout and API connectivity.
- [ ] Phase 2 / acceptance A: upload Python ZIP and view its source.
- [ ] Phase 3: real provider request, validated agent output and live states.
- [ ] Phase 4 / B: evidence-backed Python bug/root cause analysis.
- [ ] Phase 5 / C, D, F: proposed patch, actual sandbox tests and bounded retry.
- [ ] Phase 6 / E: independent verification and approved application; Python
  end-to-end demonstration before starting additional languages.
- [ ] Phase 7 / G: Java and JS/TS pass the same workflow acceptance tests.
- [ ] Phase 8 / H: reports/export, memory and rollback where supported.
- [ ] Phase 9: actual benchmark outputs, deployment, final report and demo.

The initial benchmark target is 40 Python, 30 Java and 30 JavaScript bugs.
First run a small licensed pilot subset; increase only after reproducibility
and execution cost are understood. Record dataset limitations and any reduced
sample size. No result files exist yet.
