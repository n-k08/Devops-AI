from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.api.dependencies import DB, Identity
from app.core.errors import fail
from app.database.models import ApprovalRecord
from app.services.patches import apply_snapshot, owned_patch

router = APIRouter(prefix="/patches", tags=["Patch approval"])


class Approval(BaseModel):
    expected_digest: str = Field(min_length=64, max_length=64)
    expected_revision: str = Field(min_length=64, max_length=64)


class Rollback(BaseModel):
    expected_applied_revision: str = Field(min_length=64, max_length=64)


@router.get("/{patch_id}")
def get_patch(patch_id: UUID, db: DB, identity: Identity):
    patch, _ = owned_patch(db, patch_id, identity[0].id)
    return {
        "id": patch.id,
        "task_id": patch.task_id,
        "status": patch.status,
        "files": patch.files,
        "unified_diff": patch.unified_diff,
        "patch_digest": patch.patch_digest,
        "base_digest": patch.base_digest,
        "explanation": patch.explanation,
    }


@router.get("/{patch_id}/download")
def download(patch_id: UUID, db: DB, identity: Identity):
    patch, _ = owned_patch(db, patch_id, identity[0].id)
    return Response(
        patch.unified_diff,
        media_type="text/x-diff",
        headers={"Content-Disposition": f'attachment; filename="{patch.id}.patch"'},
    )


@router.post("/{patch_id}/approve")
def approve(patch_id: UUID, data: Approval, db: DB, identity: Identity):
    patch, task = owned_patch(db, patch_id, identity[0].id)
    return apply_snapshot(
        db, patch, task, identity[0].id, data.expected_digest, data.expected_revision
    )


@router.post("/{patch_id}/reject")
def reject(patch_id: UUID, db: DB, identity: Identity):
    patch, task = owned_patch(db, patch_id, identity[0].id)
    if task.status in ("queued", "running"):
        raise fail(
            409, "task_active", "Wait for active execution to finish before rejecting a patch"
        )
    if patch.status not in ("verified", "tested", "proposed", "failed"):
        raise fail(409, "invalid_patch_state", "This patch cannot be rejected in its current state")
    patch.status, task.status = "rejected", "completed"
    db.add(
        ApprovalRecord(
            task_id=task.id, patch_id=patch.id, actor_id=identity[0].id, action="reject", detail={}
        )
    )
    db.commit()
    return {"status": "rejected"}


@router.post("/{patch_id}/rollback")
def rollback(patch_id: UUID, data: Rollback, db: DB, identity: Identity):
    patch, task = owned_patch(db, patch_id, identity[0].id)
    return apply_snapshot(
        db,
        patch,
        task,
        identity[0].id,
        patch.patch_digest,
        data.expected_applied_revision,
        rollback=True,
    )
