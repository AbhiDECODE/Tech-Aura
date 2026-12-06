import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_liveness_returns_ok_and_version_headers(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health/live")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "techaura-api"
    assert response.headers.get("X-API-Version") == "1"
    assert response.headers.get("X-Request-Id")
