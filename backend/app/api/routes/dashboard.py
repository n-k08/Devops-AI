from uuid import UUID

from fastapi import APIRouter, Query, Response
from sqlalchemy import String, cast, func, select

from app.api.dependencies import DB, Identity
from app.core.errors import fail
from app.database.models import Bug, MemoryItem, Patch, Project, Repository, Task
from app.services.projects import owned_project, project_response
from app.services.tasks import task_response

router = APIRouter(tags=["Dashboard and memory"])


@router.get("/dashboard")
def dashboard(db: DB, identity: Identity):
    projects = list(
        db.scalars(
            select(Project)
            .where(Project.owner_id == identity[0].id)
            .order_by(Project.created_at.desc())
        )
    )
    ids = [project.id for project in projects]
    tasks = list(
        db.scalars(select(Task).where(Task.project_id.in_(ids)).order_by(Task.created_at.desc()))
    )
    task_ids = [task.id for task in tasks]
    patches = list(db.scalars(select(Patch).where(Patch.task_id.in_(task_ids))))
    language_counts = {}
    for project in projects:
        repo = db.scalar(
            select(Repository)
            .where(Repository.project_id == project.id)
            .order_by(Repository.created_at.desc())
            .limit(1)
        )
        for language in repo.languages if repo else []:
            language_counts[language] = language_counts.get(language, 0) + 1
    statuses = {}
    for task in tasks:
        statuses[task.status] = statuses.get(task.status, 0) + 1
    return {
        "total_projects": len(projects),
        "total_tasks": len(tasks),
        "bugs_detected": db.scalar(
            select(func.count()).select_from(Bug).where(Bug.task_id.in_(task_ids))
        ),
        "verified_patches": sum(
            patch.status in ("verified", "applied", "rolled_back") for patch in patches
        ),
        "failed_repairs": sum(patch.status == "failed" for patch in patches),
        "completed_tasks": sum(task.status == "completed" for task in tasks),
        "recent_projects": [project_response(db, project) for project in projects[:5]],
        "recent_tasks": [task_response(task) for task in tasks[:5]],
        "status_distribution": statuses,
        "language_distribution": language_counts,
    }


@router.get("/projects/{project_id}/memory")
def memory(project_id: UUID, db: DB, identity: Identity, q: str = Query("", max_length=200)):
    owned_project(db, project_id, identity[0].id)
    statement = select(MemoryItem).where(MemoryItem.project_id == project_id)
    if q:
        statement = statement.where(cast(MemoryItem.content, String).contains(q, autoescape=True))
    return {
        "items": [
            {
                "id": row.id,
                "task_id": row.task_id,
                "content": row.content,
                "created_at": row.created_at,
            }
            for row in db.scalars(statement.order_by(MemoryItem.created_at.desc()).limit(100))
        ]
    }


@router.delete("/projects/{project_id}/memory/{memory_id}", status_code=204)
def delete_memory(project_id: UUID, memory_id: UUID, db: DB, identity: Identity):
    owned_project(db, project_id, identity[0].id)
    row = db.get(MemoryItem, memory_id)
    if row is None or row.project_id != project_id:
        raise fail(404, "memory_not_found", "Memory record not found")
    db.delete(row)
    db.commit()
    return Response(status_code=204)
