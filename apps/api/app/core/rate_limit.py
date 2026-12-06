from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.core.exceptions import RateLimitExceededError, ServiceUnavailableError


class AsyncRedisCounter(Protocol):
    async def incr(self, key: str) -> int: ...
    async def expire(self, key: str, seconds: int) -> bool: ...
    async def ttl(self, key: str) -> int: ...


@dataclass(frozen=True, slots=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    reset_seconds: int


class RateLimiter:
    """Fixed-window Redis-backed rate limiter with fail-closed behavior in production."""

    def __init__(
        self,
        redis_client: AsyncRedisCounter,
        limit: int = 120,
        window_seconds: int = 60,
    ) -> None:
        self._redis = redis_client
        self._limit = limit
        self._window = window_seconds

    async def check(self, scope_key: str) -> RateLimitResult:
        redis_key = f"techaura:rl:{scope_key}"
        try:
            current = int(await self._redis.incr(redis_key))
            if current == 1:
                await self._redis.expire(redis_key, self._window)
                ttl = self._window
            else:
                ttl_val = int(await self._redis.ttl(redis_key))
                ttl = ttl_val if ttl_val > 0 else self._window
        except Exception as exc:
            raise ServiceUnavailableError(
                "Rate limiting store unavailable.",
                code="rate_limit_backend_unavailable",
            ) from exc

        remaining = max(0, self._limit - current)
        if current > self._limit:
            raise RateLimitExceededError(
                "Rate limit exceeded. Retry after window reset.",
                headers={
                    "Retry-After": str(ttl),
                    "X-RateLimit-Limit": str(self._limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(ttl),
                },
            )

        return RateLimitResult(
            allowed=True,
            limit=self._limit,
            remaining=remaining,
            reset_seconds=ttl,
        )
