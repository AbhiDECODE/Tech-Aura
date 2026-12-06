import pytest
from httpx import AsyncClient

from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_hr_full_workflow_rbac_validation_and_isolation(client: AsyncClient) -> None:
    owner_token = make_jwt(sub="hr_owner", email="hrowner@acme.dev")
    hr_mgr_token = make_jwt(sub="hr_mgr", email="hrmgr@acme.dev")
    emp_token = make_jwt(sub="hr_emp", email="hremp@acme.dev")
    other_org_token = make_jwt(sub="hr_other", email="other@beta.dev")

    await client.post("/api/v1/users/sync", json={}, headers={"Authorization": f"Bearer {hr_mgr_token}"})
    await client.post("/api/v1/users/sync", json={}, headers={"Authorization": f"Bearer {emp_token}"})

    await client.post(
        "/api/v1/organizations",
        json={"name": "Acme HR", "slug": "acme-hr"},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    await client.post(
        "/api/v1/organizations",
        json={"name": "Beta HR", "slug": "beta-hr"},
        headers={"Authorization": f"Bearer {other_org_token}"},
    )

    roles = (
        await client.get("/api/v1/roles", headers={"Authorization": f"Bearer {owner_token}"})
    ).json()
    hr_role = next(r for r in roles if r["slug"] == "hr_manager")
    emp_role = next(r for r in roles if r["slug"] == "employee")

    await client.post(
        "/api/v1/memberships",
        json={"user_email": "hrmgr@acme.dev", "role_id": hr_role["id"]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    await client.post(
        "/api/v1/memberships",
        json={"user_email": "hremp@acme.dev", "role_id": emp_role["id"]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )

    # Employee lacks hr:read / hr:write
    assert (
        await client.get("/api/v1/hr/employees", headers={"Authorization": f"Bearer {emp_token}"})
    ).status_code == 403

    dept = (
        await client.post(
            "/api/v1/departments",
            json={"code": "ENG", "name": "Engineering"},
            headers={"Authorization": f"Bearer {hr_mgr_token}"},
        )
    ).json()

    emp_res = await client.post(
        "/api/v1/hr/employees",
        json={
            "employee_code": "EMP-001",
            "full_name": "Priya Nair",
            "email": "priya@acme.dev",
            "job_title": "Staff Engineer",
            "department_id": dept["id"],
            "location": "Bengaluru",
        },
        headers={"Authorization": f"Bearer {hr_mgr_token}"},
    )
    assert emp_res.status_code == 201
    emp = emp_res.json()

    # Cross-org isolation: Beta cannot log attendance for Acme employee
    cross_att = await client.post(
        "/api/v1/hr/attendance",
        json={"employee_id": emp["id"], "work_date": "2026-12-06", "status": "present"},
        headers={"Authorization": f"Bearer {other_org_token}"},
    )
    assert cross_att.status_code == 404

    opening = (
        await client.post(
            "/api/v1/hr/openings",
            json={"title": "Senior Backend Engineer", "department_id": dept["id"]},
            headers={"Authorization": f"Bearer {hr_mgr_token}"},
        )
    ).json()
    cand = await client.post(
        "/api/v1/hr/candidates",
        json={"opening_id": opening["id"], "full_name": "Samir Rao", "email": "samir@cand.dev"},
        headers={"Authorization": f"Bearer {hr_mgr_token}"},
    )
    assert cand.status_code == 201

    assert (
        await client.post(
            "/api/v1/hr/attendance",
            json={"employee_id": emp["id"], "work_date": "2026-12-06", "hours_worked": 8.0},
            headers={"Authorization": f"Bearer {hr_mgr_token}"},
        )
    ).status_code == 201

    # Invalid leave dates rejected
    bad_leave = await client.post(
        "/api/v1/hr/leave-requests",
        json={
            "employee_id": emp["id"],
            "leave_type": "annual",
            "start_date": "2026-12-20",
            "end_date": "2026-12-10",
        },
        headers={"Authorization": f"Bearer {hr_mgr_token}"},
    )
    assert bad_leave.status_code == 422

    leave = (
        await client.post(
            "/api/v1/hr/leave-requests",
            json={
                "employee_id": emp["id"],
                "leave_type": "annual",
                "start_date": "2026-12-20",
                "end_date": "2026-12-24",
            },
            headers={"Authorization": f"Bearer {hr_mgr_token}"},
        )
    ).json()
    decided = await client.patch(
        f"/api/v1/hr/leave-requests/{leave['id']}/decision",
        json={"status": "approved"},
        headers={"Authorization": f"Bearer {hr_mgr_token}"},
    )
    assert decided.status_code == 200
    assert decided.json()["status"] == "approved"

    payroll = await client.post(
        "/api/v1/hr/payroll",
        json={"employee_id": emp["id"], "pay_period": "2026-12", "gross_amount": 12000, "deductions": 2500},
        headers={"Authorization": f"Bearer {hr_mgr_token}"},
    )
    assert payroll.status_code == 201
    assert payroll.json()["net_amount"] == 9500.0

    doc = await client.post(
        "/api/v1/hr/documents",
        json={
            "employee_id": emp["id"],
            "doc_type": "contract",
            "file_name": "offer.pdf",
            "object_path": "offer.pdf",
        },
        headers={"Authorization": f"Bearer {hr_mgr_token}"},
    )
    assert doc.status_code == 201
    assert emp["id"] in doc.json()["storage_key"]

    perf = await client.post(
        "/api/v1/hr/performance",
        json={"employee_id": emp["id"], "review_cycle": "2026-Q4", "rating": 5, "summary": "Exceeds"},
        headers={"Authorization": f"Bearer {hr_mgr_token}"},
    )
    assert perf.status_code == 201
