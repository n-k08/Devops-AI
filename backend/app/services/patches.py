import hashlib
import shutil
from uuid import uuid4

from sqlalchemy import select

from app.core.errors import fail
from app.database.models import ApprovalRecord, CodeReview, Patch, Repository
from app.orchestration.graph import event
from app.repository.manager import (
    LANGUAGES,
    read_source,
    remove_managed,
    repository_root,
    safe_relative,
)
from app.services.projects import latest_repository
from app.services.tasks import owned_task


def owned_patch(db, patch_id, user_id):
    patch = db.get(Patch, patch_id)
    if patch is None:
        raise fail(404, "patch_not_found", "Patch not found")
    return patch, owned_task(db, patch.task_id, user_id, lock=True)


def inventory_directory(root):
    inventory, languages, digest, size = [], set(), hashlib.sha256(), 0
    for file in sorted(root.rglob("*"), key=lambda path: path.relative_to(root).as_posix()):
        if file.is_symlink():
            raise fail(409, "source_changed", "Repository contains an unexpected symbolic link")
        if not file.is_file():
            continue
        path = safe_relative(file.relative_to(root).as_posix())
        raw = file.read_bytes()
        size += len(raw)
        language = LANGUAGES.get(file.suffix.lower())
        if language:
            languages.add(language)
        inventory.append({"path": path, "type": "file", "language": language, "size": len(raw)})
        digest.update(path.encode() + b"\x00" + hashlib.sha256(raw).digest())
    return inventory, sorted(languages), digest.hexdigest(), size


def apply_snapshot(db, patch, task, actor_id, expected_digest, expected_revision, rollback=False):
    latest = latest_repository(db, task.project_id)
    if not rollback:
        if patch.status == "applied":
            return {"status": "applied", "repository_id": patch.applied_repository_id}
        review = db.scalar(
            select(CodeReview)
            .where(CodeReview.patch_id == patch.id)
            .order_by(CodeReview.created_at.desc())
            .limit(1)
        )
        if (
            patch.status != "verified"
            or task.status != "awaiting_approval"
            or not review
            or review.result.get("status") != "verified"
        ):
            raise fail(
                409,
                "verification_required",
                "Only independently verified patches awaiting approval can be applied",
            )
        if (
            expected_digest != patch.patch_digest
            or expected_revision != latest.revision
            or latest.revision != patch.base_digest
        ):
            raise fail(409, "stale_patch", "Patch digest or repository revision has changed")
    elif (
        patch.status != "applied"
        or latest.id != patch.applied_repository_id
        or latest.revision != expected_revision
    ):
        raise fail(
            409, "rollback_conflict", "Rollback requires the unchanged applied repository snapshot"
        )
    original = db.get(Repository, task.repository_id)
    source = repository_root(task.project_id, original.id)
    if inventory_directory(source)[2] != patch.base_digest:
        raise fail(409, "source_changed", "Original repository content has changed")
    new_id = uuid4()
    target = repository_root(task.project_id, new_id)
    try:
        shutil.copytree(source, target)
        if not rollback:
            for change in patch.files:
                path = safe_relative(change["path"])
                before, _ = read_source(source, path)
                if before != change["before"]:
                    raise fail(
                        409,
                        "source_changed",
                        "Original source no longer matches the verified patch",
                    )
                (target / path).write_text(change["after"], encoding="utf-8", newline="")
        inventory, languages, revision, size = inventory_directory(target)
        repo = Repository(
            id=new_id,
            project_id=task.project_id,
            source_type="rollback" if rollback else "approved_patch",
            revision=revision,
            languages=languages,
            inventory=inventory,
            file_count=len(inventory),
            total_bytes=size,
        )
        db.add(repo)
        db.flush()
        patch.status = "rolled_back" if rollback else "applied"
        if not rollback:
            patch.applied_repository_id = new_id
        task.status = "completed"
        db.add(
            ApprovalRecord(
                task_id=task.id,
                patch_id=patch.id,
                actor_id=actor_id,
                action="rollback" if rollback else "approve",
                detail={"repository_id": str(new_id), "patch_digest": patch.patch_digest},
            )
        )
        event(db, task, "approval", {"patch_id": str(patch.id), "status": patch.status})
        db.commit()
    except Exception:
        db.rollback()
        remove_managed(target)
        raise
    return {"status": patch.status, "repository_id": new_id, "revision": revision}
