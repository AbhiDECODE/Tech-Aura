import pytest
from httpx import AsyncClient

from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_support_tickets_conversations_kb_escalations_and_isolation(
    client: AsyncClient,
) -> None:
    owner_token = make_jwt(sub="sup_owner", email="sup@acme.dev")
    emp_token = make_jwt(sub="sup_emp", email="emp@acme.dev")
    beta_token = make_jwt(sub="sup_beta", email="beta@beta.dev")

    await client.post("/api/v1/users/sync", json={}, headers={"Authorization": f"Bearer {emp_token}"})
    await client.post(
        "/api/v1/organizations",
        json={"name": "Acme Sup", "slug": "acme-sup"},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    await client.post(
        "/api/v1/organizations",
        json={"name": "Beta Sup", "slug": "beta-sup"},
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
        await client.get("/api/v1/support/tickets", headers={"Authorization": f"Bearer {emp_token}"})
    ).status_code == 403

    ticket = (
        await client.post(
            "/api/v1/support/tickets",
            json={
                "ticket_number": "SUP-101",
                "customer_email": "admin@northstar.dev",
                "subject": "SSO rotation error",
                "priority": "urgent",
                "sla_hours": 4,
            },
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).json()

    # Cross-org reply blocked
    assert (
        await client.post(
            f"/api/v1/support/tickets/{ticket['id']}/messages",
            json={"sender_type": "agent", "body": "Cross org"},
            headers={"Authorization": f"Bearer {beta_token}"},
        )
    ).status_code == 404

    assert (
        await client.post(
            f"/api/v1/support/tickets/{ticket['id']}/messages",
            json={"sender_type": "agent", "body": "Investigating SAML metadata mismatch."},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).status_code == 201

    assert (
        await client.post(
            "/api/v1/support/escalations",
            json={"ticket_id": ticket["id"], "severity": 4, "reason": "Enterprise outage risk"},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).status_code == 201

    assert (
        await client.post(
            "/api/v1/support/kb",
            json={
                "slug": "saml-cert-rotation",
                "title": "SAML Certificate Rotation Guide",
                "category": "Identity",
                "content": "Upload updated IdP XML metadata under Settings -> Security.",
            },
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).status_code == 201

    sla = (
        await client.get("/api/v1/support/sla-summary", headers={"Authorization": f"Bearer {owner_token}"})
    ).json()
    assert sla["total_tickets"] == 1
    assert sla["escalated_tickets"] == 1
