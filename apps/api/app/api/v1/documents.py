from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db_session
from app.core.security import OrganizationContext, require_permission
from app.core.storage import SupabaseStorageClient
from app.domain.models import Document
from app.schemas.domain import DocumentCreateRequest, DocumentResponse
from app.services.audit_service import record_audit_event
from app.services.department_service import get_department_in_org

router = APIRouter(prefix="/documents", tags=["documents"])


def _to_doc_response(doc: Document) -> DocumentResponse:
    return DocumentResponse(
        id=doc.id,
        organization_id=doc.organization_id,
        uploaded_by_user_id=doc.uploaded_by_user_id,
        department_id=doc.department_id,
        file_name=doc.file_name,
        storage_key=doc.storage_key,
        content_type=doc.content_type,
        size_bytes=doc.size_bytes,
        created_at=doc.created_at,
    )


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    context: Annotated[OrganizationContext, Depends(require_permission("documents:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[DocumentResponse]:
    stmt = (
        select(Document)
        .where(Document.organization_id == context.organization_id)
        .order_by(desc(Document.created_at))
        .limit(100)
    )
    rows = list((await session.execute(stmt)).scalars().all())
    return [_to_doc_response(doc) for doc in rows]


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def register_document(
    payload: DocumentCreateRequest,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("documents:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> DocumentResponse:
    if payload.department_id is not None:
        await get_department_in_org(
            session,
            organization_id=context.organization_id,
            department_id=payload.department_id,
        )

    storage = SupabaseStorageClient(get_settings())
    storage.validate_upload_metadata(payload.file_name, payload.content_type)
    scoped_key = storage.organization_object_key(context.organization_id, payload.object_path)

    doc = Document(
        organization_id=context.organization_id,
        uploaded_by_user_id=context.user_id,
        department_id=payload.department_id,
        file_name=payload.file_name.strip(),
        storage_key=scoped_key,
        content_type=payload.content_type,
        size_bytes=payload.size_bytes,
    )
    session.add(doc)
    await session.flush()

    ip = request.client.host if request.client else None
    await record_audit_event(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        action="document.registered",
        resource_type="document",
        resource_id=doc.id,
        ip_address=ip,
        metadata={"storage_key": scoped_key, "department_id": payload.department_id},
    )
    await session.commit()
    return _to_doc_response(doc)
