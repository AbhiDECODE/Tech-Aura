from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ConnectorCatalogOut(BaseModel):
    provider_key: str
    display_name: str
    category: str
    auth_mode: str
    description: str
    default_scopes: list[str]
    required_config_fields: list[str]
    supported_actions: list[str]


class ConnectionCreateInput(BaseModel):
    provider_key: str = Field(min_length=2, max_length=64)
    display_name: str | None = Field(default=None, min_length=2, max_length=160)
    scopes: list[str] = Field(default_factory=list, max_length=32)
    config: dict[str, Any] = Field(default_factory=dict)
    credentials: dict[str, Any] = Field(default_factory=dict)


class ConnectionOut(BaseModel):
    id: str
    organization_id: str
    provider_key: str
    display_name: str
    auth_mode: str
    status: str
    scopes: list[str]
    config: dict[str, Any]
    has_credentials: bool
    credential_hint: str
    external_account_id: str | None
    token_expires_at: datetime | None
    last_verified_at: datetime | None
    last_error: str | None
    calls_count: int
    webhook_events_count: int
    created_at: datetime
    updated_at: datetime


class OAuthAuthorizeInput(BaseModel):
    redirect_uri: str = Field(min_length=8, max_length=400)
    scopes: list[str] = Field(default_factory=list, max_length=32)


class OAuthAuthorizeOut(BaseModel):
    connection_id: str
    provider_key: str
    authorize_url: str
    state: str
    expires_at: datetime


class OAuthCallbackInput(BaseModel):
    code: str = Field(min_length=2, max_length=2000)
    state: str = Field(min_length=8, max_length=256)


class ExecuteActionInput(BaseModel):
    action: str = Field(min_length=2, max_length=80)
    params: dict[str, Any] = Field(default_factory=dict)


class ExecuteActionOut(BaseModel):
    connection_id: str
    provider_key: str
    action: str
    http_status: int | None
    attempts: int
    data: dict[str, Any]


class IntegrationLogOut(BaseModel):
    id: str
    connection_id: str
    provider_key: str
    operation: str
    status: str
    http_status: int | None
    attempts: int
    duration_ms: int
    request_summary: str
    error_message: str | None
    created_at: datetime


class IntegrationWebhookEventOut(BaseModel):
    id: str
    connection_id: str
    provider_key: str
    delivery_id: str
    event_type: str
    signature_verified: bool
    status: str
    attempts: int
    payload: dict[str, Any]
    created_at: datetime


class IntegrationUsageSummaryOut(BaseModel):
    organization_id: str
    total_connections: int
    connected_count: int
    error_or_expired_count: int
    revoked_count: int
    total_api_calls: int
    total_webhook_events: int
    recent_failures: int
