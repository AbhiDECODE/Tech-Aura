import pytest
from httpx import AsyncClient

from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_invalid_payloads_return_structured_422_envelope(client: AsyncClient) -> None:
    token = make_jwt(sub="supa_val", email="val@acme.dev")

    bad_org = await client.post(
        "/api/v1/organizations",
        json={"name": "A", "slug": "Invalid Slug!"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert bad_org.status_code == 422
    payload = bad_org.json()
    assert payload["error"]["code"] == "request_validation_error"
    assert payload["error"]["request_id"]
    assert isinstance(payload["error"]["details"], list)


@pytest.mark.asyncio
async def test_duplicate_slug_and_department_code_return_409_conflict(
    client: AsyncClient,
) -> None:
    token = make_jwt(sub="supa_dup", email="dup@acme.dev")
    first = await client.post(
        "/api/v1/organizations",
        json={"name": "Dup Org", "slug": "dup-org"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert first.status_code == 201

    second = await client.post(
        "/api/v1/organizations",
        json={"name": "Dup Org 2", "slug": "dup-org"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "conflict"

    dept1 = await client.post(
        "/api/v1/departments",
        json={"code": "FIN", "name": "Finance"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert dept1.status_code == 201

    dept2 = await client.post(
        "/api/v1/departments",
        json={"code": "fin", "name": "Finance Duplicate"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert dept2.status_code == 409
    assert dept2.json()["error"]["code"] == "conflict"
