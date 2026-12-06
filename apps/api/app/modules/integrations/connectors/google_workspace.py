from __future__ import annotations

import base64
from email.message import EmailMessage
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


class _GoogleWorkspaceConnector(BaseConnector):
    AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
    TOKEN_URL = "https://oauth2.googleapis.com/token"
    REVOKE_URL = "https://oauth2.googleapis.com/revoke"

    def _client_creds(self, config: dict[str, Any]) -> tuple[str, str]:
        settings = get_settings()
        client_id = str(config.get("client_id") or settings.google_oauth_client_id).strip()
        client_secret = str(
            config.get("client_secret") or settings.google_oauth_client_secret
        ).strip()
        if not client_id:
            raise ConnectorError("Google OAuth client_id is not configured.")
        return client_id, client_secret

    def build_authorize_url(
        self,
        *,
        state: str,
        redirect_uri: str,
        scopes: list[str],
        config: dict[str, Any],
    ) -> str:
        client_id, _ = self._client_creds(config)
        scope_str = " ".join(scopes or list(self.metadata.default_scopes))
        query = urlencode(
            {
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "response_type": "code",
                "scope": scope_str,
                "access_type": "offline",
                "prompt": "consent",
                "state": state,
            }
        )
        return f"{self.AUTH_URL}?{query}"

    async def exchange_code(
        self,
        http: httpx.AsyncClient,
        *,
        code: str,
        redirect_uri: str,
        config: dict[str, Any],
    ) -> OAuthTokenResult:
        client_id, client_secret = self._client_creds(config)
        resp, attempts = await self.request_with_retry(
            http,
            "POST",
            self.TOKEN_URL,
            data={
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        if resp.status_code >= 400:
            raise ConnectorError(
                f"Google OAuth code exchange failed: {resp.text[:200]}",
                http_status=resp.status_code,
                attempts=attempts,
            )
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
        client_id, client_secret = self._client_creds(config)
        resp, attempts = await self.request_with_retry(
            http,
            "POST",
            self.TOKEN_URL,
            data={
                "refresh_token": refresh_token,
                "client_id": client_id,
                "client_secret": client_secret,
                "grant_type": "refresh_token",
            },
        )
        if resp.status_code >= 400:
            raise ConnectorError(
                f"Google OAuth refresh failed: {resp.text[:200]}",
                http_status=resp.status_code,
                attempts=attempts,
            )
        payload = resp.json()
        return OAuthTokenResult(
            access_token=str(payload["access_token"]),
            refresh_token=payload.get("refresh_token") or refresh_token,
            expires_in=int(payload["expires_in"]) if payload.get("expires_in") else None,
            scopes=str(payload.get("scope", "")).split(),
        )

    async def revoke_connection(
        self,
        http: httpx.AsyncClient,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> bool:
        token = str(credentials.get("refresh_token") or credentials.get("access_token") or "")
        if not token:
            return True
        resp, _ = await self.request_with_retry(
            http,
            "POST",
            self.REVOKE_URL,
            params={"token": token},
        )
        return resp.status_code in {200, 400}


class GmailConnector(_GoogleWorkspaceConnector):
    metadata = ConnectorMetadata(
        provider_key="gmail",
        display_name="Gmail",
        category="Google Workspace",
        auth_mode="oauth2",
        description="Read executive threads and send verified organizational emails via Gmail API.",
        default_scopes=(
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/gmail.send",
        ),
        required_config_fields=(),
        supported_actions=("list_messages", "send_email"),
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
            return VerificationResult(False, None, None, {}, "Missing OAuth access token.")
        resp, _ = await self.request_with_retry(
            http,
            "GET",
            "https://gmail.googleapis.com/gmail/v1/users/me/profile",
            headers={"Authorization": f"Bearer {token}"},
        )
        if resp.status_code >= 400:
            return VerificationResult(False, None, resp.status_code, {}, resp.text[:200])
        data = resp.json()
        return VerificationResult(
            verified=True,
            external_account_id=str(data.get("emailAddress") or "gmail-user"),
            http_status=resp.status_code,
            details={"messages_total": data.get("messagesTotal")},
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
        if action == "list_messages":
            max_results = int(params.get("max_results", 10))
            resp, attempts = await self.request_with_retry(
                http,
                "GET",
                "https://gmail.googleapis.com/gmail/v1/users/me/messages",
                headers=headers,
                params={"maxResults": max_results},
            )
            if resp.status_code >= 400:
                raise ConnectorError(resp.text[:200], http_status=resp.status_code, attempts=attempts)
            return ActionResult(resp.json(), resp.status_code, attempts)

        if action == "send_email":
            msg = EmailMessage()
            msg["To"] = str(params["to"])
            msg["Subject"] = str(params["subject"])
            msg.set_content(str(params.get("body", "")))
            raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
            resp, attempts = await self.request_with_retry(
                http,
                "POST",
                "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
                headers=headers,
                json={"raw": raw},
            )
            if resp.status_code >= 400:
                raise ConnectorError(resp.text[:200], http_status=resp.status_code, attempts=attempts)
            return ActionResult(resp.json(), resp.status_code, attempts)

        raise ConnectorError(f"Unsupported Gmail action '{action}'.")


class GoogleCalendarConnector(_GoogleWorkspaceConnector):
    metadata = ConnectorMetadata(
        provider_key="google_calendar",
        display_name="Google Calendar",
        category="Google Workspace",
        auth_mode="oauth2",
        description="Sync executive calendars and schedule milestone events via Calendar API.",
        default_scopes=("https://www.googleapis.com/auth/calendar.events",),
        required_config_fields=(),
        supported_actions=("list_events", "create_event"),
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
            return VerificationResult(False, None, None, {}, "Missing OAuth access token.")
        resp, _ = await self.request_with_retry(
            http,
            "GET",
            "https://www.googleapis.com/calendar/v3/users/me/calendarList",
            headers={"Authorization": f"Bearer {token}"},
            params={"maxResults": 5},
        )
        if resp.status_code >= 400:
            return VerificationResult(False, None, resp.status_code, {}, resp.text[:200])
        items = resp.json().get("items", [])
        primary = next((c for c in items if c.get("primary")), items[0] if items else {})
        return VerificationResult(
            verified=True,
            external_account_id=str(primary.get("id") or "primary-calendar"),
            http_status=resp.status_code,
            details={"calendars_count": len(items)},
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
        cal_id = str(config.get("calendar_id") or "primary")
        if action == "list_events":
            resp, attempts = await self.request_with_retry(
                http,
                "GET",
                f"https://www.googleapis.com/calendar/v3/calendars/{cal_id}/events",
                headers=headers,
                params={"maxResults": int(params.get("max_results", 10)), "singleEvents": "true"},
            )
            if resp.status_code >= 400:
                raise ConnectorError(resp.text[:200], http_status=resp.status_code, attempts=attempts)
            return ActionResult(resp.json(), resp.status_code, attempts)

        if action == "create_event":
            resp, attempts = await self.request_with_retry(
                http,
                "POST",
                f"https://www.googleapis.com/calendar/v3/calendars/{cal_id}/events",
                headers=headers,
                json={
                    "summary": str(params["summary"]),
                    "start": {"dateTime": str(params["start_iso"])},
                    "end": {"dateTime": str(params["end_iso"])},
                },
            )
            if resp.status_code >= 400:
                raise ConnectorError(resp.text[:200], http_status=resp.status_code, attempts=attempts)
            return ActionResult(resp.json(), resp.status_code, attempts)

        raise ConnectorError(f"Unsupported Google Calendar action '{action}'.")


class GoogleDriveConnector(_GoogleWorkspaceConnector):
    metadata = ConnectorMetadata(
        provider_key="google_drive",
        display_name="Google Drive",
        category="Google Workspace",
        auth_mode="oauth2",
        description="Index shared drive files and fetch document metadata via Drive API v3.",
        default_scopes=("https://www.googleapis.com/auth/drive.readonly",),
        required_config_fields=(),
        supported_actions=("list_files",),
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
            return VerificationResult(False, None, None, {}, "Missing OAuth access token.")
        resp, _ = await self.request_with_retry(
            http,
            "GET",
            "https://www.googleapis.com/drive/v3/about",
            headers={"Authorization": f"Bearer {token}"},
            params={"fields": "user,storageQuota"},
        )
        if resp.status_code >= 400:
            return VerificationResult(False, None, resp.status_code, {}, resp.text[:200])
        user_info = resp.json().get("user", {})
        return VerificationResult(
            verified=True,
            external_account_id=str(user_info.get("emailAddress") or "google-drive-user"),
            http_status=resp.status_code,
            details={"display_name": user_info.get("displayName")},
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
        if action != "list_files":
            raise ConnectorError(f"Unsupported Google Drive action '{action}'.")
        resp, attempts = await self.request_with_retry(
            http,
            "GET",
            "https://www.googleapis.com/drive/v3/files",
            headers={"Authorization": f"Bearer {token}"},
            params={"pageSize": int(params.get("page_size", 15)), "fields": "files(id,name,mimeType)"},
        )
        if resp.status_code >= 400:
            raise ConnectorError(resp.text[:200], http_status=resp.status_code, attempts=attempts)
        return ActionResult(resp.json(), resp.status_code, attempts)
