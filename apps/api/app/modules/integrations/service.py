from __future__ import annotations

import hashlib
import secrets
import time
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, ConflictError, DomainValidationError
from app.core.module_helpers import get_org_record_or_404
from app.modules.integrations.connectors.base import ConnectorError
from app.modules.integrations.connectors.registry import CONNECTOR_INSTANCES, get_connector
from app.modules.integrations.crypto import (
    build_credential_hint,
    decrypt_credentials,
    encrypt_credentials,
)
from app.modules.integrations.models import (
    IntegrationConnection,
    IntegrationLog,
    IntegrationOAuthState,
    IntegrationWebhookEvent,
)
from app.modules.integrations.schemas import (
    ConnectionCreateInput,
    ConnectionOut,
    ConnectorCatalogOut,
    ExecuteActionInput,
    ExecuteActionOut,
    IntegrationUsageSummaryOut,
    OAuthAuthorizeInput,
    OAuthAuthorizeOut,
    OAuthCallbackInput,
)
from app.services.audit_service import record_audit_event

_SECRET_CONFIG_KEYS = frozenset({"client_secret", "secret", "api_key", "webhook_secret"})


def _hash_state(state: str) -> str:
    return hashlib.sha256(state.encode("utf-8")).hexdigest()


def _sanitize_config(raw: dict[str, Any]) -> dict[str, Any]:
    return {
        k: ("****" if k.lower() in _SECRET_CONFIG_KEYS else v)
        for k, v in raw.items()
    }


def to_connection_out(conn: IntegrationConnection) -> ConnectionOut:
    """Serialize connection safely without ever returning plaintext secrets or tokens."""
    return ConnectionOut(
        id=conn.id,
        organization_id=conn.organization_id,
        provider_key=conn.provider_key,
        display_name=conn.display_name,
        auth_mode=conn.auth_mode,
        status=conn.status,
        scopes=list(conn.scopes_json),
        config=_sanitize_config(dict(conn.config_json)),
        has_credentials=bool(conn.encrypted_credentials),
        credential_hint=conn.credential_hint,
        external_account_id=conn.external_account_id,
        token_expires_at=conn.token_expires_at,
        last_verified_at=conn.last_verified_at,
        last_error=conn.last_error,
        calls_count=conn.calls_count,
        webhook_events_count=conn.webhook_events_count,
        created_at=conn.created_at,
        updated_at=conn.updated_at,
    )


def list_catalog() -> list[ConnectorCatalogOut]:
    return [
        ConnectorCatalogOut(
            provider_key=c.metadata.provider_key,
            display_name=c.metadata.display_name,
            category=c.metadata.category,
            auth_mode=c.metadata.auth_mode,
            description=c.metadata.description,
            default_scopes=list(c.metadata.default_scopes),
            required_config_fields=list(c.metadata.required_config_fields),
            supported_actions=list(c.metadata.supported_actions),
        )
        for c in CONNECTOR_INSTANCES
    ]


