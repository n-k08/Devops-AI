from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator


class GitHubImport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(max_length=300)
    ref: str = Field(default="", max_length=200, pattern=r"^[^\x00-\x20]*$")
    token: SecretStr | None = Field(default=None, max_length=500)


class ProjectInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Project name cannot be blank")
        return value


class RepositoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    source_type: str
    revision: str
    languages: list[str]
    file_count: int
    total_bytes: int
    created_at: datetime


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    description: str
    created_at: datetime
    updated_at: datetime
    repository: RepositoryResponse | None = None
