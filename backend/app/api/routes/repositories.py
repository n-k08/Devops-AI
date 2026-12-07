import json
import zipfile
from uuid import UUID, uuid4

from fastapi import APIRouter, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.dependencies import DB, Identity
from app.core.errors import fail
from app.database.models import Repository
from app.repository.manager import (
    MAX_UPLOAD,
    extract_archive,
    read_source,
    remove_managed,
    repository_root,
)
from app.schemas.projects import GitHubImport, RepositoryResponse
from app.services.projects import latest_repository, owned_project

router = APIRouter(prefix="/projects/{project_id}", tags=["Repositories"])


@router.post("/github", response_model=RepositoryResponse, status_code=201)
def import_github(project_id: UUID, payload: GitHubImport, db: DB, identity: Identity):
    from app.repository.github import download_snapshot

    owned_project(db, project_id, identity[0].id)
    snapshot = download_snapshot(
        payload.url,
        payload.ref,
        payload.token.get_secret_value() if payload.token else None,
    )
    repo_id = uuid4()
    root = repository_root(project_id, repo_id)
    try:
        inventory, languages, revision, total = extract_archive(snapshot, root, github=True)
        repo = Repository(
            id=repo_id,
            project_id=project_id,
            source_type="github",
            revision=revision,
            languages=languages,
            file_count=len(inventory),
            total_bytes=total,
            inventory=inventory,
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)
        return repo
    except (zipfile.BadZipFile, OSError, RuntimeError, ValueError):
        remove_managed(root)
        raise fail(
            422, "invalid_archive", "GitHub snapshot could not be safely extracted"
        ) from None
    except Exception:
        remove_managed(root)
        raise
    finally:
        snapshot.close()


@router.post("/upload", response_model=RepositoryResponse, status_code=201)
def upload(project_id: UUID, file: UploadFile, db: DB, identity: Identity):
    owned_project(db, project_id, identity[0].id)
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise fail(422, "zip_required", "Please upload a ZIP repository")
    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(0)
    if size > MAX_UPLOAD:
        raise fail(413, "upload_limit", "ZIP uploads are limited to 20 MiB")
    repo_id = uuid4()
    root = repository_root(project_id, repo_id)
    try:
        inventory, languages, revision, total = extract_archive(file.file, root)
    except (zipfile.BadZipFile, OSError, RuntimeError, ValueError):
        raise fail(
            422, "invalid_archive", "The ZIP archive could not be safely extracted"
        ) from None
    repo = Repository(
        id=repo_id,
        project_id=project_id,
        revision=revision,
        languages=languages,
        file_count=len(inventory),
        total_bytes=total,
        inventory=inventory,
    )
    try:
        db.add(repo)
        db.commit()
        db.refresh(repo)
    except Exception:
        remove_managed(root)
        raise
    return repo


def selected_repository(db: Session, project_id: UUID, repository_id: UUID | None):
    if repository_id is None:
        return latest_repository(db, project_id)
    repo = db.get(Repository, repository_id)
    if repo is None or repo.project_id != project_id:
        raise fail(404, "repository_not_found", "Repository not found")
    return repo


@router.get("/structure")
def structure(project_id: UUID, db: DB, identity: Identity, repository_id: UUID | None = None):
    owned_project(db, project_id, identity[0].id)
    repo = selected_repository(db, project_id, repository_id)
    return {"repository_id": repo.id, "entries": repo.inventory, "truncated": False}


@router.get("/files")
def source(
    project_id: UUID,
    db: DB,
    identity: Identity,
    path: str = Query(min_length=1, max_length=1024),
    repository_id: UUID | None = None,
):
    owned_project(db, project_id, identity[0].id)
    repo = selected_repository(db, project_id, repository_id)
    content, digest = read_source(repository_root(project_id, repo.id), path)
    return {
        "repository_id": repo.id,
        "path": path,
        "content": content,
        "sha256": digest,
        "language": next(
            (item["language"] for item in repo.inventory if item["path"] == path), None
        ),
    }


@router.get("/stack")
def stack(project_id: UUID, db: DB, identity: Identity):
    owned_project(db, project_id, identity[0].id)
    repo = latest_repository(db, project_id)
    dependencies = set()
    manifests = []
    for entry in repo.inventory:
        path = entry["path"]
        if path.split("/")[-1] != "package.json" or "node_modules" in path.split("/"):
            continue
        if len(manifests) >= 50:
            break
        manifests.append(path)
        try:
            content, _ = read_source(repository_root(project_id, repo.id), path)
            package = json.loads(content)
            for field in ("dependencies", "devDependencies"):
                values = package.get(field, {})
                if isinstance(values, dict):
                    dependencies.update(values)
        except (ValueError, AttributeError):
            continue
    components = [
        name
        for name, present in (
            ("MongoDB", bool({"mongoose", "mongodb"} & dependencies)),
            ("Express", "express" in dependencies),
            ("React", "react" in dependencies),
            ("Node.js", bool(manifests)),
        )
        if present
    ]
    return {
        "stack": "MERN" if len(components) == 4 else " / ".join(components),
        "components": components,
        "manifests": manifests,
        "execution_supported": False,
    }
