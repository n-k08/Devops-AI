from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import fail
from app.core.security import decode_token
from app.database.models import AuthSession, User
from app.database.session import get_db

DB = Annotated[Session, Depends(get_db)]
bearer = HTTPBearer(auto_error=False)


def get_identity(
    db: DB,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> tuple[User, AuthSession]:
    error = fail(401, "unauthorized", "Authentication is required or the session has expired")
    if credentials is None:
        raise error
    try:
        payload = decode_token(credentials.credentials, get_settings())
        user_id, session_id = UUID(payload["sub"]), UUID(payload["sid"])
    except (InvalidTokenError, ValueError, KeyError, TypeError):
        raise error from None
    session = db.get(AuthSession, session_id)
    if (
        session is None
        or session.user_id != user_id
        or session.revoked_at is not None
        or session.expires_at <= datetime.now(UTC)
    ):
        raise error
    user = db.get(User, user_id)
    if user is None or not user.active:
        raise error
    return user, session


Identity = Annotated[tuple[User, AuthSession], Depends(get_identity)]
