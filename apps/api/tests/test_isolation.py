import pytest
from httpx import AsyncClient

from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_cross_organization_header_spoofing_rejected(client: AsyncClient) -> None:
    token_a = make_jwt(sub="supa_a", email="alice@org-a.dev", full_name="Alice")
    token_b = make_jwt(sub="supa_b", email="bob@org-b.dev", full_name="Bob")

    org_a = (
        await client.post(
            "/api/v1/organizations",
            json={"name": "Org Alpha", "slug": "org-alpha"},
            headers={"Authorization": f"Bearer {token_a}"},
        )
    ).json()
    org_b = (
        await client.post(
            "/api/v1/organizations",
            json={"name": "Org Beta", "slug": "org-beta"},
            headers={"Authorization": f"Bearer {token_b}"},
        )
    ).json()

    # Alice cannot spoof X-Organization-Id for Org Beta
    spoof_res = await client.get(
        "/api/v1/organizations/current",
        headers={
            "Authorization": f"Bearer {token_a}",
            "X-Organization-Id": org_b["id"],
        },
    )
    assert spoof_res.status_code == 403
    assert spoof_res.json()["error"]["code"] == "organization_access_denied"

    # Alice creates department in Org Alpha; Bob cannot see or mutate it
    dept_a = (
        await client.post(
            "/api/v1/departments",
            json={"code": "ENG", "name": "Engineering"},
            headers={"Authorization": f"Bearer {token_a}"},
        )
    ).json()
    assert dept_a["organization_id"] == org_a["id"]

    bob_depts = (
        await client.get(
            "/api/v1/departments",
            headers={"Authorization": f"Bearer {token_b}"},
        )
    ).json()
    assert bob_depts == []

    bob_delete = await client.delete(
        f"/api/v1/departments/{dept_a['id']}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert bob_delete.status_code == 404


@pytest.mark.asyncio
async def test_cannot_link_roles_or_departments_across_organizations(client: AsyncClient) -> None:
    token_a = make_jwt(sub="supa_a2", email="alice2@org-a.dev")
    token_b = make_jwt(sub="supa_b2", email="bob2@org-b.dev")
    token_c = make_jwt(sub="supa_c2", email="carol@org-c.dev")

    await client.post(
        "/api/v1/users/sync",
        json={},
        headers={"Authorization": f"Bearer {token_c}"},
    )
    await client.post(
        "/api/v1/organizations",
        json={"name": "Alpha Two", "slug": "alpha-two"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    await client.post(
        "/api/v1/organizations",
        json={"name": "Beta Two", "slug": "beta-two"},
        headers={"Authorization": f"Bearer {token_b}"},
    )

    roles_b = (
        await client.get("/api/v1/roles", headers={"Authorization": f"Bearer {token_b}"})
    ).json()
    roles_a = (
        await client.get("/api/v1/roles", headers={"Authorization": f"Bearer {token_a}"})
    ).json()
    dept_b = (
        await client.post(
            "/api/v1/departments",
            json={"code": "OPS", "name": "Ops Beta"},
            headers={"Authorization": f"Bearer {token_b}"},
        )
    ).json()

    emp_role_a = next(r for r in roles_a if r["slug"] == "employee")
    emp_role_b = next(r for r in roles_b if r["slug"] == "employee")

    # Alice cannot assign Beta's role_id in Alpha
    cross_role_res = await client.post(
        "/api/v1/memberships",
        json={"user_email": "carol@org-c.dev", "role_id": emp_role_b["id"]},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert cross_role_res.status_code == 404

    # Alice cannot assign Beta's department_id in Alpha
    cross_dept_res = await client.post(
        "/api/v1/memberships",
        json={
            "user_email": "carol@org-c.dev",
            "role_id": emp_role_a["id"],
            "department_id": dept_b["id"],
        },
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert cross_dept_res.status_code == 404

    # Alice cannot link Beta's department_id to an Alpha document
    cross_doc_res = await client.post(
        "/api/v1/documents",
        json={
            "file_name": "budget.pdf",
            "object_path": "finance/budget.pdf",
            "department_id": dept_b["id"],
        },
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert cross_doc_res.status_code == 404
