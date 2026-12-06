from __future__ import annotations

import httpx

from app.core.config import Settings
from app.core.exceptions import DomainValidationError, ServiceUnavailableError


class SupabaseStorageClient:
    """Organization-scoped client for Supabase Storage signed URLs and object keys."""

    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.supabase_url.rstrip("/")
        self._service_key = settings.supabase_service_role_key
        self._bucket = settings.supabase_storage_bucket

    @staticmethod
    def organization_object_key(organization_id: str, object_path: str) -> str:
        clean_org = "".join(ch for ch in organization_id if ch.isalnum() or ch in ("-", "_"))
        clean_path = object_path.lstrip("/").replace("..", "")
        if not clean_org or not clean_path:
            raise DomainValidationError(
                "Both organization_id and object_path must be non-empty.",
            )
        return f"{clean_org}/{clean_path}"

    async def create_signed_url(
        self,
        organization_id: str,
        object_path: str,
        expires_in: int = 300,
    ) -> str:
        if not self._base_url or not self._service_key:
            raise ServiceUnavailableError(
                "Supabase Storage credentials are not configured.",
                code="storage_not_configured",
            )

        key = self.organization_object_key(organization_id, object_path)
        url = f"{self._base_url}/storage/v1/object/sign/{self._bucket}/{key}"
        headers = {
            "Authorization": f"Bearer {self._service_key}",
            "apikey": self._service_key,
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, json={"expiresIn": expires_in}, headers=headers)
            response.raise_for_status()
            data = response.json()
        signed_path = str(data["signedURL"])
        return f"{self._base_url}/storage/v1{signed_path}"
