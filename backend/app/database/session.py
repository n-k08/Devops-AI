from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import get_settings


@lru_cache
def get_engine():
    url = make_url(get_settings().database_url.get_secret_value())
    # Compose publishes on IPv4 loopback. Avoid failed IPv6 localhost attempts
    # on Windows before psycopg retries the actual published interface.
    if url.host == "localhost":
        url = url.set(host="127.0.0.1")
    return create_engine(
        url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
        hide_parameters=True,
    )


def get_db():
    with Session(get_engine()) as session:
        yield session