async def list_connections(
    session: AsyncSession,
    organization_id: str,
) -> list[IntegrationConnection]:
    stmt = (
        select(IntegrationConnection)
        .where(IntegrationConnection.organization_id == organization_id)
        .order_by(desc(IntegrationConnection.updated_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_and_verify_connection(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: ConnectionCreateInput,
    ip_address: str | None = None,
) -> IntegrationConnection:
    connector = get_connector(payload.provider_key)
    meta = connector.metadata

    for req_field in meta.required_config_fields:
        if not str(payload.config.get(req_field) or "").strip():
            raise DomainValidationError(
                f"Provider '{meta.display_name}' requires config field '{req_field}'."
            )

    scopes = payload.scopes or list(meta.default_scopes)
    encrypted = encrypt_credentials(payload.credentials) if payload.credentials else ""
    hint = build_credential_hint(payload.credentials)

    conn = IntegrationConnection(
        organization_id=organization_id,
        provider_key=meta.provider_key,
        display_name=(payload.display_name or meta.display_name).strip(),
        auth_mode=meta.auth_mode,
        status="pending_oauth" if meta.auth_mode == "oauth2" and not payload.credentials else "pending_oauth",
        scopes_json=scopes,
        config_json=dict(payload.config),
        encrypted_credentials=encrypted,
        credential_hint=hint,
        created_by_user_id=actor_user_id,
    )
    session.add(conn)
    await session.flush()

    if payload.credentials:
        await verify_connection_live(
            session,
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            connection=conn,
            ip_address=ip_address,
        )
    else:
        await record_audit_event(
            session,
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action="integration.connection.initialized",
            resource_type="integration_connection",
            resource_id=conn.id,
            ip_address=ip_address,
            metadata={"provider": conn.provider_key, "auth_mode": conn.auth_mode},
        )
    return conn


async def verify_connection_live(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    connection: IntegrationConnection,
    ip_address: str | None = None,
) -> IntegrationConnection:
    connector = get_connector(connection.provider_key)
    creds = decrypt_credentials(connection.encrypted_credentials)
    started = time.perf_counter()

    try:
        async with httpx.AsyncClient(timeout=15.0) as http:
            result = await connector.verify_connection(
                http,
                credentials=creds,
                config=dict(connection.config_json),
            )
    except Exception as exc:  # noqa: BLE001
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        connection.status = "error"
        connection.last_error = str(exc)
        session.add(
            IntegrationLog(
                organization_id=organization_id,
                connection_id=connection.id,
                provider_key=connection.provider_key,
                operation="verify_connection",
                status="error",
                http_status=getattr(exc, "http_status", None),
                attempts=getattr(exc, "attempts", 1),
                duration_ms=elapsed_ms,
                request_summary=f"Verify {connection.provider_key}",
                error_message=str(exc),
            )
        )
        await session.flush()
        return connection

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    if result.verified:
        connection.status = "connected"
        connection.external_account_id = result.external_account_id
        connection.last_verified_at = datetime.now(UTC)
        connection.last_error = None
        log_status = "success"
    else:
        connection.status = "expired" if result.http_status == 401 else "error"
        connection.last_error = result.error or "Live verification failed."
        log_status = "error"

    session.add(
        IntegrationLog(
            organization_id=organization_id,
            connection_id=connection.id,
            provider_key=connection.provider_key,
            operation="verify_connection",
            status=log_status,
            http_status=result.http_status,
            attempts=1,
            duration_ms=elapsed_ms,
            request_summary=f"Verify {connection.provider_key}",
            error_message=connection.last_error,
        )
    )
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="integration.connection.verified" if result.verified else "integration.connection.verify_failed",
        resource_type="integration_connection",
        resource_id=connection.id,
        ip_address=ip_address,
        metadata={"provider": connection.provider_key, "status": connection.status},
    )
    return connection


async def begin_oauth_authorization(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    connection_id: str,
    payload: OAuthAuthorizeInput,
) -> OAuthAuthorizeOut:
    conn = await get_org_record_or_404(
        session,
        IntegrationConnection,
        organization_id=organization_id,
        record_id=connection_id,
        entity_name="Integration connection",
    )
    connector = get_connector(conn.provider_key)
    if connector.metadata.auth_mode != "oauth2":
        raise DomainValidationError(f"Provider '{conn.provider_key}' does not use OAuth2.")

    raw_state = secrets.token_urlsafe(32)
    scopes = payload.scopes or list(conn.scopes_json) or list(connector.metadata.default_scopes)
    expires_at = datetime.now(UTC) + timedelta(minutes=15)

    oauth_state = IntegrationOAuthState(
        organization_id=organization_id,
        connection_id=conn.id,
        provider_key=conn.provider_key,
        state_hash=_hash_state(raw_state),
        redirect_uri=payload.redirect_uri,
        requested_scopes_json=scopes,
        expires_at=expires_at,
        created_by_user_id=actor_user_id,
    )
    session.add(oauth_state)
    await session.flush()

    try:
        authorize_url = connector.build_authorize_url(
            state=raw_state,
            redirect_uri=payload.redirect_uri,
            scopes=scopes,
            config=dict(conn.config_json),
        )
    except ConnectorError as exc:
        raise DomainValidationError(str(exc)) from exc

    return OAuthAuthorizeOut(
        connection_id=conn.id,
        provider_key=conn.provider_key,
        authorize_url=authorize_url,
        state=raw_state,
        expires_at=expires_at,
    )


async def complete_oauth_callback(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    connection_id: str,
    payload: OAuthCallbackInput,
    ip_address: str | None = None,
) -> IntegrationConnection:
    conn = await get_org_record_or_404(
        session,
        IntegrationConnection,
        organization_id=organization_id,
        record_id=connection_id,
        entity_name="Integration connection",
    )
    state_row = (
        await session.execute(
            select(IntegrationOAuthState).where(
                IntegrationOAuthState.organization_id == organization_id,
                IntegrationOAuthState.connection_id == conn.id,
                IntegrationOAuthState.state_hash == _hash_state(payload.state),
            )
        )
    ).scalar_one_or_none()
    if state_row is None:
        raise AuthorizationError("Invalid OAuth state parameter.", code="invalid_oauth_state")
    if state_row.consumed_at is not None:
        raise ConflictError("OAuth state has already been consumed.")
    exp = state_row.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=UTC)
    if exp < datetime.now(UTC):
        raise AuthorizationError("OAuth state has expired.", code="expired_oauth_state")

    connector = get_connector(conn.provider_key)
    try:
        async with httpx.AsyncClient(timeout=15.0) as http:
            tokens = await connector.exchange_code(
                http,
                code=payload.code,
                redirect_uri=state_row.redirect_uri,
                config=dict(conn.config_json),
            )
    except ConnectorError as exc:
        conn.status = "error"
        conn.last_error = str(exc)
        session.add(
            IntegrationLog(
                organization_id=organization_id,
                connection_id=conn.id,
                provider_key=conn.provider_key,
                operation="oauth_callback",
                status="error",
                http_status=exc.http_status,
                attempts=exc.attempts,
                request_summary="OAuth code exchange",
                error_message=str(exc),
            )
        )
        await session.flush()
        raise DomainValidationError(str(exc)) from exc

    state_row.consumed_at = datetime.now(UTC)
    creds = {
        "access_token": tokens.access_token,
        "refresh_token": tokens.refresh_token,
    }
    conn.encrypted_credentials = encrypt_credentials(creds)
    conn.credential_hint = build_credential_hint(creds)
    if tokens.scopes:
        conn.scopes_json = tokens.scopes
    if tokens.expires_in:
        conn.token_expires_at = datetime.now(UTC) + timedelta(seconds=tokens.expires_in)
    if tokens.external_account_id:
        conn.external_account_id = tokens.external_account_id

    await verify_connection_live(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        connection=conn,
        ip_address=ip_address,
    )
    return conn


async def refresh_connection_tokens(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    connection_id: str,
    ip_address: str | None = None,
) -> IntegrationConnection:
    conn = await get_org_record_or_404(
        session,
        IntegrationConnection,
        organization_id=organization_id,
        record_id=connection_id,
        entity_name="Integration connection",
    )
    creds = decrypt_credentials(conn.encrypted_credentials)
    refresh_tok = str(creds.get("refresh_token") or "")
    if not refresh_tok:
        raise DomainValidationError("Connection does not store an OAuth refresh token.")

    connector = get_connector(conn.provider_key)
    try:
        async with httpx.AsyncClient(timeout=15.0) as http:
            refreshed = await connector.refresh_access_token(
                http,
                refresh_token=refresh_tok,
                config=dict(conn.config_json),
            )
    except ConnectorError as exc:
        conn.status = "expired"
        conn.last_error = str(exc)
        session.add(
            IntegrationLog(
                organization_id=organization_id,
                connection_id=conn.id,
                provider_key=conn.provider_key,
                operation="token_refresh",
                status="error",
                http_status=exc.http_status,
                attempts=exc.attempts,
                request_summary="OAuth token refresh",
                error_message=str(exc),
            )
        )
        await session.flush()
        raise DomainValidationError(str(exc)) from exc

    new_creds = {
        **creds,
        "access_token": refreshed.access_token,
        "refresh_token": refreshed.refresh_token or refresh_tok,
    }
    conn.encrypted_credentials = encrypt_credentials(new_creds)
    conn.credential_hint = build_credential_hint(new_creds)
    if refreshed.expires_in:
        conn.token_expires_at = datetime.now(UTC) + timedelta(seconds=refreshed.expires_in)

    await verify_connection_live(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        connection=conn,
        ip_address=ip_address,
    )
    return conn


async def execute_connection_action(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    connection_id: str,
    payload: ExecuteActionInput,
    ip_address: str | None = None,
) -> ExecuteActionOut:
    conn = await get_org_record_or_404(
        session,
        IntegrationConnection,
        organization_id=organization_id,
        record_id=connection_id,
        entity_name="Integration connection",
    )
    if conn.status != "connected":
        raise DomainValidationError(
            f"Connection is '{conn.status}'; verify or authorize before executing actions."
        )

    # Proactive refresh if token is expired or within 60s of expiry
    if conn.token_expires_at is not None:
        exp = conn.token_expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=UTC)
        if exp <= datetime.now(UTC) + timedelta(seconds=60):
            creds_check = decrypt_credentials(conn.encrypted_credentials)
            if creds_check.get("refresh_token"):
                conn = await refresh_connection_tokens(
                    session,
                    organization_id=organization_id,
                    actor_user_id=actor_user_id,
                    connection_id=conn.id,
                    ip_address=ip_address,
                )

    connector = get_connector(conn.provider_key)
    creds = decrypt_credentials(conn.encrypted_credentials)
    started = time.perf_counter()

    try:
        async with httpx.AsyncClient(timeout=20.0) as http:
            res = await connector.execute_action(
                http,
                action=payload.action,
                params=payload.params,
                credentials=creds,
                config=dict(conn.config_json),
            )
    except ConnectorError as exc:
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        if exc.http_status == 401 and creds.get("refresh_token"):
            conn = await refresh_connection_tokens(
                session,
                organization_id=organization_id,
                actor_user_id=actor_user_id,
                connection_id=conn.id,
                ip_address=ip_address,
            )
            creds = decrypt_credentials(conn.encrypted_credentials)
            async with httpx.AsyncClient(timeout=20.0) as http:
                res = await connector.execute_action(
                    http,
                    action=payload.action,
                    params=payload.params,
                    credentials=creds,
                    config=dict(conn.config_json),
                )
        else:
            conn.last_error = str(exc)
            if exc.http_status == 401:
                conn.status = "expired"
            session.add(
                IntegrationLog(
                    organization_id=organization_id,
                    connection_id=conn.id,
                    provider_key=conn.provider_key,
                    operation=payload.action,
                    status="error",
                    http_status=exc.http_status,
                    attempts=exc.attempts,
                    duration_ms=elapsed_ms,
                    request_summary=f"{conn.provider_key}.{payload.action}",
                    error_message=str(exc),
                )
            )
            await session.flush()
            raise DomainValidationError(str(exc)) from exc

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    conn.calls_count += 1
    conn.last_error = None
    session.add(
        IntegrationLog(
            organization_id=organization_id,
            connection_id=conn.id,
            provider_key=conn.provider_key,
            operation=payload.action,
            status="retried" if res.attempts > 1 else "success",
            http_status=res.http_status,
            attempts=res.attempts,
            duration_ms=elapsed_ms,
            request_summary=f"{conn.provider_key}.{payload.action}",
        )
    )
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="integration.action.executed",
        resource_type="integration_connection",
        resource_id=conn.id,
        ip_address=ip_address,
        metadata={"provider": conn.provider_key, "action": payload.action, "attempts": res.attempts},
    )
    return ExecuteActionOut(
        connection_id=conn.id,
        provider_key=conn.provider_key,
        action=payload.action,
        http_status=res.http_status,
        attempts=res.attempts,
        data=res.data,
    )


