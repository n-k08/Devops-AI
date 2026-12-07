from uuid import UUID

from fastapi import APIRouter, Query, Response
from sqlalchemy import delete, func, select

from app.api.dependencies import DB, Identity
from app.core.config import get_settings
from app.core.errors import fail
from app.database.models import Project, Repository, Task
from app.repository.manager import remove_managed
from app.schemas.projects import ProjectInput, ProjectResponse
from app.services.projects import owned_project, project_response

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("")
def list_projects(
    db: DB, identity: Identity, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)
):
    statement = select(Project).where(Project.owner_id == identity[0].id)
    total = db.scalar(select(func.count()).select_from(statement.subquery()))
    rows = db.scalars(
        statement.order_by(Project.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return {
        "items": [project_response(db, row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("", response_model=ProjectResponse, status_code=201)
def create_project(data: ProjectInput, db: DB, identity: Identity):
    project = Project(owner_id=identity[0].id, **data.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project_response(db, project)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: UUID, db: DB, identity: Identity):
    return project_response(db, owned_project(db, project_id, identity[0].id))


@router.patch("/{project_id}", response_model=ProjectResponse)
def rename_project(project_id: UUID, data: ProjectInput, db: DB, identity: Identity):
    project = owned_project(db, project_id, identity[0].id)
    project.name, project.description = data.name, data.description
    db.commit()
    db.refresh(project)
    return project_response(db, project)


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: UUID, db: DB, identity: Identity):
    project = owned_project(db, project_id, identity[0].id)
    if db.scalar(select(Task.id).where(Task.project_id == project_id).limit(1)):
        raise fail(
            409,
            "project_has_history",
            "Projects with engineering history cannot be deleted in this version",
        )
    remove_managed(get_settings().workspace_root.resolve() / str(project.id))
    db.execute(delete(Repository).where(Repository.project_id == project.id))
    db.delete(project)
    db.commit()
    return Response(status_code=204)
