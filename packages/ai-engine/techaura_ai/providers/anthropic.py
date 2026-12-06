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


class AnthropicModelProvider(ModelProvider):
    """Adapter for Anthropic Messages API."""

    provider_id = AIProviderId.ANTHROPIC

    def __init__(
        self,
        api_key: str | None,
        base_url: str = "https://api.anthropic.com",
        default_model: str = "claude-3-5-sonnet-latest",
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
            raise ProviderConfigurationError("ANTHROPIC_API_KEY is not configured.")

        model = request.model or self.default_model
        system_parts = [m.content for m in request.messages if m.role == "system"]
        chat_messages = [
            {"role": "assistant" if m.role == "assistant" else "user", "content": m.content}
            for m in request.messages
            if m.role != "system"
        ]
        payload: dict[str, Any] = {
            "model": model,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "messages": chat_messages,
        }
        if system_parts:
            payload["system"] = "\n\n".join(system_parts)

        headers = {
            "x-api-key": self._api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        started = time.perf_counter()
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(
                f"{self._base_url}/v1/messages",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            data: dict[str, Any] = response.json()

        blocks = data.get("content", [])
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        usage_raw = data.get("usage", {})
        prompt_tokens = int(usage_raw.get("input_tokens", 0))
        completion_tokens = int(usage_raw.get("output_tokens", 0))
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return ModelResponse(
            provider=self.provider_id,
            model=model,
            content=text,
            usage=AIUsageMetrics(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
            ),
            latency_ms=elapsed_ms,
        )
