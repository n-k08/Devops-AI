import uuid
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_token
from app.database.models import AuthSession, User
from app.database.session import get_engine


def credentials():
    return {
        "email": f"user-{uuid.uuid4().hex}@example.com",
        "password": "Secure-testing-password42",
    }


def test_register_login_and_server_side_logout(client):
    data = credentials()
    response = client.post("/api/v1/auth/register", json=data)
    assert response.status_code == 201
    assert set(response.json()) == {"id", "email", "created_at"}
    assert "password" not in response.text
    with Session(get_engine()) as db:
        user = db.scalar(select(User).where(User.email == data["email"]))
        assert user.password_hash.startswith("$argon2id$")
        assert data["password"] not in user.password_hash
    token = client.post("/api/v1/auth/login", json=data).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/auth/me", headers=headers).json()["email"] == data["email"]
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_duplicate_normalized_email_and_bad_login(client):
    data = credentials()
    assert client.post("/api/v1/auth/register", json=data).status_code == 201
    assert (
        client.post(
            "/api/v1/auth/register", json={**data, "email": data["email"].upper()}
        ).status_code
        == 409
    )
    response = client.post("/api/v1/auth/login", json={**data, "password": "incorrect-password"})
    assert response.status_code == 401
    assert "incorrect-password" not in response.text


def test_validation_redacts_password_input(client):
    response = client.post("/api/v1/auth/register", json={"email": "invalid", "password": "xyZ7!"})
    assert response.status_code == 422
    assert "xyZ7!" not in response.text
    assert "invalid" not in response.text
    assert response.json()["request_id"] == response.headers["X-Request-ID"]


def test_expired_forged_and_missing_sessions_are_rejected(client):
    data = credentials()
    user_id = uuid.UUID(client.post("/api/v1/auth/register", json=data).json()["id"])
    settings = get_settings()
    orphan, _ = create_token(user_id, uuid.uuid4(), settings)
    with Session(get_engine()) as db:
        session = AuthSession(user_id=user_id, expires_at=datetime.now(UTC) + timedelta(minutes=5))
        db.add(session)
        db.commit()
        valid, _ = create_token(user_id, session.id, settings)
        expired_claims = jwt.decode(valid, options={"verify_signature": False})
        expired_claims["exp"] = int((datetime.now(UTC) - timedelta(seconds=1)).timestamp())
        expired = jwt.encode(
            expired_claims, settings.jwt_secret.get_secret_value(), algorithm="HS256"
        )
    forged = jwt.encode(expired_claims, "x" * 48, algorithm="HS256")
    for token in [orphan, expired, forged, "malformed"]:
        assert (
            client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code
            == 401
        )
    assert client.get("/api/v1/auth/me").status_code == 401


def test_health_and_rate_limit(client):
    assert client.get("/api/v1/health/live").status_code == 200
    assert client.get("/api/v1/health/ready").json()["database"] == "connected"
    data = credentials()
    for _ in range(20):
        assert client.post("/api/v1/auth/login", json=data).status_code == 401
    assert client.post("/api/v1/auth/login", json=data).status_code == 429


def test_inactive_account_cannot_authenticate(client):
    data = credentials()
    client.post("/api/v1/auth/register", json=data)
    token = client.post("/api/v1/auth/login", json=data).json()["access_token"]
    with Session(get_engine()) as db:
        user = db.scalar(select(User).where(User.email == data["email"]))
        user.active = False
        db.commit()
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code
        == 401
    )
    assert client.post("/api/v1/auth/login", json=data).status_code == 401


def test_request_size_is_bounded_before_parsing(client):
    response = client.post("/api/v1/auth/register", content=b"x" * 70000)
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "request_limit"
