import time

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.llm.providers.http_provider import complete
from app.llm.schemas import ProviderConfig, Usage


class GatewayError(Exception):
    """A safe, bounded provider failure without raw provider payloads."""


class LLMGateway:
    def __init__(self, config: ProviderConfig, *, transport=None, sleep=time.sleep):
        self.config, self.transport, self.sleep = config, transport, sleep
        self.usage: list[Usage] = []

    def invoke(self, system: str, context: dict, output: type[BaseModel]):
        settings = get_settings()
        configs = [self.config]
        fallback = settings.llm_fallback_provider
        key = getattr(settings, f"{fallback}_api_key", None)
        if fallback and settings.llm_fallback_model and key:
            configs.append(
                ProviderConfig(provider=fallback, model=settings.llm_fallback_model, api_key=key)
            )
        last_code = "provider_error"
        for config in configs:
            for attempt in range(min(settings.llm_max_retries, 3) + 1):
                start = time.monotonic()
                try:
                    text, inputs, outputs = complete(
                        config,
                        system,
                        context,
                        output.model_json_schema(),
                        settings.llm_timeout_seconds,
                        self.transport,
                    )
                    self.usage.append(
                        Usage(
                            provider=config.provider,
                            model=config.model,
                            input_tokens=inputs,
                            output_tokens=outputs,
                            duration_ms=int((time.monotonic() - start) * 1000),
                        )
                    )
                    return output.model_validate_json(text)
                except httpx.HTTPStatusError as error:
                    code = error.response.status_code
                    last_code = f"provider_http_{code}"
                    if code != 429 and code < 500:
                        break
                except httpx.RequestError:
                    last_code = "provider_connection_error"
                except (ValidationError, ValueError, KeyError, IndexError, TypeError):
                    last_code = "invalid_structured_output"
                if attempt < min(settings.llm_max_retries, 3):
                    self.sleep(min(2**attempt, 8))
        raise GatewayError(last_code)
