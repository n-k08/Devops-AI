from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from app.core.config import Settings

password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("unused-dummy-password-for-timing")


def create_token(user_id: UUID, session_id: UUID, settings: Settings) -> tuple[str, datetime]:
    now = datetime.now(UTC)
    expires = now + timedelta(minutes=settings.jwt_access_ttl_minutes)
    token = jwt.encode(
        {
            "sub": str(user_id),
            "sid": str(session_id),
            "iat": now,
            "exp": expires,
            "iss": "devopsai",
            "aud": "devopsai-api",
        },
        settings.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    return token, expires


def decode_token(token: str, settings: Settings) -> dict:
    return jwt.decode(
        token,
        settings.jwt_secret.get_secret_value(),
        algorithms=["HS256"],
        issuer="devopsai",
        audience="devopsai-api",
        options={"require": ["sub", "sid", "exp", "iat", "iss", "aud"]},
    )
