import pytest
from httpx import AsyncClient

from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_marketing_campaigns_content_assets_emails_and_isolation(
    client: AsyncClient,
) -> None:
    owner_token = make_jwt(sub="mkt_owner", email="mkt@acme.dev")
    emp_token = make_jwt(sub="mkt_emp", email="emp@acme.dev")
    beta_token = make_jwt(sub="mkt_beta", email="beta@beta.dev")

    await client.post("/api/v1/users/sync", json={}, headers={"Authorization": f"Bearer {emp_token}"})
    await client.post(
        "/api/v1/organizations",
        json={"name": "Acme Mkt", "slug": "acme-mkt"},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    await client.post(
        "/api/v1/organizations",
        json={"name": "Beta Mkt", "slug": "beta-mkt"},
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
        await client.get("/api/v1/marketing/campaigns", headers={"Authorization": f"Bearer {emp_token}"})
    ).status_code == 403

    camp = (
        await client.post(
            "/api/v1/marketing/campaigns",
            json={"name": "AI OS Launch", "channel": "webinars", "budget": 20000},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).json()

    # Cross-org email campaign blocked
    assert (
        await client.post(
            "/api/v1/marketing/emails",
            json={"campaign_id": camp["id"], "subject": "Hi", "recipients_count": 100},
            headers={"Authorization": f"Bearer {beta_token}"},
        )
    ).status_code == 404

    # Invalid clicks > impressions rejected
    assert (
        await client.patch(
            f"/api/v1/marketing/campaigns/{camp['id']}/metrics",
            json={"spend": 5000, "impressions": 100, "clicks": 200, "leads_generated": 10},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).status_code == 422

    metrics_res = await client.patch(
        f"/api/v1/marketing/campaigns/{camp['id']}/metrics",
        json={"spend": 5000, "impressions": 10000, "clicks": 500, "leads_generated": 45},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert metrics_res.status_code == 200
    assert metrics_res.json()["ctr_percent"] == 5.0

    assert (
        await client.post(
            "/api/v1/marketing/content",
            json={
                "campaign_id": camp["id"],
                "title": "Executive AI Guide",
                "content_type": "whitepaper",
                "publish_date": "2026-12-15",
            },
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).status_code == 201

    assert (
        await client.post(
            "/api/v1/marketing/assets",
            json={
                "campaign_id": camp["id"],
                "name": "Hero Banner",
                "asset_type": "image",
                "object_path": "hero.png",
            },
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    ).status_code == 201
