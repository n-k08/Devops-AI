import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class User(TimestampMixin, Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(512))
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")


class AuthSession(TimestampMixin, Base):
    __tablename__ = "auth_sessions"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Project(TimestampMixin, Base):
    __tablename__ = "projects"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")


class Repository(TimestampMixin, Base):
    __tablename__ = "repositories"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    source_type: Mapped[str] = mapped_column(String(20), default="zip")
    revision: Mapped[str] = mapped_column(String(64))
    languages: Mapped[list] = mapped_column(JSONB, default=list)
    file_count: Mapped[int]
    total_bytes: Mapped[int]
    inventory: Mapped[list] = mapped_column(JSONB, default=list)


class UserSettings(TimestampMixin, Base):
    __tablename__ = "user_settings"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), unique=True)
    provider: Mapped[str] = mapped_column(String(30))
    model: Mapped[str] = mapped_column(String(150))
    encrypted_api_key: Mapped[str | None] = mapped_column(Text)
    default_max_attempts: Mapped[int] = mapped_column(default=3)


class Task(TimestampMixin, Base):
    __tablename__ = "tasks"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id"), index=True)
    repository_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("repositories.id"))
    type: Mapped[str] = mapped_column(String(30))
    description: Mapped[str] = mapped_column(Text)
    autonomy: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30), default="queued", index=True)
    max_attempts: Mapped[int] = mapped_column(default=3)
    attempt: Mapped[int] = mapped_column(default=0)
    state: Mapped[dict] = mapped_column(JSONB, default=dict)
    error: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TaskRecord(TimestampMixin):
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    task_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tasks.id"), index=True)


class AgentRun(TaskRecord, Base):
    __tablename__ = "agent_runs"
    role: Mapped[str] = mapped_column(String(40))
    attempt: Mapped[int]
    status: Mapped[str] = mapped_column(String(30))
    output: Mapped[dict] = mapped_column(JSONB, default=dict)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AgentMessage(TaskRecord, Base):
    __tablename__ = "agent_messages"
    agent_run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agent_runs.id"))
    payload: Mapped[dict] = mapped_column(JSONB)


class Bug(TaskRecord, Base):
    __tablename__ = "bugs"
    finding: Mapped[dict] = mapped_column(JSONB)


class Patch(TaskRecord, Base):
    __tablename__ = "patches"
    version: Mapped[int]
    status: Mapped[str] = mapped_column(String(30), default="proposed")
    base_digest: Mapped[str] = mapped_column(String(64))
    patch_digest: Mapped[str] = mapped_column(String(64))
    unified_diff: Mapped[str] = mapped_column(Text)
    files: Mapped[list] = mapped_column(JSONB)
    explanation: Mapped[str] = mapped_column(Text)
    applied_repository_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("repositories.id"))


class TestRun(TaskRecord, Base):
    __tablename__ = "test_runs"
    patch_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("patches.id"))
    category: Mapped[str] = mapped_column(String(40))
    result: Mapped[dict] = mapped_column(JSONB)


class CodeReview(TaskRecord, Base):
    __tablename__ = "code_reviews"
    patch_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("patches.id"))
    verifier_run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agent_runs.id"))
    result: Mapped[dict] = mapped_column(JSONB)


class MemoryItem(TaskRecord, Base):
    __tablename__ = "memory_items"
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id"), index=True)
    content: Mapped[dict] = mapped_column(JSONB)


class ExecutionLog(TaskRecord, Base):
    __tablename__ = "execution_logs"
    test_run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("test_runs.id"))
    text: Mapped[str] = mapped_column(Text)


class LLMUsage(TaskRecord, Base):
    __tablename__ = "llm_usage"
    agent_run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agent_runs.id"))
    usage: Mapped[dict] = mapped_column(JSONB)


class ApprovalRecord(TaskRecord, Base):
    __tablename__ = "approval_records"
    patch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("patches.id"))
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(30))
    detail: Mapped[dict] = mapped_column(JSONB)


class TaskEvent(TaskRecord, Base):
    __tablename__ = "task_events"
    sequence: Mapped[int]
    payload: Mapped[dict] = mapped_column(JSONB)
