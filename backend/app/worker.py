"""Run separately: python -m app.worker. Tasks and transitions are persisted."""

import logging
import time
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import Project, Task
from app.database.session import get_engine
from app.llm.gateway import LLMGateway
from app.orchestration.graph import Workflow, event
from app.services.llm_settings import resolve_config

logger = logging.getLogger("devopsai.worker")


def process_one():
    with Session(get_engine()) as db:
        task = db.scalar(
            select(Task)
            .where(Task.status == "queued")
            .order_by(Task.created_at)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if task is None:
            return False
        task.status, task.started_at = "running", datetime.now(UTC)
        event(db, task, "status", {"status": "running"})
        db.commit()
        try:
            owner = db.get(Project, task.project_id).owner_id
            Workflow(db, task, LLMGateway(resolve_config(db, owner))).run()
        except Exception as error:
            db.rollback()
            task.status, task.error = "human_intervention", type(error).__name__
            task.completed_at = datetime.now(UTC)
            event(db, task, "status", {"status": task.status, "error": task.error})
            db.commit()
            logger.error("Task %s stopped with %s", task.id, type(error).__name__)
        return True


def recover_interrupted():
    # Preserve evidence and stop rather than replay unknown external side effects.
    with Session(get_engine()) as db:
        cutoff = datetime.now(UTC) - timedelta(minutes=15)
        for task in db.scalars(
            select(Task).where(Task.status == "running", Task.updated_at < cutoff)
        ):
            task.status, task.error = (
                "human_intervention",
                "Interrupted worker; inspect retained evidence",
            )
            event(db, task, "status", {"status": task.status})
        db.commit()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    recover_interrupted()
    while True:
        try:
            if not process_one():
                time.sleep(2)
        except KeyboardInterrupt:
            break
        except Exception as error:
            logger.error("Worker unavailable: %s", type(error).__name__)
            time.sleep(5)
