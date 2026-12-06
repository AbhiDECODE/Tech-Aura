from __future__ import annotations

import base64
import hashlib
import json
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings
from app.core.exceptions import ServiceUnavailableError


def _get_fernet() -> Fernet:
    settings = get_settings()
    raw_key = settings.integrations_encryption_key.strip()
    if raw_key:
        try:
            return Fernet(raw_key.encode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            raise ServiceUnavailableError(
                "Invalid INTEGRATIONS_ENCRYPTION_KEY format.",
                code="integration_vault_misconfigured",
            ) from exc

    if settings.environment in {"staging", "production"}:
        raise ServiceUnavailableError(
            "INTEGRATIONS_ENCRYPTION_KEY must be configured in staging/production.",
            code="integration_vault_unconfigured",
        )

    # Scoped symmetric key derivation for local dev/test only
    seed = settings.supabase_jwt_secret or "techaura-local-dev-vault-seed"
    digest = hashlib.sha256(f"techaura-integrations:{seed}".encode("utf-8")).digest()
    fernet_key = base64.urlsafe_b64encode(digest)
    return Fernet(fernet_key)


def encrypt_credentials(credentials: dict[str, Any]) -> str:
    if not credentials:
        return ""
    serialized = json.dumps(credentials, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return _get_fernet().encrypt(serialized).decode("utf-8")


def decrypt_credentials(ciphertext: str | None) -> dict[str, Any]:
    if not ciphertext:
        return {}
    try:
        plaintext = _get_fernet().decrypt(ciphertext.encode("utf-8"))
        loaded = json.loads(plaintext.decode("utf-8"))
        return loaded if isinstance(loaded, dict) else {}
    except InvalidToken as exc:
        raise ServiceUnavailableError(
            "Unable to decrypt integration credentials.",
            code="integration_vault_decrypt_failed",
        ) from exc


def build_credential_hint(credentials: dict[str, Any]) -> str:
    for key in ("access_token", "api_key", "key_id", "bot_token", "webhook_secret"):
        val = credentials.get(key)
        if isinstance(val, str) and len(val) >= 4:
            return f"****{val[-4:]}"
    return "configured" if credentials else ""
