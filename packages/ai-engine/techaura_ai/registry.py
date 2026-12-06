from __future__ import annotations

import time

from techaura_ai.base import (
    AIProviderId,
    ModelProvider,
    ModelRequest,
    ModelResponse,
    ProviderConfigurationError,
)
from techaura_ai.providers.anthropic import AnthropicModelProvider
from techaura_ai.providers.gemini import GeminiModelProvider
from techaura_ai.providers.mock import MockModelProvider
from techaura_ai.providers.openai_compat import OpenAICompatibleProvider
from techaura_ai.safety import compute_token_cost_usd, execute_with_retry


class ProviderRegistry:
    """Registry routing normalized AI requests with timeout, retry, and cost tracking."""

    def __init__(self, default_provider: AIProviderId = AIProviderId.MOCK) -> None:
        self._providers: dict[AIProviderId, ModelProvider] = {}
        self._default_provider = default_provider

    def register(self, provider: ModelProvider) -> None:
        self._providers[provider.provider_id] = provider

    def get(self, provider_id: AIProviderId | None = None) -> ModelProvider:
        target = provider_id or self._default_provider
        provider = self._providers.get(target)
        if provider is None:
            raise ProviderConfigurationError(f"AI provider '{target}' is not registered.")
        return provider

    def list_ids(self) -> list[AIProviderId]:
        return list(self._providers.keys())

    async def complete(self, request: ModelRequest) -> ModelResponse:
        provider = self.get(request.provider)
        started = time.perf_counter()
        response, attempts = await execute_with_retry(
            lambda: provider.complete(request),
            timeout_seconds=request.timeout_seconds,
            max_retries=request.max_retries,
        )
        response.attempts = attempts
        response.latency_ms = max(response.latency_ms, int((time.perf_counter() - started) * 1000))
        response.usage.estimated_cost_usd = compute_token_cost_usd(
            response.provider,
            response.model,
            response.usage,
        )
        return response


def build_default_registry(
    default_provider: AIProviderId = AIProviderId.MOCK,
    openai_api_key: str | None = None,
    anthropic_api_key: str | None = None,
    gemini_api_key: str | None = None,
) -> ProviderRegistry:
    registry = ProviderRegistry(default_provider=default_provider)
    registry.register(MockModelProvider())
    registry.register(OpenAICompatibleProvider(api_key=openai_api_key))
    registry.register(AnthropicModelProvider(api_key=anthropic_api_key))
    registry.register(GeminiModelProvider(api_key=gemini_api_key))
    return registry
