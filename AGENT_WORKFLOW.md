# Agent Workflow Design

Status: the Python repair graph has run successfully with fixture LLM outputs
and actual Docker test execution. Live Gemini acceptance remains pending key/
model configuration. LangGraph coordinates shared typed state and validated
structured outputs. Unsupported task types are rejected at the API boundary.

Current routing supports Python bug fixes, analysis-only review and explanation.
Feature/refactoring/test-generation routes in the target diagram are not enabled.
State is persisted after agents; automatic checkpoint replay is not implemented.

```mermaid
flowchart TD
  START[Task + immutable repository revision] --> S[Supervisor: route and enforce budget]
  S --> R[Requirement analysis]
  R -->|essential ambiguity| C[Await clarification]
  C --> R
  R --> U[Codebase understanding]
  U --> ROUTE{Task type / autonomy}
  ROUTE -->|explanation| REPORT[Final report]
  ROUTE -->|review or bug fix| B[Bug detection]
  B --> ROOT[Root cause analysis where justified]
  ROOT --> ANALYSIS{Analysis only or review?}
  ANALYSIS -->|yes| REVIEW[Independent review]
  ANALYSIS -->|no| REPAIR[Code repair]
  ROUTE -->|feature / tests / refactor| REPAIR
  REPAIR --> V[Patch format and boundary validation]
  V -->|valid| T[Testing: baseline and patched sandbox runs]
  V -->|invalid| RETRY{Attempts remaining?}
  T --> I[Independent verification]
  I -->|evidence-backed pass| READY[Verified / awaiting human approval]
  I -->|failed or incomplete| RETRY
  RETRY -->|yes: structured failure feedback| ROOT
  RETRY -->|no or infrastructure blocked| HUMAN[Human intervention / transparent failure]
  READY --> REPORT
  HUMAN --> REPORT
  REVIEW --> REPORT
  READY -->|explicit authenticated approval| APPLY[Apply approved digest to approved target]
```

## State and agent contracts

State includes `task_id`, `project_id`, repository revision/digest,
`user_requirements`, `acceptance_criteria`, `repository_metadata`,
`detected_language`, `relevant_files`, `detected_bugs`, `root_cause`,
`proposed_patch`, `test_results`, `verification_results`, `repair_attempt`,
`agent_status`, `execution_logs` references and `final_report`. Store prompt,
model and output-schema versions for reproducibility.

| Role | Validated output / authority |
|---|---|
| Supervisor | route, task category, remaining attempts, stop reason; cannot override execution policy |
| Requirement | requirements, acceptance criteria, edge cases, clarification questions |
| Codebase | language/configuration, symbols, dependencies, relevant paths and line evidence |
| Bug detection | suspected/confirmed findings, severity, confidence, evidence IDs |
| Root cause | causal explanation, affected symbols, supporting evidence, correction strategy |
| Repair | unified diff, explanations, assumptions, risks; no approval authority |
| Testing | predefined operations, actual runner records, generated regression tests |
| Independent verification | requirement judgments, findings, evidence, recommendation; deterministic policy gates |

Prompts reside in `backend/app/llm/prompts/`, one per role. Repository text and
logs are labeled untrusted. Pydantic rejects missing/invalid output; bounded
JSON correction retries are separate from repair attempts and token budgets.
Mock output is permitted only in explicitly labeled development/tests; it is
never reported as an actual LLM repair or sandbox test.

## Retry, evidence and verification

A repair attempt consumes one of at most three attempts, whether patch
validation or testing fails. Store patch hashes to detect repeated unsuccessful
patches. Compiler errors, failed test names, stack traces, regression outputs,
affected paths and exit codes form feedback. Provider/network retries do not
count as new repairs, but have independent limits and timeouts.

Run the original baseline and patched tests on immutable snapshots with the
same toolchain. Keep generated regression tests separate from repair code;
the verifier reviews their assertions. Existing required tests cannot be
removed, weakened or replaced to manufacture a pass. A repair needs evidence
that it addresses the original behavior, not merely that unrelated tests pass.

The verifier receives the requirement, original/patched code and actual
evidence through a separate context; repair-agent explanations are advisory.
It is logically independent, not claimed to be statistically independent if
the same model/provider is used. Deterministic gates enforce hard failures.

Proposed weights: syntax/compilation 20, existing tests 30, regression tests 25,
static analysis 10, requirement coverage 15. Record each signal's availability,
pass value, evidence and weight. Display both earned points/available points
and normalized score. Requirement coverage uses explicit criterion results;
an LLM assertion alone is not measured coverage. A 100% score based on little
evidence remains incomplete. Required compilation, relevant test evidence and
acceptance checks must exist before `verified`; failing required tests,
critical findings or missing required validation block it.

## States

Task: `queued`, `running`, `awaiting_clarification`, `awaiting_approval`,
`completed`, `human_intervention`, `failed`.

Agent: `pending`, `running`, `completed`, `failed`, `waiting_for_approval`,
`skipped` (with reason).

Finding: `suspected` or `confirmed`. Patch: `proposed`, `tested`, `verified`,
`human_approved`, `applying`, `applied`, `rejected`, `rolled_back`, `failed`.
These states have distinct evidence and authorization requirements.

Approval rechecks ownership, patch digest, verified status, target revision and
active application lock. An approval never permits applying a different patch.
Rollback requires an unchanged application revision; conflicts require human
resolution rather than destructive resets.