async def revoke_connection(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    connection_id: str,
    ip_address: str | None = None,
) -> IntegrationConnection:
    conn = await get_org_record_or_404(
        session,
        IntegrationConnection,
        organization_id=organization_id,
        record_id=connection_id,
        entity_name="Integration connection",
    )
    connector = get_connector(conn.provider_key)
    creds = decrypt_credentials(conn.encrypted_credentials)
    try:
        async with httpx.AsyncClient(timeout=10.0) as http:
            await connector.revoke_connection(
                http,
                credentials=creds,
                config=dict(conn.config_json),
            )
    except Exception:  # noqa: BLE001
        pass

    conn.encrypted_credentials = ""
    conn.credential_hint = ""
    conn.token_expires_at = None
    conn.status = "revoked"
    conn.last_error = "Revoked by administrator."
    session.add(
        IntegrationLog(
            organization_id=organization_id,
            connection_id=conn.id,
            provider_key=conn.provider_key,
            operation="revoke_connection",
            status="revoked",
            http_status=200,
            attempts=1,
            duration_ms=0,
            request_summary=f"Revoke {conn.provider_key}",
        )
    )
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="integration.connection.revoked",
        resource_type="integration_connection",
        resource_id=conn.id,
        ip_address=ip_address,
        metadata={"provider": conn.provider_key},
    )
    return conn


