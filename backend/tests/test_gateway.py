import json

import httpx
import pytest
from cryptography.fernet import Fernet
from pydantic import BaseModel, SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.models import UserSettings
from app.database.session import get_engine
from app.llm.gateway import GatewayError, LLMGateway
from app.llm.schemas import ProviderConfig
from tests.test_repositories import identity


class Output(BaseModel):
    ok: bool


def config(provider="gemini"):
    return ProviderConfig(
        provider=provider, model="test-model", api_key=SecretStr("test-only-secret")
    )


@pytest.mark.parametrize("provider", ["gemini", "groq", "openrouter"])
def test_structured_output_and_usage(provider):
    def transport(request):
        data = json.loads(request.content)
        assert "generationConfig" in data if provider == "gemini" else "response_format" in data
        if provider == "gemini":
            assert request.headers["x-goog-api-key"] == "test-only-secret"
            return httpx.Response(
                200,
                json={
                    "candidates": [{"content": {"parts": [{"text": '{"ok":true}'}]}}],
                    "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 4},
                },
            )
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": '{"ok":true}'}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    gateway = LLMGateway(config(provider), transport=httpx.MockTransport(transport))
    assert gateway.invoke("test role", {}, Output).ok
    assert gateway.usage[0].input_tokens == 10
    assert gateway.usage[0].output_tokens == 4


def test_rate_limit_backoff_and_invalid_output_are_bounded():
    calls, sleeps = [], []

    def transport(request):
        calls.append(request)
        return httpx.Response(429, json={"error": "test-only-secret must not escape"})

    gateway = LLMGateway(config(), transport=httpx.MockTransport(transport), sleep=sleeps.append)
    with pytest.raises(GatewayError, match="provider_http_429") as error:
        gateway.invoke("test", {}, Output)
    assert "test-only-secret" not in str(error.value)
    assert len(calls) == 3 and sleeps == [1, 2]
    bad = httpx.MockTransport(
        lambda request: httpx.Response(
            200, json={"candidates": [{"content": {"parts": [{"text": "invalid JSON"}]}}]}
        )
    )
    with pytest.raises(GatewayError, match="invalid_structured_output"):
        LLMGateway(config(), transport=bad, sleep=lambda seconds: None).invoke("test", {}, Output)


def test_api_key_is_encrypted_and_isolated(client, monkeypatch):
    monkeypatch.setattr(
        get_settings(), "secret_encryption_key", SecretStr(Fernet.generate_key().decode())
    )
    owner, other = identity(client), identity(client)
    response = client.put(
        "/api/v1/settings/llm",
        headers=owner,
        json={"provider": "gemini", "model": "test-model", "api_key": "test-only-private-key"},
    )
    assert response.status_code == 200 and response.json()["key_configured"]
    assert "test-only-private-key" not in response.text
    with Session(get_engine()) as db:
        saved = db.scalar(
            select(UserSettings)
            .where(UserSettings.model == "test-model")
            .order_by(UserSettings.created_at.desc())
        )
        assert saved.encrypted_api_key != "test-only-private-key"
        assert (
            Fernet(get_settings().secret_encryption_key.get_secret_value().encode()).decrypt(
                saved.encrypted_api_key.encode()
            )
            == b"test-only-private-key"
        )
    assert not client.get("/api/v1/settings/llm", headers=other).json()["key_configured"]
    removed = client.put(
        "/api/v1/settings/llm",
        headers=owner,
        json={"provider": "gemini", "model": "test-model", "clear_api_key": True},
    )
    assert not removed.json()["key_configured"]
