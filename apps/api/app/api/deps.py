from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db_session
from app.core.rate_limit import RateLimiter
from app.core.redis import get_redis_client


def get_rate_limiter() -> RateLimiter:
    settings = get_settings()
    return RateLimiter(
        redis_client=get_redis_client(),
        limit=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )


async def enforce_rate_limit(
    request: Request,
    limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> None:
    client_ip = request.client.host if request.client else "unknown"
    result = await limiter.check(f"ip:{client_ip}")
    request.state.rate_limit = result


DbSession = Annotated[AsyncSession, Depends(get_db_session)]
