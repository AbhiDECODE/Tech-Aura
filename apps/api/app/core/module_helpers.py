from __future__ import annotations

from typing import Protocol, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError


class OrgScopedModel(Protocol):
    id: object
    organization_id: object


TModel = TypeVar("TModel", bound=OrgScopedModel)


async def get_org_record_or_404(
    session: AsyncSession,
    model: type[TModel],
    *,
    organization_id: str,
    record_id: str,
    entity_name: str,
) -> TModel:
    """Fetch a single entity strictly scoped to organization_id or raise 404."""
    row = (
        await session.execute(
            select(model).where(
                model.id == record_id,  # type: ignore[arg-type]
                model.organization_id == organization_id,  # type: ignore[arg-type]
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise NotFoundError(f"{entity_name} not found in active organization.")
    return row
