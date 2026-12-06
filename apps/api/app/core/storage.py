from __future__ import annotations

from pathlib import PurePosixPath

import httpx

from app.core.config import Settings
from app.core.exceptions import DomainValidationError, ServiceUnavailableError

FORBIDDEN_UPLOAD_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".html",
        ".htm",
        ".svg",
        ".js",
        ".mjs",
        ".cjs",
        ".exe",
        ".dll",
        ".bat",
        ".cmd",
        ".ps1",
        ".sh",
        ".php",
        ".jsp",
        ".asp",
        ".aspx",
    }
)

ALLOWED_UPLOAD_CONTENT_TYPES: frozenset[str] = frozenset(
    {
        "application/pdf",
        "application/json",
        "application/octet-stream",
        "application/zip",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "text/plain",
        "text/csv",
        "image/png",
        "image/jpeg",
        "image/webp",
        "video/mp4",
    }
)


class SupabaseStorageClient:
    """Organization-scoped client for Supabase Storage signed URLs and safe object keys."""

    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.supabase_url.rstrip("/")
        self._service_key = settings.supabase_service_role_key
        self._bucket = settings.supabase_storage_bucket

    @staticmethod
    def validate_upload_metadata(file_name: str, content_type: str) -> None:
        clean_name = file_name.strip().lower()
        if "\x00" in clean_name or "/" in clean_name or "\\" in clean_name:
            raise DomainValidationError("Invalid filename characters.")
        suffix = PurePosixPath(clean_name).suffix
        if suffix in FORBIDDEN_UPLOAD_EXTENSIONS:
            raise DomainValidationError(
                f"File extension '{suffix}' is blocked by security policy."
            )
        normalized_mime = content_type.split(";")[0].strip().lower()
        if normalized_mime not in ALLOWED_UPLOAD_CONTENT_TYPES:
            raise DomainValidationError(
                f"Unsupported content type '{normalized_mime}' for tenant upload."
            )

    @staticmethod
    def organization_object_key(organization_id: str, object_path: str) -> str:
        clean_org = "".join(ch for ch in organization_id if ch.isalnum() or ch in ("-", "_"))
        if not clean_org or "\x00" in object_path or "\\" in object_path:
            raise DomainValidationError("Invalid organization or object path.")
        stripped = object_path.strip().lstrip("/")
        if not stripped or stripped.startswith("."):
            raise DomainValidationError("Object path cannot be empty or hidden.")
        parts = PurePosixPath(stripped).parts
        if not parts or any(part in {"", ".", ".."} for part in parts):
            raise DomainValidationError("Path traversal segments are forbidden in object_path.")
        leaf = parts[-1].lower()
        if PurePosixPath(leaf).suffix in FORBIDDEN_UPLOAD_EXTENSIONS:
            raise DomainValidationError("Target object extension is blocked by security policy.")
        return f"{clean_org}/{'/'.join(parts)}"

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
