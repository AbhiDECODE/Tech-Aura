from __future__ import annotations

import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime

request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)
user_id_ctx: ContextVar[str | None] = ContextVar("user_id", default=None)
organization_id_ctx: ContextVar[str | None] = ContextVar("organization_id", default=None)


class JsonFormatter(logging.Formatter):
    """Formats structured log records as single-line JSON with request & tenant context."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        req_id = getattr(record, "request_id", None) or request_id_ctx.get()
        if req_id is not None:
            payload["request_id"] = req_id

        usr_id = getattr(record, "user_id", None) or user_id_ctx.get()
        if usr_id is not None:
            payload["user_id"] = usr_id

        org_id = getattr(record, "organization_id", None) or organization_id_ctx.get()
        if org_id is not None:
            payload["organization_id"] = org_id

        for attr in ("method", "path", "status_code", "duration_ms"):
            val = getattr(record, attr, None)
            if val is not None:
                payload[attr] = val

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str)


def configure_logging(level: int = logging.INFO) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)
