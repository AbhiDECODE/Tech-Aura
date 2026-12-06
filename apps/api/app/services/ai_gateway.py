from __future__ import annotations

from functools import lru_cache

from techaura_ai import (
    AIMessage,
    AIProviderId,
    ModelRequest,
    ModelResponse,
    ProviderRegistry,
    build_default_registry,
)

from app.core.config import get_settings


@lru_cache
def get_ai_registry() -> ProviderRegistry:
    settings = get_settings()
    return build_default_registry(
        default_provider=settings.ai_default_provider,
        openai_api_key=settings.openai_api_key,
        anthropic_api_key=settings.anthropic_api_key,
        gemini_api_key=settings.gemini_api_key,
    )


async def run_tenant_completion(
    tenant_id: str,
    prompt: str,
    provider: AIProviderId | None = None,
    model: str | None = None,
) -> ModelResponse:
    registry = get_ai_registry()
    request = ModelRequest(
        tenant_id=tenant_id,
        provider=provider,
        model=model,
        messages=[AIMessage(role="user", content=prompt)],
    )
    return await registry.complete(request)
