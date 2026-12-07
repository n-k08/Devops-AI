from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr

Provider = Literal["gemini", "groq", "openrouter"]


class LLMSettingsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: Provider
    model: str = Field(min_length=1, max_length=150, pattern=r"^[a-zA-Z0-9_./:@-]+$")
    api_key: SecretStr | None = Field(default=None, max_length=4096)
    clear_api_key: bool = False
    default_max_attempts: int = Field(default=3, ge=1, le=3)


class ConnectionResult(BaseModel):
    ok: bool
    latency_ms: int
    error_code: str | None = None


class ProviderConfig(BaseModel):
    provider: Provider
    model: str
    api_key: SecretStr


class Usage(BaseModel):
    provider: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    duration_ms: int
