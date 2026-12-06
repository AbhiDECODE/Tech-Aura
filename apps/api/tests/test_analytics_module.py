import pytest
from httpx import AsyncClient

from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_analytics_kpis_department_filters_reports_and_csv_export(
    client: AsyncClient,
) -> None:
    owner_token = make_jwt(sub="ana_owner", email="ana@acme.dev")
    emp_token = make_jwt(sub="ana_emp", email="emp@acme.dev")
    beta_token = make_jwt(sub="ana_beta", email="beta@beta.dev")

    await client.post("/api/v1/users/sync", json={}, headers={"Authorization": f"Bearer {emp_token}"})
    await client.post(
        "/api/v1/organizations",
        json={"name": "Acme Analytics", "slug": "acme-ana"},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    await client.post(
        "/api/v1/organizations",
        json={"name": "Beta Analytics", "slug": "beta-ana"},
        headers={"Authorization": f"Bearer {beta_token}"},
    )
    roles = (await client.get("/api/v1/roles", headers={"Authorization": f"Bearer {owner_token}"})).json()
    emp_role = next(r for r in roles if r["slug"] == "employee")
    await client.post(
        "/api/v1/memberships",
        json={"user_email": "emp@acme.dev", "role_id": emp_role["id"]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )

    assert (
        await client.get("/api/v1/analytics/kpis", headers={"Authorization": f"Bearer {emp_token}"})
    ).status_code == 403

    dept = (
        await client.post(
            "/api/v1/departments",
            json={"code": "ENG", "name": "Engineering"},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).json()

    await client.post(
        "/api/v1/hr/employees",
        json={
            "employee_code": "E-1",
            "full_name": "Dev One",
            "email": "d1@acme.dev",
            "job_title": "Engineer",
            "department_id": dept["id"],
        },
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    await client.post(
        "/api/v1/finance/budgets",
        json={"department_id": dept["id"], "fiscal_period": "2026-Q4", "allocated_amount": 50000},
        headers={"Authorization": f"Bearer {owner_token}"},
    )

    kpis = (
        await client.get(
            f"/api/v1/analytics/kpis?department_id={dept['id']}",
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).json()
    assert kpis["employees_count"] == 1
    assert kpis["departments_count"] == 1

    # Cross-org department filter rejected
    assert (
        await client.get(
            f"/api/v1/analytics/kpis?department_id={dept['id']}",
            headers={"Authorization": f"Bearer {beta_token}"},
        )
    ).status_code == 404

    dept_metrics = (
        await client.get("/api/v1/analytics/departments", headers={"Authorization": f"Bearer {owner_token}"})
    ).json()
    assert dept_metrics[0]["budget_allocated"] == 50000.0

    rep = await client.post(
        "/api/v1/analytics/reports",
        json={
            "name": "Q4 Eng Summary",
            "report_type": "department_breakdown",
            "filters": {"department_id": dept["id"]},
        },
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert rep.status_code == 201

    export_res = await client.get(
        "/api/v1/analytics/export",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert export_res.status_code == 200
    assert "text/csv" in export_res.headers["content-type"]
    assert "ENG,Engineering,1,0,50000.0,0.0" in export_res.text
