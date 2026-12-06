from __future__ import annotations

from techaura_ai.base import (
    AIProviderId,
    AIUsageMetrics,
    ModelProvider,
    ModelRequest,
    ModelResponse,
)


class MockModelProvider(ModelProvider):
    """Deterministic local/CI provider with zero external network calls."""

    provider_id = AIProviderId.MOCK
    default_model = "techaura-mock-v1"

    async def complete(self, request: ModelRequest) -> ModelResponse:
        last_user = next(
            (msg.content for msg in reversed(request.messages) if msg.role == "user"),
            request.messages[-1].content,
        )
        preview = last_user[:120]
        return ModelResponse(
            provider=self.provider_id,
            model=request.model or self.default_model,
            content=f"[mock-ai:{request.tenant_id}] Processed: {preview}",
            usage=AIUsageMetrics(prompt_tokens=16, completion_tokens=12, total_tokens=28),
            latency_ms=1,
        )

    async def healthcheck(self) -> bool:
        return True
