from uuid import uuid4

import pytest
from pydantic import SecretStr, ValidationError

from app.core.config import Settings, get_settings
from app.core.security import create_token, decode_token, password_hash


def test_passwords_use_random_salted_hashes():
    first, second = password_hash.hash("a long password"), password_hash.hash("a long password")
    assert first != second
    assert password_hash.verify("a long password", first)
    assert not password_hash.verify("a wrong password", first)


def test_token_is_bound_to_user_and_session():
    user_id, session_id = uuid4(), uuid4()
    token, _ = create_token(user_id, session_id, get_settings())
    claims = decode_token(token, get_settings())
    assert claims["sub"] == str(user_id)
    assert claims["sid"] == str(session_id)
    assert claims["aud"] == "devopsai-api"


def test_weak_secret_rejected_and_secret_repr_redacted():
    with pytest.raises(ValidationError):
        Settings(jwt_secret=SecretStr("weak"))
    assert get_settings().jwt_secret.get_secret_value() not in repr(get_settings())
