from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    app_env: str = "development"
    database_url: SecretStr
    jwt_secret: SecretStr
    jwt_access_ttl_minutes: int = 15
    cors_origins: list[str] = ["http://localhost:5173"]
    workspace_root: Path = ROOT / ".workspaces"
    secret_encryption_key: SecretStr | None = None
    llm_provider: str = "gemini"
    llm_model: str = ""
    gemini_api_key: SecretStr | None = None
    groq_api_key: SecretStr | None = None
    openrouter_api_key: SecretStr | None = None
    llm_timeout_seconds: int = 45
    llm_max_retries: int = 2
    llm_fallback_provider: str = ""
    llm_fallback_model: str = ""
    sandbox_python_image: str = "devopsai-sandbox-python:local"
    sandbox_timeout_seconds: int = 60
    docker_host: str | None = None

    @field_validator("jwt_secret")
    @classmethod
    def validate_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32 or "replace-using" in value.get_secret_value():
            raise ValueError("JWT_SECRET must be a generated secret of at least 32 characters")
        return value

    @field_validator("jwt_access_ttl_minutes")
    @classmethod
    def validate_ttl(cls, value: int) -> int:
        if not 1 <= value <= 60:
            raise ValueError("JWT_ACCESS_TTL_MINUTES must be between 1 and 60")
        return value

    @field_validator("database_url")
    @classmethod
    def validate_database(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().startswith("postgresql+psycopg://"):
            raise ValueError("PostgreSQL with the psycopg driver is required")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
