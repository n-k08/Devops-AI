from cryptography.fernet import Fernet, InvalidToken
from pydantic import SecretStr
from sqlalchemy import select

from app.core.config import get_settings
from app.core.errors import fail
from app.database.models import UserSettings
from app.llm.schemas import ProviderConfig


def encryption():
    key = get_settings().secret_encryption_key
    if not key or not key.get_secret_value():
        raise fail(503, "encryption_unconfigured", "Server encryption is not configured")
    try:
        return Fernet(key.get_secret_value().encode())
    except ValueError:
        raise fail(503, "encryption_unconfigured", "Server encryption is not configured") from None


def saved_settings(db, user_id):
    return db.scalar(select(UserSettings).where(UserSettings.user_id == user_id))


def resolve_config(db, user_id):
    settings = get_settings()
    saved = saved_settings(db, user_id)
    provider = saved.provider if saved else settings.llm_provider
    model = saved.model if saved else settings.llm_model
    key = getattr(settings, f"{provider}_api_key", None)
    if saved and saved.encrypted_api_key:
        try:
            key = SecretStr(encryption().decrypt(saved.encrypted_api_key.encode()).decode())
        except InvalidToken:
            raise fail(
                503, "key_decryption_failed", "The saved provider key cannot be decrypted"
            ) from None
    if not model or not key or not key.get_secret_value():
        raise fail(
            409, "provider_unconfigured", "Configure a provider model and API key in Settings"
        )
    return ProviderConfig(provider=provider, model=model, api_key=key)


def safe_settings(db, user_id):
    settings = get_settings()
    saved = saved_settings(db, user_id)
    provider = saved.provider if saved else settings.llm_provider
    env_key = getattr(settings, f"{provider}_api_key", None)
    return {
        "provider": provider,
        "model": saved.model if saved else settings.llm_model,
        "key_configured": bool(
            (saved and saved.encrypted_api_key) or (env_key and env_key.get_secret_value())
        ),
        "default_max_attempts": saved.default_max_attempts if saved else 3,
    }


def save_settings(db, user_id, data):
    saved = saved_settings(db, user_id)
    if saved is None:
        saved = UserSettings(user_id=user_id)
        db.add(saved)
    if data.provider != saved.provider or data.clear_api_key:
        saved.encrypted_api_key = None
    if data.api_key and data.api_key.get_secret_value():
        saved.encrypted_api_key = (
            encryption().encrypt(data.api_key.get_secret_value().encode()).decode()
        )
    saved.provider, saved.model = data.provider, data.model
    saved.default_max_attempts = data.default_max_attempts
    db.commit()
    return safe_settings(db, user_id)
