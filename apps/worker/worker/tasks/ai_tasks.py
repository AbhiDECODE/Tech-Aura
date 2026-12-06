from __future__ import annotations

import logging
from typing import Any

from techaura_ai import AIMessage, AIProviderId, ModelRequest, build_default_registry

from worker.config import get_worker_settings

logger = logging.getLogger("techaura.worker.ai")


async def execute_agent_job(
    _ctx: dict[str, Any],
    organization_id: str,
    prompt: str,
    provider: str | None = None,
) -> dict[str, object]:
    settings = get_worker_settings()
    registry = build_default_registry(
        default_provider=settings.ai_default_provider,
        openai_api_key=settings.openai_api_key,
        anthropic_api_key=settings.anthropic_api_key,
        gemini_api_key=settings.gemini_api_key,
    )
    provider_id = AIProviderId(provider) if provider else None
    response = await registry.complete(
        ModelRequest(
            tenant_id=organization_id,
            provider=provider_id,
            messages=[AIMessage(role="user", content=prompt)],
        )
    )
    logger.info(
        "Completed async agent job for organization_id=%s model=%s",
        organization_id,
        response.model,
    )
    return response.model_dump()