async def process_inbound_webhook(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    connection_id: str,
    delivery_id: str,
    event_type: str,
    headers: dict[str, str],
    raw_body: bytes,
    parsed_payload: dict[str, Any],
    ip_address: str | None = None,
) -> IntegrationWebhookEvent:
    conn = await get_org_record_or_404(
        session,
        IntegrationConnection,
        organization_id=organization_id,
        record_id=connection_id,
        entity_name="Integration connection",
    )
    if conn.status == "revoked":
        raise DomainValidationError("Cannot process webhooks for a revoked integration.")

    # Idempotency check on delivery_id
    existing = (
        await session.execute(
            select(IntegrationWebhookEvent).where(
                IntegrationWebhookEvent.organization_id == organization_id,
                IntegrationWebhookEvent.connection_id == conn.id,
                IntegrationWebhookEvent.delivery_id == delivery_id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    connector = get_connector(conn.provider_key)
    creds = decrypt_credentials(conn.encrypted_credentials)
    lower_headers = {k.lower(): v for k, v in headers.items()}

    sig_ok = connector.verify_webhook_signature(
        headers=lower_headers,
        raw_body=raw_body,
        credentials=creds,
        config=dict(conn.config_json),
    )
    if not sig_ok:
        session.add(
            IntegrationLog(
                organization_id=organization_id,
                connection_id=conn.id,
                provider_key=conn.provider_key,
                operation="inbound_webhook",
                status="error",
                http_status=403,
                attempts=1,
                request_summary=f"Webhook {event_type} ({delivery_id})",
                error_message="Webhook HMAC signature verification failed.",
            )
        )
        await session.commit()
        raise AuthorizationError(
            "Invalid integration webhook signature.",
            code="invalid_webhook_signature",
        )

    evt = IntegrationWebhookEvent(
        organization_id=organization_id,
        connection_id=conn.id,
        provider_key=conn.provider_key,
        delivery_id=delivery_id,
        event_type=event_type,
        signature_verified=True,
        status="processed",
        attempts=1,
        payload_json=parsed_payload,
        processed_at=datetime.now(UTC),
    )
    session.add(evt)
    conn.webhook_events_count += 1
    session.add(
        IntegrationLog(
            organization_id=organization_id,
            connection_id=conn.id,
            provider_key=conn.provider_key,
            operation="inbound_webhook",
            status="success",
            http_status=200,
            attempts=1,
            request_summary=f"Webhook {event_type} ({delivery_id})",
        )
    )
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="integration.webhook.processed",
        resource_type="integration_webhook_event",
        resource_id=evt.id,
        ip_address=ip_address,
        metadata={"provider": conn.provider_key, "event_type": event_type},
    )
    return evt


async def compute_usage_summary(
    session: AsyncSession,
    organization_id: str,
) -> IntegrationUsageSummaryOut:
    conns = await list_connections(session, organization_id)
    logs = list(
        (
            await session.execute(
                select(IntegrationLog).where(IntegrationLog.organization_id == organization_id)
            )
        )
        .scalars()
        .all()
    )
    return IntegrationUsageSummaryOut(
        organization_id=organization_id,
        total_connections=len(conns),
        connected_count=sum(1 for c in conns if c.status == "connected"),
        error_or_expired_count=sum(1 for c in conns if c.status in {"error", "expired"}),
        revoked_count=sum(1 for c in conns if c.status == "revoked"),
        total_api_calls=sum(c.calls_count for c in conns),
        total_webhook_events=sum(c.webhook_events_count for c in conns),
        recent_failures=sum(1 for lg in logs if lg.status == "error"),
    )
