from __future__ import annotations

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.database import check_database_health
from app.core.redis import check_redis_health

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
async def liveness() -> dict[str, str]:
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
    }


@router.get("/ready")
async def readiness() -> JSONResponse:
    db_ok = await check_database_health()
    redis_ok = await check_redis_health()
    all_ok = db_ok and redis_ok
    payload = {
        "status": "ok" if all_ok else "degraded",
        "checks": {
            "postgres": "up" if db_ok else "down",
            "redis": "up" if redis_ok else "down",
        },
    }
    return JSONResponse(
        content=payload,
        status_code=status.HTTP_200_OK if all_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
    )


@router.get("/metrics")
async def service_metrics() -> dict[str, object]:
    settings = get_settings()
    db_ok = await check_database_health()
    redis_ok = await check_redis_health()
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "sentry_enabled": bool(settings.sentry_dsn),
        "postgres_up": 1 if db_ok else 0,
        "redis_up": 1 if redis_ok else 0,
    }
