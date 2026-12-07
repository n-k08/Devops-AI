from sqlalchemy import select

from app.core.errors import fail
from app.database.models import Project, Task


def owned_task(db, task_id, user_id, *, lock=False):
    statement = select(Task).join(Project).where(Task.id == task_id, Project.owner_id == user_id)
    if lock:
        statement = statement.with_for_update(of=Task)
    task = db.scalar(statement)
    if task is None:
        raise fail(404, "task_not_found", "Task not found")
    return task


def task_response(task):
    return {
        "id": task.id,
        "project_id": task.project_id,
        "repository_id": task.repository_id,
        "type": task.type,
        "description": task.description,
        "status": task.status,
        "autonomy": task.autonomy,
        "max_attempts": task.max_attempts,
        "current_attempt": task.attempt,
        "created_at": task.created_at,
        "started_at": task.started_at,
        "completed_at": task.completed_at,
        "error": task.error,
        "state": task.state,
    }
