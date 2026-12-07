import re

from sqlalchemy import select

from app.database.models import MemoryItem


def retrieve(db, project_id, description: str):
    words = set(re.findall(r"[a-zA-Z_]{3,}", description.lower()))
    candidates = list(
        db.scalars(
            select(MemoryItem)
            .where(MemoryItem.project_id == project_id)
            .order_by(MemoryItem.created_at.desc())
            .limit(100)
        )
    )
    scored = []
    for row in candidates:
        context = str(row.content).lower()
        score = sum(word in context for word in words)
        if score:
            scored.append((score, row))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [
        {
            "memory_id": str(row.id),
            "task_id": str(row.task_id),
            "context": row.content,
            "retrieval": "keyword_overlap",
            "score": score,
        }
        for score, row in scored[:3]
    ]
