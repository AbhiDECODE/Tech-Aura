from __future__ import annotations

import time
from typing import Any

import httpx

from techaura_ai.base import (
    AIProviderId,
    AIUsageMetrics,
    ModelProvider,
    ModelRequest,
    ModelResponse,
    ProviderConfigurationError,
)


class OpenAICompatibleProvider(ModelProvider):
    """Adapter for OpenAI and OpenAI-compatible chat completion endpoints."""

    provider_id = AIProviderId.OPENAI

    def __init__(
        self,
        api_key: str | None,
        base_url: str = "https://api.openai.com/v1",
        default_model: str = "gpt-4o-mini",
        timeout_seconds: float = 30.0,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self.default_model = default_model
        self._timeout = timeout_seconds

    async def healthcheck(self) -> bool:
        return bool(self._api_key)

    async def complete(self, request: ModelRequest) -> ModelResponse:
        if not self._api_key:
            raise ProviderConfigurationError("OPENAI_API_KEY is not configured.")

        model = request.model or self.default_model
        started = time.perf_counter()
        payload: dict[str, Any] = {
            "model": model,
            "messages": [msg.model_dump(exclude_none=True) for msg in request.messages],
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(
                f"{self._base_url}/chat/completions",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            data: dict[str, Any] = response.json()

        choices = data.get("choices", [])
        content = choices[0]["message"]["content"] if choices else ""
        usage_raw = data.get("usage", {})
        usage = AIUsageMetrics(
            prompt_tokens=int(usage_raw.get("prompt_tokens", 0)),
            completion_tokens=int(usage_raw.get("completion_tokens", 0)),
            total_tokens=int(usage_raw.get("total_tokens", 0)),
        )
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return ModelResponse(
            provider=self.provider_id,
            model=model,
            content=str(content),
            usage=usage,
            latency_ms=elapsed_ms,
        )
