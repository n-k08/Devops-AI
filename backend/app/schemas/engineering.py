from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class StrictOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CreateTask(StrictOutput):
    project_id: UUID
    repository_id: UUID
    type: Literal["bug_fix", "feature", "review", "test_generation", "refactor", "explanation"] = (
        "bug_fix"
    )
    description: str = Field(min_length=10, max_length=8000)
    max_attempts: int = Field(default=3, ge=1, le=3)
    autonomy: Literal["analysis_only", "repair_with_approval", "isolated_autonomous"] = (
        "repair_with_approval"
    )


class Requirements(StrictOutput):
    summary: str
    acceptance_criteria: list[str] = Field(min_length=1, max_length=20)
    edge_cases: list[str]
    clarification: str | None


class Finding(StrictOutput):
    path: str
    line: int = Field(ge=1)
    severity: Literal["critical", "major", "minor"]
    confidence: float = Field(ge=0, le=1)
    status: Literal["suspected", "confirmed"]
    description: str
    evidence: str


class Findings(StrictOutput):
    findings: list[Finding] = Field(max_length=30)


class RootCause(StrictOutput):
    explanation: str
    evidence: list[str]
    repair_strategy: str


class FileChange(StrictOutput):
    path: str
    before: str = Field(max_length=100000)
    after: str = Field(max_length=100000)
    explanation: str


class Repair(StrictOutput):
    changes: list[FileChange] = Field(min_length=1, max_length=10)
    explanation: str
    risks: list[str]


class RegressionTests(StrictOutput):
    content: str = Field(max_length=50000)
    covered_criteria: list[str]
    explanation: str


class IndependentReview(StrictOutput):
    recommendation: Literal["accept", "reject", "incomplete"]
    requirement_results: list[str]
    critical_security_issue: bool
    findings: list[str]
    evidence: list[str]


class Explanation(StrictOutput):
    summary: str
    evidence: list[str]
