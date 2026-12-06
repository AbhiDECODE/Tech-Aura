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


class GeminiModelProvider(ModelProvider):
    """Adapter for Google Gemini generateContent REST API."""

    provider_id = AIProviderId.GEMINI

    def __init__(
        self,
        api_key: str | None,
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        default_model: str = "gemini-2.5-flash",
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
            raise ProviderConfigurationError("GEMINI_API_KEY is not configured.")

        model = request.model or self.default_model
        contents = [
            {
                "role": "model" if msg.role == "assistant" else "user",
                "parts": [{"text": msg.content}],
            }
            for msg in request.messages
            if msg.role != "system"
        ]
        system_parts = [m.content for m in request.messages if m.role == "system"]
        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": request.temperature,
                "maxOutputTokens": request.max_tokens,
            },
        }
        if system_parts:
            payload["systemInstruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}

        started = time.perf_counter()
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(
                f"{self._base_url}/models/{model}:generateContent",
                params={"key": self._api_key},
                json=payload,
            )
            response.raise_for_status()
            data: dict[str, Any] = response.json()

        candidates = data.get("candidates", [])
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        text = "".join(str(p.get("text", "")) for p in parts)
        meta = data.get("usageMetadata", {})
        prompt_tokens = int(meta.get("promptTokenCount", 0))
        completion_tokens = int(meta.get("candidatesTokenCount", 0))
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return ModelResponse(
            provider=self.provider_id,
            model=model,
            content=text,
            usage=AIUsageMetrics(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=int(meta.get("totalTokenCount", prompt_tokens + completion_tokens)),
            ),
            latency_ms=elapsed_ms,
        )
