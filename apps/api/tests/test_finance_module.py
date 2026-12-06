import pytest
from httpx import AsyncClient

from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_finance_ar_ap_cashflow_budgets_and_rbac(client: AsyncClient) -> None:
    owner_token = make_jwt(sub="fin_owner", email="finowner@acme.dev")
    fin_mgr_token = make_jwt(sub="fin_mgr", email="finmgr@acme.dev")
    emp_token = make_jwt(sub="fin_emp", email="finemp@acme.dev")
    other_token = make_jwt(sub="fin_other", email="other@beta.dev")

    await client.post("/api/v1/users/sync", json={}, headers={"Authorization": f"Bearer {fin_mgr_token}"})
    await client.post("/api/v1/users/sync", json={}, headers={"Authorization": f"Bearer {emp_token}"})

    await client.post(
        "/api/v1/organizations",
        json={"name": "Acme Fin", "slug": "acme-fin"},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    await client.post(
        "/api/v1/organizations",
        json={"name": "Beta Fin", "slug": "beta-fin"},
        headers={"Authorization": f"Bearer {other_token}"},
    )

    roles = (await client.get("/api/v1/roles", headers={"Authorization": f"Bearer {owner_token}"})).json()
    fin_role = next(r for r in roles if r["slug"] == "finance_manager")
    emp_role = next(r for r in roles if r["slug"] == "employee")

    await client.post(
        "/api/v1/memberships",
        json={"user_email": "finmgr@acme.dev", "role_id": fin_role["id"]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    await client.post(
        "/api/v1/memberships",
        json={"user_email": "finemp@acme.dev", "role_id": emp_role["id"]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )

    # Employee cannot read or write finance
    assert (
        await client.get("/api/v1/finance/summary", headers={"Authorization": f"Bearer {emp_token}"})
    ).status_code == 403

    dept = (
        await client.post(
            "/api/v1/departments",
            json={"code": "FIN", "name": "Finance"},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).json()

    vendor = (
        await client.post(
            "/api/v1/finance/vendors",
            json={"code": "AWS", "name": "Amazon Web Services"},
            headers={"Authorization": f"Bearer {fin_mgr_token}"},
        )
    ).json()
    customer = (
        await client.post(
            "/api/v1/finance/customers",
            json={"code": "CUST-1", "name": "Northstar", "billing_email": "ap@northstar.dev"},
            headers={"Authorization": f"Bearer {fin_mgr_token}"},
        )
    ).json()

    # Cross-org invoice creation blocked
    assert (
        await client.post(
            "/api/v1/finance/invoices",
            json={
                "customer_id": customer["id"],
                "invoice_number": "INV-X",
                "amount": 1000,
                "due_date": "2026-12-30",
            },
            headers={"Authorization": f"Bearer {other_token}"},
        )
    ).status_code == 404

    invoice = (
        await client.post(
            "/api/v1/finance/invoices",
            json={
                "customer_id": customer["id"],
                "invoice_number": "INV-1001",
                "amount": 50000,
                "due_date": "2026-12-30",
            },
            headers={"Authorization": f"Bearer {fin_mgr_token}"},
        )
    ).json()

    expense = (
        await client.post(
            "/api/v1/finance/expenses",
            json={
                "vendor_id": vendor["id"],
                "department_id": dept["id"],
                "category": "Cloud",
                "amount": 12000,
                "due_date": "2026-12-20",
            },
            headers={"Authorization": f"Bearer {fin_mgr_token}"},
        )
    ).json()

    approved = await client.patch(
        f"/api/v1/finance/expenses/{expense['id']}/approve",
        headers={"Authorization": f"Bearer {fin_mgr_token}"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    # Overpayment rejected
    overpay = await client.post(
        "/api/v1/finance/payments",
        json={"direction": "inflow", "invoice_id": invoice["id"], "amount": 60000},
        headers={"Authorization": f"Bearer {fin_mgr_token}"},
    )
    assert overpay.status_code == 422

    assert (
        await client.post(
            "/api/v1/finance/payments",
            json={"direction": "inflow", "invoice_id": invoice["id"], "amount": 30000},
            headers={"Authorization": f"Bearer {fin_mgr_token}"},
        )
    ).status_code == 201

    assert (
        await client.post(
            "/api/v1/finance/payments",
            json={"direction": "outflow", "expense_id": expense["id"], "amount": 12000},
            headers={"Authorization": f"Bearer {fin_mgr_token}"},
        )
    ).status_code == 201

    assert (
        await client.post(
            "/api/v1/finance/budgets",
            json={"department_id": dept["id"], "fiscal_period": "2026-Q4", "allocated_amount": 80000},
            headers={"Authorization": f"Bearer {fin_mgr_token}"},
        )
    ).status_code == 201

    summary = (
        await client.get("/api/v1/finance/summary", headers={"Authorization": f"Bearer {fin_mgr_token}"})
    ).json()
    assert summary["accounts_receivable_total"] == 20000.0
    assert summary["accounts_payable_total"] == 0.0
    assert summary["net_cash_flow"] == 18000.0
    assert summary["total_budget_allocated"] == 80000.0
