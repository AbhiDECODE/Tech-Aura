from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import httpx


class ConnectorError(Exception):
    def __init__(
        self,
        message: str,
        *,
        http_status: int | None = None,
        attempts: int = 1,
    ) -> None:
        super().__init__(message)
        self.http_status = http_status
        self.attempts = attempts


@dataclass(frozen=True, slots=True)
class ConnectorMetadata:
    provider_key: str
    display_name: str
    category: str
    auth_mode: str  # oauth2 | api_key | hmac_webhook
    description: str
    default_scopes: tuple[str, ...]
    required_config_fields: tuple[str, ...]
    supported_actions: tuple[str, ...]


@dataclass(slots=True)
class OAuthTokenResult:
    access_token: str
    refresh_token: str | None
    expires_in: int | None
    scopes: list[str]
    external_account_id: str | None = None


@dataclass(slots=True)
class VerificationResult:
    verified: bool
    external_account_id: str | None
    http_status: int | None
    details: dict[str, Any]
    error: str | None = None


@dataclass(slots=True)
class ActionResult:
    data: dict[str, Any]
    http_status: int | None
    attempts: int


class BaseConnector(ABC):
    metadata: ConnectorMetadata

    @staticmethod
    async def request_with_retry(
        http: httpx.AsyncClient,
        method: str,
        url: str,
        *,
        max_attempts: int = 3,
        backoff_base: float = 0.25,
        **kwargs: Any,
    ) -> tuple[httpx.Response, int]:
        """Execute outbound HTTP request with retry & exponential backoff on transient failures."""
        last_exc: Exception | None = None
        for attempt in range(1, max_attempts + 1):
            try:
                resp = await http.request(method, url, **kwargs)
                if resp.status_code in {429, 500, 502, 503, 504} and attempt < max_attempts:
                    await asyncio.sleep(min(backoff_base * (2 ** (attempt - 1)), 2.0))
                    continue
                return resp, attempt
            except httpx.HTTPError as exc:
                last_exc = exc
                if attempt < max_attempts:
                    await asyncio.sleep(min(backoff_base * (2 ** (attempt - 1)), 2.0))
                    continue
                raise ConnectorError(
                    f"HTTP transport error after {attempt} attempt(s): {exc}",
                    attempts=attempt,
                ) from exc

        raise ConnectorError(f"Request failed: {last_exc}", attempts=max_attempts)

    def build_authorize_url(
        self,
        *,
        state: str,
        redirect_uri: str,
        scopes: list[str],
        config: dict[str, Any],
    ) -> str:
        raise ConnectorError(f"{self.metadata.provider_key} does not support OAuth authorization.")

    async def exchange_code(
        self,
        http: httpx.AsyncClient,
        *,
        code: str,
        redirect_uri: str,
        config: dict[str, Any],
    ) -> OAuthTokenResult:
        raise ConnectorError(f"{self.metadata.provider_key} does not support OAuth token exchange.")

    async def refresh_access_token(
        self,
        http: httpx.AsyncClient,
        *,
        refresh_token: str,
        config: dict[str, Any],
    ) -> OAuthTokenResult:
        raise ConnectorError(f"{self.metadata.provider_key} does not support OAuth token refresh.")

    @abstractmethod
    async def verify_connection(
        self,
        http: httpx.AsyncClient,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> VerificationResult:
        """Perform an actual provider API verification call."""

    @abstractmethod
    async def execute_action(
        self,
        http: httpx.AsyncClient,
        *,
        action: str,
        params: dict[str, Any],
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> ActionResult:
        """Execute a supported provider action over live HTTP."""

    def verify_webhook_signature(
        self,
        *,
        headers: dict[str, str],
        raw_body: bytes,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> bool:
        return False

    async def revoke_connection(
        self,
        http: httpx.AsyncClient,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> bool:
        return True
