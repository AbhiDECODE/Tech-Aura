from __future__ import annotations

import hashlib
import hmac
from typing import Any
from urllib.parse import urlencode

import httpx

from app.core.config import get_settings
from app.modules.integrations.connectors.base import (
    ActionResult,
    BaseConnector,
    ConnectorError,
    ConnectorMetadata,
    OAuthTokenResult,
    VerificationResult,
)
from app.modules.workflows.validator import validate_safe_external_url


def _hmac_sha256_hex(secret: str, message: bytes) -> str:
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


class WhatsAppBusinessConnector(BaseConnector):
    metadata = ConnectorMetadata(
        provider_key="whatsapp_business",
        display_name="WhatsApp Business Platform",
        category="Messaging",
        auth_mode="api_key",
        description="Send customer notifications and verify Meta Cloud API webhooks.",
        default_scopes=("whatsapp_business_messaging", "whatsapp_business_management"),
        required_config_fields=("phone_number_id",),
        supported_actions=("send_message",),
    )

    async def verify_connection(
        self,
        http: httpx.AsyncClient,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> VerificationResult:
        token = str(credentials.get("access_token") or "")
        phone_id = str(config.get("phone_number_id") or "")
        if not token or not phone_id:
            return VerificationResult(False, None, None, {}, "Missing access_token or phone_number_id.")
        resp, _ = await self.request_with_retry(
            http,
            "GET",
            f"https://graph.facebook.com/v21.0/{phone_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        if resp.status_code >= 400:
            return VerificationResult(False, None, resp.status_code, {}, resp.text[:200])
        data = resp.json()
        return VerificationResult(
            verified=True,
            external_account_id=str(data.get("display_phone_number") or phone_id),
            http_status=resp.status_code,
            details={"verified_name": data.get("verified_name")},
        )

    async def execute_action(
        self,
        http: httpx.AsyncClient,
        *,
        action: str,
        params: dict[str, Any],
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> ActionResult:
        if action != "send_message":
            raise ConnectorError(f"Unsupported WhatsApp action '{action}'.")
        token = str(credentials.get("access_token") or "")
        phone_id = str(config.get("phone_number_id") or "")
        resp, attempts = await self.request_with_retry(
            http,
            "POST",
            f"https://graph.facebook.com/v21.0/{phone_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "messaging_product": "whatsapp",
                "to": str(params["to"]),
                "type": "text",
                "text": {"body": str(params["text"])},
            },
        )
        if resp.status_code >= 400:
            raise ConnectorError(resp.text[:200], http_status=resp.status_code, attempts=attempts)
        return ActionResult(resp.json(), resp.status_code, attempts)

    def verify_webhook_signature(
        self,
        *,
        headers: dict[str, str],
        raw_body: bytes,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> bool:
        settings = get_settings()
        secret = str(
            credentials.get("app_secret")
            or credentials.get("webhook_secret")
            or settings.whatsapp_app_secret
        )
        sig = headers.get("x-hub-signature-256", "")
        if not secret or not sig.startswith("sha256="):
            return False
        expected = f"sha256={_hmac_sha256_hex(secret, raw_body)}"
        return hmac.compare_digest(expected, sig)


class SlackConnector(BaseConnector):
    metadata = ConnectorMetadata(
        provider_key="slack",
        display_name="Slack",
        category="Messaging",
        auth_mode="oauth2",
        description="Channel alerts, executive approvals, and Slack Events API webhook handling.",
        default_scopes=("chat:write", "channels:read"),
        required_config_fields=(),
        supported_actions=("post_message",),
    )

    def _client_creds(self, config: dict[str, Any]) -> tuple[str, str]:
        settings = get_settings()
        cid = str(config.get("client_id") or settings.slack_oauth_client_id).strip()
        csec = str(config.get("client_secret") or settings.slack_oauth_client_secret).strip()
        if not cid:
            raise ConnectorError("Slack OAuth client_id is not configured.")
        return cid, csec

    def build_authorize_url(
        self,
        *,
        state: str,
        redirect_uri: str,
        scopes: list[str],
        config: dict[str, Any],
    ) -> str:
        cid, _ = self._client_creds(config)
        query = urlencode(
            {
                "client_id": cid,
                "redirect_uri": redirect_uri,
                "scope": ",".join(scopes or list(self.metadata.default_scopes)),
                "state": state,
            }
        )
        return f"https://slack.com/oauth/v2/authorize?{query}"

    async def exchange_code(
        self,
        http: httpx.AsyncClient,
        *,
        code: str,
        redirect_uri: str,
        config: dict[str, Any],
    ) -> OAuthTokenResult:
        cid, csec = self._client_creds(config)
        resp, attempts = await self.request_with_retry(
            http,
            "POST",
            "https://slack.com/api/oauth.v2.access",
            data={
                "code": code,
                "client_id": cid,
                "client_secret": csec,
                "redirect_uri": redirect_uri,
            },
        )
        data = resp.json()
        if resp.status_code >= 400 or not data.get("ok"):
            raise ConnectorError(
                f"Slack OAuth exchange failed: {data.get('error', resp.text[:160])}",
                http_status=resp.status_code,
                attempts=attempts,
            )
        return OAuthTokenResult(
            access_token=str(data["access_token"]),
            refresh_token=data.get("refresh_token"),
            expires_in=int(data["expires_in"]) if data.get("expires_in") else None,
            scopes=str(data.get("scope", "")).split(","),
            external_account_id=str(data.get("team", {}).get("name") or ""),
        )

    async def verify_connection(
        self,
        http: httpx.AsyncClient,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> VerificationResult:
        token = str(credentials.get("access_token") or credentials.get("bot_token") or "")
        if not token:
            return VerificationResult(False, None, None, {}, "Missing Slack token.")
        resp, _ = await self.request_with_retry(
            http,
            "POST",
            "https://slack.com/api/auth.test",
            headers={"Authorization": f"Bearer {token}"},
        )
        data = resp.json() if resp.status_code < 500 else {}
        if resp.status_code >= 400 or not data.get("ok"):
            return VerificationResult(
                False,
                None,
                resp.status_code,
                {},
                str(data.get("error") or resp.text[:200]),
            )
        return VerificationResult(
            verified=True,
            external_account_id=str(data.get("team") or data.get("team_id") or "slack-workspace"),
            http_status=resp.status_code,
            details={"user": data.get("user"), "team_id": data.get("team_id")},
        )

    async def execute_action(
        self,
        http: httpx.AsyncClient,
        *,
        action: str,
        params: dict[str, Any],
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> ActionResult:
        if action != "post_message":
            raise ConnectorError(f"Unsupported Slack action '{action}'.")
        token = str(credentials.get("access_token") or credentials.get("bot_token") or "")
        channel = str(params.get("channel") or config.get("default_channel") or "")
        if not channel:
            raise ConnectorError("Slack channel is required.")
        resp, attempts = await self.request_with_retry(
            http,
            "POST",
            "https://slack.com/api/chat.postMessage",
            headers={"Authorization": f"Bearer {token}"},
            json={"channel": channel, "text": str(params.get("text", ""))},
        )
        data = resp.json() if resp.status_code < 500 else {}
        if resp.status_code >= 400 or not data.get("ok"):
            raise ConnectorError(
                str(data.get("error") or resp.text[:200]),
                http_status=resp.status_code,
                attempts=attempts,
            )
        return ActionResult(data, resp.status_code, attempts)

    def verify_webhook_signature(
        self,
        *,
        headers: dict[str, str],
        raw_body: bytes,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> bool:
        secret = str(credentials.get("signing_secret") or credentials.get("webhook_secret") or "")
        ts = headers.get("x-slack-request-timestamp", "")
        sig = headers.get("x-slack-signature", "")
        if not secret or not ts or not sig.startswith("v0="):
            return False
        basestring = f"v0:{ts}:".encode("utf-8") + raw_body
        expected = f"v0={_hmac_sha256_hex(secret, basestring)}"
        return hmac.compare_digest(expected, sig)

    async def revoke_connection(
        self,
        http: httpx.AsyncClient,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> bool:
        token = str(credentials.get("access_token") or credentials.get("bot_token") or "")
        if not token:
            return True
        resp, _ = await self.request_with_retry(
            http,
            "POST",
            "https://slack.com/api/auth.revoke",
            headers={"Authorization": f"Bearer {token}"},
        )
        return resp.status_code == 200


class Microsoft365Connector(BaseConnector):
    metadata = ConnectorMetadata(
        provider_key="microsoft_365",
        display_name="Microsoft 365",
        category="Enterprise Suite",
        auth_mode="oauth2",
        description="Connect Outlook Mail, Microsoft Calendar, and Entra profiles via Microsoft Graph.",
        default_scopes=("User.Read", "Mail.Read", "Calendars.Read", "offline_access"),
        required_config_fields=("tenant_id",),
        supported_actions=("get_profile", "list_mail", "list_events"),
    )

    def _client_creds(self, config: dict[str, Any]) -> tuple[str, str, str]:
        settings = get_settings()
        tenant = str(config.get("tenant_id") or "common").strip()
        cid = str(config.get("client_id") or settings.microsoft_oauth_client_id).strip()
        csec = str(config.get("client_secret") or settings.microsoft_oauth_client_secret).strip()
        if not cid:
            raise ConnectorError("Microsoft 365 OAuth client_id is not configured.")
        return tenant, cid, csec

    def build_authorize_url(
        self,
        *,
        state: str,
        redirect_uri: str,
        scopes: list[str],
        config: dict[str, Any],
    ) -> str:
        tenant, cid, _ = self._client_creds(config)
        query = urlencode(
            {
                "client_id": cid,
                "redirect_uri": redirect_uri,
                "response_type": "code",
                "scope": " ".join(scopes or list(self.metadata.default_scopes)),
                "state": state,
            }
        )
        return f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize?{query}"

    async def exchange_code(
        self,
        http: httpx.AsyncClient,
        *,
        code: str,
        redirect_uri: str,
        config: dict[str, Any],
    ) -> OAuthTokenResult:
        tenant, cid, csec = self._client_creds(config)
        resp, attempts = await self.request_with_retry(
            http,
            "POST",
            f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
            data={
                "client_id": cid,
                "client_secret": csec,
                "code": code,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        if resp.status_code >= 400:
            raise ConnectorError(resp.text[:200], http_status=resp.status_code, attempts=attempts)
        payload = resp.json()
        return OAuthTokenResult(
            access_token=str(payload["access_token"]),
            refresh_token=payload.get("refresh_token"),
            expires_in=int(payload["expires_in"]) if payload.get("expires_in") else None,
            scopes=str(payload.get("scope", "")).split(),
        )

    async def refresh_access_token(
        self,
        http: httpx.AsyncClient,
        *,
        refresh_token: str,
        config: dict[str, Any],
    ) -> OAuthTokenResult:
        tenant, cid, csec = self._client_creds(config)
        resp, attempts = await self.request_with_retry(
            http,
            "POST",
            f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
            data={
                "client_id": cid,
                "client_secret": csec,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
        )
        if resp.status_code >= 400:
            raise ConnectorError(resp.text[:200], http_status=resp.status_code, attempts=attempts)
        payload = resp.json()
        return OAuthTokenResult(
            access_token=str(payload["access_token"]),
            refresh_token=payload.get("refresh_token") or refresh_token,
            expires_in=int(payload["expires_in"]) if payload.get("expires_in") else None,
            scopes=str(payload.get("scope", "")).split(),
        )

    async def verify_connection(
        self,
        http: httpx.AsyncClient,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> VerificationResult:
        token = str(credentials.get("access_token") or "")
        if not token:
            return VerificationResult(False, None, None, {}, "Missing Microsoft Graph access token.")
        resp, _ = await self.request_with_retry(
            http,
            "GET",
            "https://graph.microsoft.com/v1.0/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        if resp.status_code >= 400:
            return VerificationResult(False, None, resp.status_code, {}, resp.text[:200])
        data = resp.json()
        return VerificationResult(
            verified=True,
            external_account_id=str(data.get("userPrincipalName") or data.get("mail") or "m365"),
            http_status=resp.status_code,
            details={"display_name": data.get("displayName")},
        )

    async def execute_action(
        self,
        http: httpx.AsyncClient,
        *,
        action: str,
        params: dict[str, Any],
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> ActionResult:
        token = str(credentials.get("access_token") or "")
        headers = {"Authorization": f"Bearer {token}"}
        path_map = {
            "get_profile": "https://graph.microsoft.com/v1.0/me",
            "list_mail": "https://graph.microsoft.com/v1.0/me/messages?$top=10",
            "list_events": "https://graph.microsoft.com/v1.0/me/events?$top=10",
        }
        url = path_map.get(action)
        if not url:
            raise ConnectorError(f"Unsupported Microsoft 365 action '{action}'.")
        resp, attempts = await self.request_with_retry(http, "GET", url, headers=headers)
        if resp.status_code >= 400:
            raise ConnectorError(resp.text[:200], http_status=resp.status_code, attempts=attempts)
        return ActionResult(resp.json(), resp.status_code, attempts)


class RazorpayConnector(BaseConnector):
    metadata = ConnectorMetadata(
        provider_key="razorpay",
        display_name="Razorpay",
        category="Finance",
        auth_mode="api_key",
        description="Payment reconciliation, invoice settlement sync, and Razorpay signature webhooks.",
        default_scopes=("payments:read", "invoices:read", "webhooks:verify"),
        required_config_fields=(),
        supported_actions=("list_payments", "list_invoices"),
    )

    async def verify_connection(
        self,
        http: httpx.AsyncClient,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> VerificationResult:
        key_id = str(credentials.get("key_id") or "")
        key_secret = str(credentials.get("key_secret") or "")
        if not key_id or not key_secret:
            return VerificationResult(False, None, None, {}, "Missing Razorpay key_id or key_secret.")
        resp, _ = await self.request_with_retry(
            http,
            "GET",
            "https://api.razorpay.com/v1/payments",
            auth=(key_id, key_secret),
            params={"count": 1},
        )
        if resp.status_code >= 400:
            return VerificationResult(False, None, resp.status_code, {}, resp.text[:200])
        return VerificationResult(
            verified=True,
            external_account_id=key_id,
            http_status=resp.status_code,
            details={"items_checked": len(resp.json().get("items", []))},
        )

    async def execute_action(
        self,
        http: httpx.AsyncClient,
        *,
        action: str,
        params: dict[str, Any],
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> ActionResult:
        key_id = str(credentials.get("key_id") or "")
        key_secret = str(credentials.get("key_secret") or "")
        endpoint = {
            "list_payments": "https://api.razorpay.com/v1/payments",
            "list_invoices": "https://api.razorpay.com/v1/invoices",
        }.get(action)
        if not endpoint:
            raise ConnectorError(f"Unsupported Razorpay action '{action}'.")
        resp, attempts = await self.request_with_retry(
            http,
            "GET",
            endpoint,
            auth=(key_id, key_secret),
            params={"count": int(params.get("count", 10))},
        )
        if resp.status_code >= 400:
            raise ConnectorError(resp.text[:200], http_status=resp.status_code, attempts=attempts)
        return ActionResult(resp.json(), resp.status_code, attempts)

    def verify_webhook_signature(
        self,
        *,
        headers: dict[str, str],
        raw_body: bytes,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> bool:
        settings = get_settings()
        secret = str(credentials.get("webhook_secret") or settings.razorpay_webhook_secret or "")
        sig = headers.get("x-razorpay-signature", "")
        if not secret or not sig:
            return False
        expected = _hmac_sha256_hex(secret, raw_body)
        return hmac.compare_digest(expected, sig)


class GoogleMapsConnector(BaseConnector):
    metadata = ConnectorMetadata(
        provider_key="google_maps",
        display_name="Google Maps",
        category="Location Intelligence",
        auth_mode="api_key",
        description="Geocoding and distance calculation for territory & operations logistics.",
        default_scopes=("geocoding", "distance_matrix"),
        required_config_fields=(),
        supported_actions=("geocode",),
    )

    async def verify_connection(
        self,
        http: httpx.AsyncClient,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> VerificationResult:
        api_key = str(credentials.get("api_key") or "")
        if not api_key:
            return VerificationResult(False, None, None, {}, "Missing Google Maps api_key.")
        resp, _ = await self.request_with_retry(
            http,
            "GET",
            "https://maps.googleapis.com/maps/api/geocode/json",
            params={"address": "Bengaluru", "key": api_key},
        )
        body = resp.json() if resp.status_code < 500 else {}
        if resp.status_code >= 400 or body.get("status") == "REQUEST_DENIED":
            return VerificationResult(
                False,
                None,
                resp.status_code,
                {},
                str(body.get("error_message") or resp.text[:200]),
            )
        return VerificationResult(
            verified=True,
            external_account_id="google-maps-api",
            http_status=resp.status_code,
            details={"status": body.get("status")},
        )

    async def execute_action(
        self,
        http: httpx.AsyncClient,
        *,
        action: str,
        params: dict[str, Any],
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> ActionResult:
        if action != "geocode":
            raise ConnectorError(f"Unsupported Google Maps action '{action}'.")
        api_key = str(credentials.get("api_key") or "")
        resp, attempts = await self.request_with_retry(
            http,
            "GET",
            "https://maps.googleapis.com/maps/api/geocode/json",
            params={"address": str(params.get("address", "")), "key": api_key},
        )
        if resp.status_code >= 400:
            raise ConnectorError(resp.text[:200], http_status=resp.status_code, attempts=attempts)
        return ActionResult(resp.json(), resp.status_code, attempts)


class GenericRestConnector(BaseConnector):
    metadata = ConnectorMetadata(
        provider_key="generic_rest",
        display_name="Generic REST APIs",
        category="Developer Platform",
        auth_mode="api_key",
        description="Connect any external HTTPS REST service with custom headers and SSRF guards.",
        default_scopes=("rest:read", "rest:write"),
        required_config_fields=("base_url",),
        supported_actions=("request",),
    )

    async def verify_connection(
        self,
        http: httpx.AsyncClient,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> VerificationResult:
        base_url = str(config.get("base_url") or "").rstrip("/")
        if not base_url:
            return VerificationResult(False, None, None, {}, "Missing base_url in config.")
        validate_safe_external_url(base_url)
        health_path = str(config.get("health_path") or "/health")
        token = str(credentials.get("api_key") or credentials.get("access_token") or "")
        header_name = str(config.get("auth_header") or "Authorization")
        headers = (
            {header_name: f"Bearer {token}" if header_name == "Authorization" else token}
            if token
            else {}
        )
        resp, _ = await self.request_with_retry(
            http,
            "GET",
            f"{base_url}{health_path}",
            headers=headers,
        )
        if resp.status_code >= 400:
            return VerificationResult(False, None, resp.status_code, {}, resp.text[:200])
        return VerificationResult(
            verified=True,
            external_account_id=base_url,
            http_status=resp.status_code,
            details={"health_path": health_path},
        )

    async def execute_action(
        self,
        http: httpx.AsyncClient,
        *,
        action: str,
        params: dict[str, Any],
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> ActionResult:
        if action != "request":
            raise ConnectorError(f"Unsupported Generic REST action '{action}'.")
        base_url = str(config.get("base_url") or "").rstrip("/")
        validate_safe_external_url(base_url)
        path = str(params.get("path") or "/")
        if not path.startswith("/"):
            path = f"/{path}"
        method = str(params.get("method") or "GET").upper()
        token = str(credentials.get("api_key") or credentials.get("access_token") or "")
        header_name = str(config.get("auth_header") or "Authorization")
        headers = (
            {header_name: f"Bearer {token}" if header_name == "Authorization" else token}
            if token
            else {}
        )
        resp, attempts = await self.request_with_retry(
            http,
            method,
            f"{base_url}{path}",
            headers=headers,
            params=params.get("query"),
            json=params.get("body"),
        )
        if resp.status_code >= 400:
            raise ConnectorError(resp.text[:200], http_status=resp.status_code, attempts=attempts)
        content = resp.json() if "application/json" in resp.headers.get("content-type", "") else {"text": resp.text[:500]}
        return ActionResult(
            content if isinstance(content, dict) else {"data": content},
            resp.status_code,
            attempts,
        )


class WebhooksConnector(BaseConnector):
    metadata = ConnectorMetadata(
        provider_key="webhooks",
        display_name="Webhooks",
        category="Developer Platform",
        auth_mode="hmac_webhook",
        description="Receive cryptographically signed inbound events and dispatch signed outbound hooks.",
        default_scopes=("webhooks:receive", "webhooks:dispatch"),
        required_config_fields=(),
        supported_actions=("dispatch_outbound",),
    )

    async def verify_connection(
        self,
        http: httpx.AsyncClient,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> VerificationResult:
        secret = str(credentials.get("webhook_secret") or "")
        if len(secret) < 8:
            return VerificationResult(
                False,
                None,
                None,
                {},
                "Webhook secret must be at least 8 characters.",
            )
        target_url = str(config.get("target_url") or "").strip()
        if target_url:
            validate_safe_external_url(target_url)
            resp, _ = await self.request_with_retry(
                http,
                "POST",
                target_url,
                headers={"X-AuraHub-Event": "connection.verified"},
                json={"event": "connection.verified"},
            )
            if resp.status_code >= 400:
                return VerificationResult(False, None, resp.status_code, {}, resp.text[:200])
            return VerificationResult(True, target_url, resp.status_code, {"mode": "outbound+inbound"})
        return VerificationResult(True, "inbound-hmac-sha256", 200, {"mode": "inbound"})

    async def execute_action(
        self,
        http: httpx.AsyncClient,
        *,
        action: str,
        params: dict[str, Any],
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> ActionResult:
        if action != "dispatch_outbound":
            raise ConnectorError(f"Unsupported Webhooks action '{action}'.")
        target_url = str(params.get("target_url") or config.get("target_url") or "").strip()
        if not target_url:
            raise ConnectorError("Outbound webhook target_url is required.")
        validate_safe_external_url(target_url)
        secret = str(credentials.get("webhook_secret") or "")
        import json

        raw = json.dumps(params.get("payload", {}), separators=(",", ":")).encode("utf-8")
        sig = f"sha256={_hmac_sha256_hex(secret, raw)}"
        resp, attempts = await self.request_with_retry(
            http,
            "POST",
            target_url,
            content=raw,
            headers={
                "Content-Type": "application/json",
                "X-AuraHub-Signature-256": sig,
            },
        )
        if resp.status_code >= 400:
            raise ConnectorError(resp.text[:200], http_status=resp.status_code, attempts=attempts)
        return ActionResult({"delivered": True, "status_code": resp.status_code}, resp.status_code, attempts)

    def verify_webhook_signature(
        self,
        *,
        headers: dict[str, str],
        raw_body: bytes,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> bool:
        secret = str(credentials.get("webhook_secret") or "")
        sig = headers.get("x-aurahub-signature-256", "")
        if not secret or not sig.startswith("sha256="):
            return False
        expected = f"sha256={_hmac_sha256_hex(secret, raw_body)}"
        return hmac.compare_digest(expected, sig)
