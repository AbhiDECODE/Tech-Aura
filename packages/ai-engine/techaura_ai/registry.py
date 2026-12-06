from __future__ import annotations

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


class ProviderRegistry:
    """Thread-safe registry routing normalized AI requests to configured model providers."""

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
        return await provider.complete(request)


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
