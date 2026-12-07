from pathlib import Path

from alembic.script import ScriptDirectory
from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import DB
from app.core.errors import fail

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/live")
def live():
    return {"status": "ok", "service": "devopsai-api"}


@router.get("/ready")
def ready(db: DB):
    try:
        db.execute(text("SELECT id FROM users LIMIT 0"))
        version = db.scalar(text("SELECT version_num FROM alembic_version"))
        expected = ScriptDirectory(
            str(Path(__file__).resolve().parents[2] / "database" / "migrations")
        ).get_current_head()
        if version != expected:
            raise fail(503, "migrations_pending", "Database migrations must be applied")
    except SQLAlchemyError:
        raise fail(503, "database_unavailable", "Database or migrations are not ready") from None
    return {"status": "ready", "database": "connected"}
