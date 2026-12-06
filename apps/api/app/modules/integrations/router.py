from __future__ import annotations

import json
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.module_helpers import get_org_record_or_404
from app.core.security import OrganizationContext, require_permission
from app.modules.integrations.models import (
    IntegrationConnection,
    IntegrationLog,
    IntegrationWebhookEvent,
)
from app.modules.integrations.schemas import (
    ConnectionCreateInput,
    ConnectionOut,
    ConnectorCatalogOut,
    ExecuteActionInput,
    ExecuteActionOut,
    IntegrationLogOut,
    IntegrationUsageSummaryOut,
    IntegrationWebhookEventOut,
    OAuthAuthorizeInput,
    OAuthAuthorizeOut,
    OAuthCallbackInput,
)
from app.modules.integrations.service import (
    begin_oauth_authorization,
    complete_oauth_callback,
    compute_usage_summary,
    create_and_verify_connection,
    execute_connection_action,
    list_catalog,
    list_connections,
    process_inbound_webhook,
    refresh_connection_tokens,
    revoke_connection,
    to_connection_out,
    verify_connection_live,
)

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("/catalog", response_model=list[ConnectorCatalogOut])
async def get_connector_catalog(
    _context: Annotated[OrganizationContext, Depends(require_permission("integrations:read"))],
) -> list[ConnectorCatalogOut]:
    return list_catalog()


@router.get("/usage", response_model=IntegrationUsageSummaryOut)
async def get_integration_usage(
    context: Annotated[OrganizationContext, Depends(require_permission("integrations:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> IntegrationUsageSummaryOut:
    return await compute_usage_summary(session, context.organization_id)


@router.get("/connections", response_model=list[ConnectionOut])
async def list_connections_route(
    context: Annotated[OrganizationContext, Depends(require_permission("integrations:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ConnectionOut]:
    rows = await list_connections(session, context.organization_id)
    return [to_connection_out(r) for r in rows]


@router.post("/connections", response_model=ConnectionOut, status_code=status.HTTP_201_CREATED)
async def create_connection_route(
    payload: ConnectionCreateInput,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("integrations:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ConnectionOut:
    conn = await create_and_verify_connection(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return to_connection_out(conn)


@router.post("/connections/{connection_id}/oauth/authorize", response_model=OAuthAuthorizeOut)
async def oauth_authorize_route(
    connection_id: str,
    payload: OAuthAuthorizeInput,
    context: Annotated[OrganizationContext, Depends(require_permission("integrations:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> OAuthAuthorizeOut:
    out = await begin_oauth_authorization(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        connection_id=connection_id,
        payload=payload,
    )
    await session.commit()
    return out


@router.post("/connections/{connection_id}/oauth/callback", response_model=ConnectionOut)
async def oauth_callback_route(
    connection_id: str,
    payload: OAuthCallbackInput,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("integrations:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ConnectionOut:
    conn = await complete_oauth_callback(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        connection_id=connection_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return to_connection_out(conn)


@router.post("/connections/{connection_id}/verify", response_model=ConnectionOut)
async def verify_connection_route(
    connection_id: str,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("integrations:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ConnectionOut:
    conn = await get_org_record_or_404(
        session,
        IntegrationConnection,
        organization_id=context.organization_id,
        record_id=connection_id,
        entity_name="Integration connection",
    )
    conn = await verify_connection_live(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        connection=conn,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return to_connection_out(conn)


@router.post("/connections/{connection_id}/refresh", response_model=ConnectionOut)
async def refresh_connection_route(
    connection_id: str,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("integrations:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ConnectionOut:
    conn = await refresh_connection_tokens(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        connection_id=connection_id,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return to_connection_out(conn)


@router.post("/connections/{connection_id}/execute", response_model=ExecuteActionOut)
async def execute_action_route(
    connection_id: str,
    payload: ExecuteActionInput,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("integrations:execute"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ExecuteActionOut:
    out = await execute_connection_action(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        connection_id=connection_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return out


@router.post("/connections/{connection_id}/revoke", response_model=ConnectionOut)
async def revoke_connection_route(
    connection_id: str,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("integrations:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ConnectionOut:
    conn = await revoke_connection(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        connection_id=connection_id,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return to_connection_out(conn)


@router.post(
    "/connections/{connection_id}/webhooks/inbound",
    response_model=IntegrationWebhookEventOut,
)
async def inbound_webhook_route(
    connection_id: str,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("integrations:execute"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    x_delivery_id: Annotated[str, Header(alias="X-Delivery-Id")],
    x_event_type: Annotated[str, Header(alias="X-Event-Type")] = "webhook.event",
) -> IntegrationWebhookEventOut:
    raw_body = await request.body()
    try:
        parsed = json.loads(raw_body.decode("utf-8")) if raw_body else {}
        if not isinstance(parsed, dict):
            parsed = {"raw": parsed}
    except Exception:  # noqa: BLE001
        parsed = {}

    evt = await process_inbound_webhook(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        connection_id=connection_id,
        delivery_id=x_delivery_id,
        event_type=x_event_type,
        headers=dict(request.headers),
        raw_body=raw_body,
        parsed_payload=parsed,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return IntegrationWebhookEventOut(
        id=evt.id,
        connection_id=evt.connection_id,
        provider_key=evt.provider_key,
        delivery_id=evt.delivery_id,
        event_type=evt.event_type,
        signature_verified=evt.signature_verified,
        status=evt.status,
        attempts=evt.attempts,
        payload=dict(evt.payload_json),
        created_at=evt.created_at,
    )


@router.get("/logs", response_model=list[IntegrationLogOut])
async def list_integration_logs_route(
    context: Annotated[OrganizationContext, Depends(require_permission("integrations:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    connection_id: Annotated[str | None, Query()] = None,
) -> list[IntegrationLogOut]:
    stmt = select(IntegrationLog).where(IntegrationLog.organization_id == context.organization_id)
    if connection_id:
        stmt = stmt.where(IntegrationLog.connection_id == connection_id)
    stmt = stmt.order_by(desc(IntegrationLog.created_at)).limit(60)
    rows = list((await session.execute(stmt)).scalars().all())
    return [
        IntegrationLogOut(
            id=r.id,
            connection_id=r.connection_id,
            provider_key=r.provider_key,
            operation=r.operation,
            status=r.status,
            http_status=r.http_status,
            attempts=r.attempts,
            duration_ms=r.duration_ms,
            request_summary=r.request_summary,
            error_message=r.error_message,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.get("/webhooks/events", response_model=list[IntegrationWebhookEventOut])
async def list_webhook_events_route(
    context: Annotated[OrganizationContext, Depends(require_permission("integrations:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[IntegrationWebhookEventOut]:
    stmt = (
        select(IntegrationWebhookEvent)
        .where(IntegrationWebhookEvent.organization_id == context.organization_id)
        .order_by(desc(IntegrationWebhookEvent.created_at))
        .limit(50)
    )
    rows = list((await session.execute(stmt)).scalars().all())
    return [
        IntegrationWebhookEventOut(
            id=r.id,
            connection_id=r.connection_id,
            provider_key=r.provider_key,
            delivery_id=r.delivery_id,
            event_type=r.event_type,
            signature_verified=r.signature_verified,
            status=r.status,
            attempts=r.attempts,
            payload=dict(r.payload_json),
            created_at=r.created_at,
        )
        for r in rows
    ]
