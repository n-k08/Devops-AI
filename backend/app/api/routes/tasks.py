import asyncio
import json
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Query
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import DB, Identity
from app.core.errors import fail
from app.database.models import (
    AgentRun,
    AuthSession,
    Bug,
    CodeReview,
    Patch,
    Project,
    Repository,
    Task,
    TaskEvent,
    TestRun,
)
from app.database.session import get_engine
from app.orchestration.graph import event
from app.schemas.engineering import CreateTask
from app.services.llm_settings import resolve_config
from app.services.projects import owned_project
from app.services.tasks import owned_task, task_response

router = APIRouter(prefix="/tasks", tags=["Engineering tasks"])


class Clarification(BaseModel):
    answer: str = Field(min_length=3, max_length=4000)


@router.post("/{task_id}/clarification", status_code=202)
def clarify(task_id: UUID, data: Clarification, db: DB, identity: Identity):
    task = owned_task(db, task_id, identity[0].id, lock=True)
    if task.status != "awaiting_clarification":
        raise fail(409, "clarification_not_requested", "This task is not waiting for clarification")
    if len(task.description) + len(data.answer) > 16000:
        raise fail(
            422, "clarification_limit", "Clarification history exceeds the task context limit"
        )
    task.description += "\nUser clarification: " + data.answer
    task.status = "queued"
    event(db, task, "status", {"status": "queued"})
    db.commit()
    return task_response(task)


@router.post("", status_code=202)
def create_task(data: CreateTask, db: DB, identity: Identity):
    owned_project(db, data.project_id, identity[0].id)
    db.scalar(select(Project).where(Project.id == data.project_id).with_for_update())
    repo = db.get(Repository, data.repository_id)
    if repo is None or repo.project_id != data.project_id:
        raise fail(404, "repository_not_found", "Repository not found")
    if "Python" not in repo.languages:
        raise fail(
            422, "language_unsupported", "Engineering tasks currently support Python repositories"
        )
    if data.type not in ("bug_fix", "review", "explanation"):
        raise fail(
            422,
            "workflow_unsupported",
            "Feature, refactoring and test-generation workflows are pending",
        )
    resolve_config(db, identity[0].id)
    if db.scalar(
        select(Task.id)
        .where(Task.project_id == data.project_id, Task.status.in_(["queued", "running"]))
        .limit(1)
    ):
        raise fail(409, "task_active", "Wait for the current project task to finish")
    task = Task(**data.model_dump())
    db.add(task)
    db.flush()
    event(db, task, "status", {"status": "queued"})
    db.commit()
    db.refresh(task)
    return task_response(task)


