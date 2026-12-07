from typing import TypedDict


class WorkflowState(TypedDict, total=False):
    plan: dict
    memory_references: list[dict]
    execution_mode: str
    task_id: str
    project_id: str
    description: str
    task_type: str
    requirements: dict
    codebase: dict
    findings: dict
    root_cause: dict
    repair: dict
    generated_tests: dict
    results: dict
    verification: dict
    feedback: list[dict]
    attempt: int
    patch_id: str
    status: str
