import pytest
from httpx import AsyncClient

from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_operations_projects_tasks_workload_approvals_and_isolation(
    client: AsyncClient,
) -> None:
    owner_token = make_jwt(sub="ops_owner", email="ops@acme.dev")
    emp_token = make_jwt(sub="ops_emp", email="emp@acme.dev")
    beta_token = make_jwt(sub="ops_beta", email="beta@beta.dev")

    await client.post("/api/v1/users/sync", json={}, headers={"Authorization": f"Bearer {emp_token}"})
    await client.post(
        "/api/v1/organizations",
        json={"name": "Acme Ops", "slug": "acme-ops"},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    await client.post(
        "/api/v1/organizations",
        json={"name": "Beta Ops", "slug": "beta-ops"},
        headers={"Authorization": f"Bearer {beta_token}"},
    )
    roles = (await client.get("/api/v1/roles", headers={"Authorization": f"Bearer {owner_token}"})).json()
    emp_role = next(r for r in roles if r["slug"] == "employee")
    emp_member = (
        await client.post(
            "/api/v1/memberships",
            json={"user_email": "emp@acme.dev", "role_id": emp_role["id"]},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).json()

    # Employee lacks operations:read
    assert (
        await client.get("/api/v1/operations/projects", headers={"Authorization": f"Bearer {emp_token}"})
    ).status_code == 403

    project = (
        await client.post(
            "/api/v1/operations/projects",
            json={"name": "SOC2 Automation", "due_date": "2026-12-31"},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).json()

    # Cross-org task blocked
    assert (
        await client.post(
            "/api/v1/operations/tasks",
            json={"project_id": project["id"], "title": "Cross org"},
            headers={"Authorization": f"Bearer {beta_token}"},
        )
    ).status_code == 404

    ms = (
        await client.post(
            "/api/v1/operations/milestones",
            json={"project_id": project["id"], "title": "Phase 1", "due_date": "2026-12-15"},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).json()

    task1 = (
        await client.post(
            "/api/v1/operations/tasks",
            json={
                "project_id": project["id"],
                "milestone_id": ms["id"],
                "title": "Audit RLS",
                "assignee_user_id": emp_member["user_id"],
                "estimated_hours": 6.0,
            },
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).json()
    await client.post(
        "/api/v1/operations/tasks",
        json={
            "project_id": project["id"],
            "title": "Verify Backups",
            "assignee_user_id": emp_member["user_id"],
            "estimated_hours": 4.0,
        },
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert (
        await client.patch(
            f"/api/v1/operations/tasks/{task1['id']}/status",
            json={"status": "done"},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).status_code == 200

    assert (
        await client.post(
            "/api/v1/operations/assignments",
            json={
                "project_id": project["id"],
                "user_id": emp_member["user_id"],
                "allocation_percent": 75,
            },
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).status_code == 201

    projects = (
        await client.get("/api/v1/operations/projects", headers={"Authorization": f"Bearer {owner_token}"})
    ).json()
    assert projects[0]["progress_percent"] == 50

    workload = (
        await client.get("/api/v1/operations/workload", headers={"Authorization": f"Bearer {owner_token}"})
    ).json()
    assert workload[0]["open_tasks"] == 1
    assert workload[0]["total_estimated_hours"] == 4.0
    assert workload[0]["total_allocation_percent"] == 75

    apr = (
        await client.post(
            "/api/v1/operations/approvals",
            json={"title": "Reserve Prod Cluster", "module": "Operations", "risk_level": "high"},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).json()
    decided = await client.patch(
        f"/api/v1/operations/approvals/{apr['id']}/decision",
        json={"status": "approved", "decision_note": "Approved by owner"},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert decided.status_code == 200
    assert decided.json()["status"] == "approved"
