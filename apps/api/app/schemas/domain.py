from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class ErrorBody(BaseModel):
    code: str
    message: str
    request_id: str | None = None
    details: object | None = None


class ErrorEnvelope(BaseModel):
    error: ErrorBody


class UserResponse(BaseModel):
    id: str
    supabase_user_id: str
    email: str
    full_name: str
    is_active: bool
    created_at: datetime


class UserSyncRequest(BaseModel):
    full_name: str | None = Field(default=None, max_length=160)


class UserProfileUpdateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)


class OrganizationCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9][a-z0-9-]*[a-z0-9]$")
    plan: Literal["starter", "growth", "enterprise"] = "starter"
    region: Literal["us-east", "eu-central", "ap-south"] = "us-east"


class OrganizationUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    plan: Literal["starter", "growth", "enterprise"] | None = None
    region: Literal["us-east", "eu-central", "ap-south"] | None = None


class OrganizationResponse(BaseModel):
    id: str
    slug: str
    name: str
    plan: str
    region: str
    status: str
    created_at: datetime


class OrganizationSummaryItem(BaseModel):
    organization: OrganizationResponse
    role_slug: str
    role_name: str


class OrganizationContextResponse(BaseModel):
    organization_id: str
    organization_slug: str
    user_id: str
    email: str
    role_id: str
    role_slug: str
    department_id: str | None
    permissions: list[str]


class PermissionResponse(BaseModel):
    code: str
    module: str
    description: str


class RoleCreateRequest(BaseModel):
    slug: str = Field(min_length=2, max_length=64, pattern=r"^[a-z][a-z0-9_]*$")
    name: str = Field(min_length=2, max_length=80)
    description: str = Field(default="", max_length=240)
    permission_codes: list[str] = Field(min_length=1)


class RolePermissionsUpdateRequest(BaseModel):
    permission_codes: list[str] = Field(min_length=1)


class RoleResponse(BaseModel):
    id: str
    organization_id: str
    slug: str
    name: str
    description: str
    is_system: bool
    permissions: list[str]


class DepartmentCreateRequest(BaseModel):
    code: str = Field(min_length=2, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=280)
    parent_department_id: str | None = None


class DepartmentUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=280)
    parent_department_id: str | None = None


class DepartmentResponse(BaseModel):
    id: str
    organization_id: str
    code: str
    name: str
    description: str
    parent_department_id: str | None
    created_at: datetime


class MembershipCreateRequest(BaseModel):
    user_email: EmailStr
    role_id: str = Field(min_length=1, max_length=36)
    department_id: str | None = Field(default=None, max_length=36)


class MembershipUpdateRequest(BaseModel):
    role_id: str | None = Field(default=None, max_length=36)
    department_id: str | None = Field(default=None, max_length=36)
    clear_department: bool = False
    status: Literal["active", "suspended"] | None = None


class MembershipResponse(BaseModel):
    id: str
    organization_id: str
    user_id: str
    user_email: str
    user_full_name: str
    role_id: str
    role_slug: str
    role_name: str
    department_id: str | None
    department_name: str | None
    status: str


class AuditLogResponse(BaseModel):
    id: str
    organization_id: str
    actor_user_id: str
    action: str
    resource_type: str
    resource_id: str | None
    request_id: str | None
    ip_address: str | None
    metadata_json: dict[str, object]
    created_at: datetime


class DocumentCreateRequest(BaseModel):
    file_name: str = Field(min_length=3, max_length=255)
    object_path: str = Field(min_length=3, max_length=300)
    content_type: str = Field(default="application/octet-stream", max_length=120)
    size_bytes: int = Field(default=0, ge=0, le=524_288_000)
    department_id: str | None = None


class DocumentResponse(BaseModel):
    id: str
    organization_id: str
    uploaded_by_user_id: str
    department_id: str | None
    file_name: str
    storage_key: str
    content_type: str
    size_bytes: int
    created_at: datetime


class JobEnqueueRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)
    provider: Literal["mock", "openai", "anthropic", "gemini"] = "mock"
    model: str | None = Field(default=None, max_length=120)


class AgentRunResponse(BaseModel):
    id: str
    organization_id: str
    requested_by_user_id: str
    provider: str
    model: str
    status: str
    job_id: str | None
    prompt_summary: str
    result_summary: str | None
    created_at: datetime
