import pytest
from httpx import AsyncClient

from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_default_roles_and_least_privilege_enforcement(client: AsyncClient) -> None:
    owner_token = make_jwt(sub="supa_owner", email="owner@acme.dev", full_name="Owner")
    emp_token = make_jwt(sub="supa_emp", email="emp@acme.dev", full_name="Employee")
    admin_token = make_jwt(sub="supa_adm", email="admin@acme.dev", full_name="Admin")

    await client.post("/api/v1/users/sync", json={}, headers={"Authorization": f"Bearer {emp_token}"})
    await client.post("/api/v1/users/sync", json={}, headers={"Authorization": f"Bearer {admin_token}"})

    org_res = await client.post(
        "/api/v1/organizations",
        json={"name": "Acme Corp", "slug": "acme-corp"},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert org_res.status_code == 201

    roles = (
        await client.get("/api/v1/roles", headers={"Authorization": f"Bearer {owner_token}"})
    ).json()
    role_slugs = {r["slug"] for r in roles}
    assert role_slugs == {
        "owner",
        "admin",
        "ceo",
        "department_manager",
        "finance_manager",
        "hr_manager",
        "sales_manager",
        "employee",
    }

    emp_role = next(r for r in roles if r["slug"] == "employee")
    admin_role = next(r for r in roles if r["slug"] == "admin")
    owner_role = next(r for r in roles if r["slug"] == "owner")

    await client.post(
        "/api/v1/memberships",
        json={"user_email": "emp@acme.dev", "role_id": emp_role["id"]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    await client.post(
        "/api/v1/memberships",
        json={"user_email": "admin@acme.dev", "role_id": admin_role["id"]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )

    # Employee can read org & invoke AI, but cannot create departments, invite members, or read audit logs
    assert (
        await client.get("/api/v1/organizations/current", headers={"Authorization": f"Bearer {emp_token}"})
    ).status_code == 200
    assert (
        await client.post(
            "/api/v1/ai/complete",
            json={"prompt": "Hello"},
            headers={"Authorization": f"Bearer {emp_token}"},
        )
    ).status_code == 200

    for method, path, body in (
        ("POST", "/api/v1/departments", {"code": "FIN", "name": "Finance"}),
        ("POST", "/api/v1/memberships", {"user_email": "emp@acme.dev", "role_id": emp_role["id"]}),
        ("GET", "/api/v1/audit-logs", None),
        ("PATCH", "/api/v1/organizations/current", {"name": "Hacked Name"}),
    ):
        res = await client.request(
            method,
            path,
            json=body,
            headers={"Authorization": f"Bearer {emp_token}"},
        )
        assert res.status_code == 403
        assert res.json()["error"]["code"] == "insufficient_permissions"

    # Admin cannot escalate privileges by creating a role with organization:manage (which Admin lacks)
    esc_res = await client.post(
        "/api/v1/roles",
        json={
            "slug": "shadow_owner",
            "name": "Shadow Owner",
            "permission_codes": ["organization:manage"],
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert esc_res.status_code == 403
    assert esc_res.json()["error"]["code"] == "privilege_escalation_denied"

    # Owner role cannot have permissions overwritten
    owner_mod = await client.put(
        f"/api/v1/roles/{owner_role['id']}/permissions",
        json={"permission_codes": ["organization:read"]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert owner_mod.status_code == 403
    assert owner_mod.json()["error"]["code"] == "protected_system_role"


@pytest.mark.asyncio
async def test_cannot_remove_last_owner(client: AsyncClient) -> None:
    owner_token = make_jwt(sub="supa_sole", email="sole@acme.dev")
    await client.post(
        "/api/v1/organizations",
        json={"name": "Sole Owner Org", "slug": "sole-owner-org"},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    members = (
        await client.get("/api/v1/memberships", headers={"Authorization": f"Bearer {owner_token}"})
    ).json()
    owner_membership_id = members[0]["id"]

    del_res = await client.delete(
        f"/api/v1/memberships/{owner_membership_id}",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert del_res.status_code == 422
    assert del_res.json()["error"]["code"] == "validation_error"
