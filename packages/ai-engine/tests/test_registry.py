import pytest

from techaura_ai import (
    AIMessage,
    AIProviderId,
    ModelRequest,
    ProviderConfigurationError,
    build_default_registry,
)


@pytest.mark.asyncio
async def test_mock_provider_completes_deterministically() -> None:
    registry = build_default_registry(default_provider=AIProviderId.MOCK)
    response = await registry.complete(
        ModelRequest(
            tenant_id="tenant_123",
            messages=[AIMessage(role="user", content="Summarize Q1 cashflow")],
        )
    )
    assert response.provider == AIProviderId.MOCK
    assert "tenant_123" in response.content
    assert response.usage.total_tokens == 28


@pytest.mark.asyncio
async def test_unconfigured_external_provider_raises_configuration_error() -> None:
    registry = build_default_registry(default_provider=AIProviderId.MOCK)
    with pytest.raises(ProviderConfigurationError):
        await registry.complete(
            ModelRequest(
                tenant_id="tenant_123",
                provider=AIProviderId.OPENAI,
                messages=[AIMessage(role="user", content="Hello")],
            )
        )
