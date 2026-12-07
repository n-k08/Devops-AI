from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import fail
from app.database.models import Project, Repository
from app.schemas.projects import ProjectResponse, RepositoryResponse


def owned_project(db: Session, project_id: UUID, owner_id: UUID) -> Project:
    project = db.scalar(
        select(Project).where(Project.id == project_id, Project.owner_id == owner_id)
    )
    if project is None:
        raise fail(404, "project_not_found", "Project not found")
    return project


def latest_repository(db: Session, project_id: UUID) -> Repository:
    repo = db.scalar(
        select(Repository)
        .where(Repository.project_id == project_id)
        .order_by(Repository.created_at.desc(), Repository.id.desc())
        .limit(1)
    )
    if repo is None:
        raise fail(404, "repository_not_found", "Upload a repository to this project first")
    return repo


def project_response(db: Session, project: Project) -> ProjectResponse:
    result = ProjectResponse.model_validate(project)
    repo = db.scalar(
        select(Repository)
        .where(Repository.project_id == project.id)
        .order_by(Repository.created_at.desc(), Repository.id.desc())
        .limit(1)
    )
    if repo:
        result.repository = RepositoryResponse.model_validate(repo)
    return result
