from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from techaura_ai import AIProviderId, ModelResponse, ProviderConfigurationError

from app.core.exceptions import ServiceUnavailableError
from app.core.security import OrganizationContext, require_permission
from app.services.ai_gateway import get_ai_registry, run_tenant_completion

router = APIRouter(prefix="/ai", tags=["ai"])


class AICompletionInput(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)
    provider: AIProviderId | None = None
    model: str | None = None


@router.get("/providers")
async def list_providers(
    _context: Annotated[OrganizationContext, Depends(require_permission("ai:invoke"))],
) -> dict[str, list[str]]:
    registry = get_ai_registry()
    return {"providers": [p.value for p in registry.list_ids()]}


@router.post("/complete", response_model=ModelResponse)
async def complete_prompt(
    payload: AICompletionInput,
    context: Annotated[OrganizationContext, Depends(require_permission("ai:invoke"))],
) -> ModelResponse:
    try:
        return await run_tenant_completion(
            tenant_id=context.organization_id,
            prompt=payload.prompt,
            provider=payload.provider,
            model=payload.model,
        )
    except ProviderConfigurationError as exc:
        raise ServiceUnavailableError(str(exc), code="ai_provider_unconfigured") from exc
