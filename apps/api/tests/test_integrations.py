from __future__ import annotations

import hashlib
import hmac
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.modules.integrations.models import IntegrationConnection
from tests.conftest import make_jwt


async def _bootstrap_org(
    client: AsyncClient,
    *,
    sub: str,
    email: str,
    name: str,
    slug: str,
) -> dict[str, str]:
    token = make_jwt(sub=sub, email=email, full_name=name)
    headers = {"Authorization": f"Bearer {token}"}
    await client.post(
        "/api/v1/organizations",
        json={"name": name, "slug": slug},
        headers=headers,
    )
    return headers


def _mock_response(status_code: int, payload: dict[str, object]) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = payload
    resp.text = json.dumps(payload)
    resp.headers = {"content-type": "application/json"}
    return resp


@pytest.mark.asyncio
async def test_catalog_contains_all_ten_connectors_and_secrets_never_exposed(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    headers = await _bootstrap_org(
        client,
        sub="hub_owner",
        email="hub@acme.dev",
        name="Hub Org",
        slug="hub-org",
    )

    cat_res = await client.get("/api/v1/integrations/catalog", headers=headers)
    assert cat_res.status_code == 200
    keys = {c["provider_key"] for c in cat_res.json()}
    assert keys == {
        "gmail",
        "google_calendar",
        "google_drive",
        "whatsapp_business",
        "slack",
        "microsoft_365",
        "razorpay",
        "google_maps",
        "generic_rest",
        "webhooks",
    }

    # Google Maps live API verification mocked as valid -> stored encrypted in DB, masked in API
    with patch(
        "app.modules.integrations.connectors.base.BaseConnector.request_with_retry",
        new=AsyncMock(return_value=(_mock_response(200, {"status": "OK", "results": []}), 1)),
    ):
        conn_res = await client.post(
            "/api/v1/integrations/connections",
            json={
                "provider_key": "google_maps",
                "credentials": {"api_key": "AIzaSy-secret-maps-key-9999"},
            },
            headers=headers,
        )
    assert conn_res.status_code == 201
    body = conn_res.json()
    assert body["status"] == "connected"
    assert body["has_credentials"] is True
    assert body["credential_hint"] == "****9999"
    assert "AIzaSy-secret-maps-key-9999" not in json.dumps(body)

    # DB row ciphertext must NOT contain plaintext API key
    async with db_session_factory() as session:
        row = (
            await session.execute(
                select(IntegrationConnection).where(IntegrationConnection.id == body["id"])
            )
        ).scalar_one()
        assert row.encrypted_credentials != ""
        assert "AIzaSy-secret-maps-key-9999" not in row.encrypted_credentials


@pytest.mark.asyncio
async def test_google_workspace_oauth_refresh_retry_and_revoke_lifecycle(
    client: AsyncClient,
) -> None:
    headers = await _bootstrap_org(
        client,
        sub="gw_owner",
        email="gw@acme.dev",
        name="Google Workspace Corp",
        slug="gw-corp",
    )

    # Create Gmail connection with per-org OAuth client config (secret masked in response)
    conn = (
        await client.post(
            "/api/v1/integrations/connections",
            json={
                "provider_key": "gmail",
                "config": {"client_id": "google-client-123", "client_secret": "google-secret-xyz"},
            },
            headers=headers,
        )
    ).json()
    assert conn["status"] == "pending_oauth"
    assert conn["config"]["client_secret"] == "****"

    auth_res = (
        await client.post(
            f"/api/v1/integrations/connections/{conn['id']}/oauth/authorize",
            json={"redirect_uri": "https://app.techaura.dev/oauth/callback"},
            headers=headers,
        )
    ).json()
    assert "accounts.google.com/o/oauth2/v2/auth" in auth_res["authorize_url"]
    state = auth_res["state"]

    # Invalid OAuth state rejected
    bad_cb = await client.post(
        f"/api/v1/integrations/connections/{conn['id']}/oauth/callback",
        json={"code": "auth-code-1", "state": "wrong-state-token-1234"},
        headers=headers,
    )
    assert bad_cb.status_code == 403

    # Valid OAuth callback -> token exchange + live Gmail /profile verification
    with patch(
        "app.modules.integrations.connectors.base.BaseConnector.request_with_retry",
        new=AsyncMock(
            side_effect=[
                (
                    _mock_response(
                        200,
                        {
                            "access_token": "ya29.initial-token",
                            "refresh_token": "1//refresh-token",
                            "expires_in": 3600,
                            "scope": "https://www.googleapis.com/auth/gmail.readonly",
                        },
                    ),
                    1,
                ),
                (
                    _mock_response(
                        200,
                        {"emailAddress": "ceo@gw-corp.com", "messagesTotal": 142},
                    ),
                    1,
                ),
            ]
        ),
    ):
        cb_res = await client.post(
            f"/api/v1/integrations/connections/{conn['id']}/oauth/callback",
            json={"code": "auth-code-1", "state": state},
            headers=headers,
        )
    assert cb_res.status_code == 200
    assert cb_res.json()["status"] == "connected"
    assert cb_res.json()["external_account_id"] == "ceo@gw-corp.com"

    # Refresh token & re-verify
    with patch(
        "app.modules.integrations.connectors.base.BaseConnector.request_with_retry",
        new=AsyncMock(
            side_effect=[
                (
                    _mock_response(
                        200,
                        {"access_token": "ya29.refreshed-token", "expires_in": 3600},
                    ),
                    1,
                ),
                (
                    _mock_response(
                        200,
                        {"emailAddress": "ceo@gw-corp.com", "messagesTotal": 143},
                    ),
                    1,
                ),
            ]
        ),
    ):
        ref_res = await client.post(
            f"/api/v1/integrations/connections/{conn['id']}/refresh",
            headers=headers,
        )
    assert ref_res.status_code == 200
    assert ref_res.json()["status"] == "connected"

    # Execute Gmail list_messages (simulated retry attempts=2 logged)
    with patch(
        "app.modules.integrations.connectors.base.BaseConnector.request_with_retry",
        new=AsyncMock(return_value=(_mock_response(200, {"messages": [{"id": "m1"}]}), 2)),
    ):
        exec_res = await client.post(
            f"/api/v1/integrations/connections/{conn['id']}/execute",
            json={"action": "list_messages", "params": {"max_results": 5}},
            headers=headers,
        )
    assert exec_res.status_code == 200
    assert exec_res.json()["attempts"] == 2

    # Revoke connection scrubs credentials & updates status
    with patch(
        "app.modules.integrations.connectors.base.BaseConnector.request_with_retry",
        new=AsyncMock(return_value=(_mock_response(200, {}), 1)),
    ):
        rev_res = await client.post(
            f"/api/v1/integrations/connections/{conn['id']}/revoke",
            headers=headers,
        )
    assert rev_res.status_code == 200
    assert rev_res.json()["status"] == "revoked"
    assert rev_res.json()["has_credentials"] is False


@pytest.mark.asyncio
async def test_failed_verification_never_fakes_connected_and_webhook_hmac_isolation(
    client: AsyncClient,
) -> None:
    alpha = await _bootstrap_org(
        client,
        sub="wh_alpha",
        email="alpha@wh.dev",
        name="Alpha Hub",
        slug="alpha-hub",
    )
    beta = await _bootstrap_org(
        client,
        sub="wh_beta",
        email="beta@wh.dev",
        name="Beta Hub",
        slug="beta-hub",
    )

    # Failed Slack auth.test must stay 'error', NEVER fake 'connected'
    with patch(
        "app.modules.integrations.connectors.base.BaseConnector.request_with_retry",
        new=AsyncMock(return_value=(_mock_response(200, {"ok": False, "error": "invalid_auth"}), 1)),
    ):
        bad_slack = await client.post(
            "/api/v1/integrations/connections",
            json={
                "provider_key": "slack",
                "credentials": {"access_token": "xoxb-bad-token"},
            },
            headers=alpha,
        )
    assert bad_slack.status_code == 201
    assert bad_slack.json()["status"] == "error"
    assert "invalid_auth" in (bad_slack.json()["last_error"] or "")

    # Webhook connector with HMAC verification & replay idempotency
    secret = "whsec_super_secret_987654"
    wh_conn = (
        await client.post(
            "/api/v1/integrations/connections",
            json={
                "provider_key": "webhooks",
                "credentials": {"webhook_secret": secret},
            },
            headers=alpha,
        )
    ).json()
    assert wh_conn["status"] == "connected"

    body_bytes = json.dumps({"invoice_id": "inv_1", "amount": 5000}).encode("utf-8")
    valid_sig = "sha256=" + hmac.new(secret.encode("utf-8"), body_bytes, hashlib.sha256).hexdigest()

    # Invalid signature rejected 403
    bad_wh = await client.post(
        f"/api/v1/integrations/connections/{wh_conn['id']}/webhooks/inbound",
        content=body_bytes,
        headers={
            **alpha,
            "Content-Type": "application/json",
            "X-Delivery-Id": "deliv-1",
            "X-Event-Type": "invoice.paid",
            "X-AuraHub-Signature-256": "sha256=deadbeef",
        },
    )
    assert bad_wh.status_code == 403

    # Valid signature processed & idempotent on repeated delivery_id
    ok_wh1 = await client.post(
        f"/api/v1/integrations/connections/{wh_conn['id']}/webhooks/inbound",
        content=body_bytes,
        headers={
            **alpha,
            "Content-Type": "application/json",
            "X-Delivery-Id": "deliv-2",
            "X-Event-Type": "invoice.paid",
            "X-AuraHub-Signature-256": valid_sig,
        },
    )
    assert ok_wh1.status_code == 200
    assert ok_wh1.json()["signature_verified"] is True

    ok_wh2 = await client.post(
        f"/api/v1/integrations/connections/{wh_conn['id']}/webhooks/inbound",
        content=body_bytes,
        headers={
            **alpha,
            "Content-Type": "application/json",
            "X-Delivery-Id": "deliv-2",
            "X-Event-Type": "invoice.paid",
            "X-AuraHub-Signature-256": valid_sig,
        },
    )
    assert ok_wh2.json()["id"] == ok_wh1.json()["id"]

    # Usage & logs recorded + strict cross-org isolation for Beta
    usage = (await client.get("/api/v1/integrations/usage", headers=alpha)).json()
    assert usage["total_webhook_events"] == 1
    assert usage["recent_failures"] >= 2

    assert (await client.get("/api/v1/integrations/connections", headers=beta)).json() == []
    assert (await client.get("/api/v1/integrations/logs", headers=beta)).json() == []
