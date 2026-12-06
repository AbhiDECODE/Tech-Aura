import pytest
from httpx import AsyncClient

from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_crm_pipeline_deals_quotes_followups_and_isolation(client: AsyncClient) -> None:
    owner_token = make_jwt(sub="crm_owner", email="crm@acme.dev")
    sales_token = make_jwt(sub="crm_sales", email="sales@acme.dev")
    emp_token = make_jwt(sub="crm_emp", email="emp@acme.dev")
    beta_token = make_jwt(sub="crm_beta", email="beta@beta.dev")

    await client.post("/api/v1/users/sync", json={}, headers={"Authorization": f"Bearer {sales_token}"})
    await client.post("/api/v1/users/sync", json={}, headers={"Authorization": f"Bearer {emp_token}"})

    await client.post(
        "/api/v1/organizations",
        json={"name": "Acme CRM", "slug": "acme-crm"},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    await client.post(
        "/api/v1/organizations",
        json={"name": "Beta CRM", "slug": "beta-crm"},
        headers={"Authorization": f"Bearer {beta_token}"},
    )
    roles = (await client.get("/api/v1/roles", headers={"Authorization": f"Bearer {owner_token}"})).json()
    sales_role = next(r for r in roles if r["slug"] == "sales_manager")
    emp_role = next(r for r in roles if r["slug"] == "employee")

    await client.post(
        "/api/v1/memberships",
        json={"user_email": "sales@acme.dev", "role_id": sales_role["id"]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    await client.post(
        "/api/v1/memberships",
        json={"user_email": "emp@acme.dev", "role_id": emp_role["id"]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )

    assert (
        await client.get("/api/v1/crm/deals", headers={"Authorization": f"Bearer {emp_token}"})
    ).status_code == 403

    pipeline = (
        await client.post(
            "/api/v1/crm/pipelines",
            json={"name": "Enterprise Pipeline"},
            headers={"Authorization": f"Bearer {sales_token}"},
        )
    ).json()
    contact = (
        await client.post(
            "/api/v1/crm/contacts",
            json={
                "full_name": "Elena North",
                "email": "elena@northstar.dev",
                "account_name": "Northstar",
            },
            headers={"Authorization": f"Bearer {sales_token}"},
        )
    ).json()

    # Invalid stage rejected
    bad_deal = await client.post(
        "/api/v1/crm/deals",
        json={
            "pipeline_id": pipeline["id"],
            "account_name": "Northstar",
            "title": "Enterprise Plan",
            "stage": "NonExistentStage",
            "value": 90000,
        },
        headers={"Authorization": f"Bearer {sales_token}"},
    )
    assert bad_deal.status_code == 422

    deal = (
        await client.post(
            "/api/v1/crm/deals",
            json={
                "pipeline_id": pipeline["id"],
                "contact_id": contact["id"],
                "account_name": "Northstar",
                "title": "Enterprise Plan",
                "stage": "Qualified",
                "value": 120000,
            },
            headers={"Authorization": f"Bearer {sales_token}"},
        )
    ).json()

    # Cross-org quotation blocked
    assert (
        await client.post(
            "/api/v1/crm/quotations",
            json={
                "deal_id": deal["id"],
                "quote_number": "QT-999",
                "amount": 120000,
                "valid_until": "2027-01-15",
            },
            headers={"Authorization": f"Bearer {beta_token}"},
        )
    ).status_code == 404

    assert (
        await client.post(
            "/api/v1/crm/quotations",
            json={
                "deal_id": deal["id"],
                "quote_number": "QT-101",
                "amount": 120000,
                "valid_until": "2027-01-15",
            },
            headers={"Authorization": f"Bearer {sales_token}"},
        )
    ).status_code == 201
    assert (
        await client.post(
            "/api/v1/crm/follow-ups",
            json={"deal_id": deal["id"], "due_date": "2026-12-15", "note": "Send MSA redlines"},
            headers={"Authorization": f"Bearer {sales_token}"},
        )
    ).status_code == 201
    assert (
        await client.post(
            "/api/v1/crm/interactions",
            json={"deal_id": deal["id"], "channel": "call", "summary": "Security review passed"},
            headers={"Authorization": f"Bearer {sales_token}"},
        )
    ).status_code == 201