@router.get("")
def list_tasks(
    db: DB,
    identity: Identity,
    project_id: UUID | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    statement = select(Task).join(Project).where(Project.owner_id == identity[0].id)
    if project_id:
        statement = statement.where(Task.project_id == project_id)
    total = db.scalar(select(func.count()).select_from(statement.subquery()))
    rows = db.scalars(
        statement.order_by(Task.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    )
    return {
        "items": [task_response(row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{task_id}")
def get_task(task_id: UUID, db: DB, identity: Identity):
    return task_response(owned_task(db, task_id, identity[0].id))


@router.get("/{task_id}/agents")
def agents(task_id: UUID, db: DB, identity: Identity):
    owned_task(db, task_id, identity[0].id)
    return {
        "items": [
            {
                "id": row.id,
                "role": row.role,
                "attempt": row.attempt,
                "status": row.status,
                "output": row.output,
                "started_at": row.started_at,
                "completed_at": row.completed_at,
            }
            for row in db.scalars(
                select(AgentRun).where(AgentRun.task_id == task_id).order_by(AgentRun.created_at)
            )
        ]
    }


@router.get("/{task_id}/bugs")
def bugs(task_id: UUID, db: DB, identity: Identity):
    owned_task(db, task_id, identity[0].id)
    return {"items": [row.finding for row in db.scalars(select(Bug).where(Bug.task_id == task_id))]}


@router.get("/{task_id}/root-cause")
def root_cause(task_id: UUID, db: DB, identity: Identity):
    return owned_task(db, task_id, identity[0].id).state.get("root_cause")


@router.get("/{task_id}/patches")
def patches(task_id: UUID, db: DB, identity: Identity):
    owned_task(db, task_id, identity[0].id)
    return {
        "items": [
            {
                "id": row.id,
                "version": row.version,
                "status": row.status,
                "patch_digest": row.patch_digest,
                "base_digest": row.base_digest,
                "unified_diff": row.unified_diff,
                "files": row.files,
                "explanation": row.explanation,
            }
            for row in db.scalars(
                select(Patch).where(Patch.task_id == task_id).order_by(Patch.version)
            )
        ]
    }


@router.get("/{task_id}/tests")
def tests(task_id: UUID, db: DB, identity: Identity):
    owned_task(db, task_id, identity[0].id)
    return {
        "items": [
            {"id": row.id, "patch_id": row.patch_id, "category": row.category, "result": row.result}
            for row in db.scalars(
                select(TestRun).where(TestRun.task_id == task_id).order_by(TestRun.created_at)
            )
        ]
    }


@router.get("/{task_id}/review")
def review(task_id: UUID, db: DB, identity: Identity):
    owned_task(db, task_id, identity[0].id)
    result = db.scalar(
        select(CodeReview)
        .where(CodeReview.task_id == task_id)
        .order_by(CodeReview.created_at.desc())
        .limit(1)
    )
    return result.result if result else {"status": "pending"}


@router.get("/{task_id}/report")
def report(task_id: UUID, db: DB, identity: Identity):
    result = task_response(owned_task(db, task_id, identity[0].id))
    result["agents"] = agents(task_id, db, identity)["items"]
    result["patches"] = patches(task_id, db, identity)["items"]
    result["test_runs"] = tests(task_id, db, identity)["items"]
    from app.database.models import LLMUsage
    from app.schemas.projects import RepositoryResponse

    repo = db.get(Repository, result["repository_id"])
    result["repository"] = RepositoryResponse.model_validate(repo).model_dump(mode="json")
    result["llm_usage"] = [
        row.usage for row in db.scalars(select(LLMUsage).where(LLMUsage.task_id == task_id))
    ]
    return result


@router.get("/{task_id}/report/export")
def export(task_id: UUID, db: DB, identity: Identity, format: str = "json"):
    if format != "json":
        raise fail(422, "format_unavailable", "PDF exports are pending; use JSON")
    from fastapi.encoders import jsonable_encoder

    return JSONResponse(
        jsonable_encoder(report(task_id, db, identity)),
        headers={"Content-Disposition": f'attachment; filename="devopsai-{task_id}.json"'},
    )


@router.get("/{task_id}/events")
def events(
    task_id: UUID, db: DB, identity: Identity, last_event_id: Annotated[int, Header(ge=0)] = 0
):
    owned_task(db, task_id, identity[0].id)
    session_id = identity[1].id

    async def stream():
        cursor = last_event_id
        while True:
            with Session(get_engine()) as connection:
                auth = connection.get(AuthSession, session_id)
                if not auth or auth.revoked_at or auth.expires_at <= datetime.now(UTC):
                    break
                rows = list(
                    connection.scalars(
                        select(TaskEvent)
                        .where(TaskEvent.task_id == task_id, TaskEvent.sequence > cursor)
                        .order_by(TaskEvent.sequence)
                    )
                )
                status = connection.get(Task, task_id).status
            for row in rows:
                cursor = row.sequence
                yield f"id: {cursor}\nevent: workflow\ndata: {json.dumps(row.payload)}\n\n"
            if status not in ("queued", "running"):
                break
            yield ": heartbeat\n\n"
            await asyncio.sleep(1)

    return StreamingResponse(
        stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
    )
