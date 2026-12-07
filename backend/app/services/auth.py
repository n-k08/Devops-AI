import threading
import time
from collections import defaultdict, deque

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import fail
from app.core.security import DUMMY_HASH, create_token, password_hash
from app.database.models import AuthSession, User
from app.schemas.auth import Credentials, TokenResponse, UserResponse


class AuthLimiter:
    """Bounded per-process development limiter; edge limits required in production."""

    def __init__(self):
        self.buckets = defaultdict(deque)
        self.lock = threading.Lock()

    def check(self, key: str):
        now = time.monotonic()
        with self.lock:
            for old_key in list(self.buckets):
                bucket = self.buckets[old_key]
                while bucket and bucket[0] <= now - 60:
                    bucket.popleft()
                if not bucket:
                    del self.buckets[old_key]
            if len(self.buckets) >= 10000 and key not in self.buckets:
                raise fail(429, "rate_limited", "Please try again later")
            bucket = self.buckets[key]
            if len(bucket) >= 20:
                raise fail(429, "rate_limited", "Too many authentication attempts; try in a minute")
            bucket.append(now)


limiter = AuthLimiter()


def register(db: Session, data: Credentials) -> User:
    user = User(
        email=str(data.email), password_hash=password_hash.hash(data.password.get_secret_value())
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise fail(409, "email_exists", "An account with this email already exists") from None
    db.refresh(user)
    return user


def login(db: Session, data: Credentials) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == str(data.email)))
    valid = password_hash.verify(
        data.password.get_secret_value(), user.password_hash if user else DUMMY_HASH
    )
    if not valid or user is None or not user.active:
        raise fail(401, "invalid_credentials", "Invalid email or password")
    session = AuthSession(user_id=user.id)
    # Generate the ID before encoding; SQLAlchemy defaults execute only at flush.
    import uuid

    session.id = uuid.uuid4()
    token, expires = create_token(user.id, session.id, get_settings())
    session.expires_at = expires
    db.add(session)
    db.commit()
    return TokenResponse(
        access_token=token,
        expires_in=get_settings().jwt_access_ttl_minutes * 60,
        user=UserResponse.model_validate(user),
    )
