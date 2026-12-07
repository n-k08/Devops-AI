import json

import httpx

from app.llm.schemas import ProviderConfig


def request_spec(config: ProviderConfig, system: str, user: str, schema: dict):
    if config.provider == "gemini":
        return (
            f"https://generativelanguage.googleapis.com/v1beta/models/{config.model}:generateContent",
            {"x-goog-api-key": config.api_key.get_secret_value()},
            {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "responseJsonSchema": schema,
                },
            },
        )
    endpoint = {
        "groq": "https://api.groq.com/openai/v1/chat/completions",
        "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    }[config.provider]
    return (
        endpoint,
        {"Authorization": f"Bearer {config.api_key.get_secret_value()}"},
        {
            "model": config.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "agent_output", "schema": schema, "strict": True},
            },
        },
    )


def complete(
    config: ProviderConfig, system: str, context: dict, schema: dict, timeout: int, transport=None
):
    endpoint, headers, payload = request_spec(config, system, json.dumps(context), schema)
    # Do not log provider URLs, request bodies or exception strings: they may contain secrets.
    with httpx.Client(
        timeout=timeout, transport=transport, follow_redirects=False, trust_env=False
    ) as client:
        response = client.post(endpoint, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
    if config.provider == "gemini":
        content = "".join(
            part.get("text", "") for part in data["candidates"][0]["content"]["parts"]
        )
        usage = data.get("usageMetadata", {})
        return content, usage.get("promptTokenCount"), usage.get("candidatesTokenCount")
    usage = data.get("usage", {})
    return (
        data["choices"][0]["message"]["content"],
        usage.get("prompt_tokens"),
        usage.get("completion_tokens"),
    )
