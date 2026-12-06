from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger("techaura.worker.system")


async def system_heartbeat(_ctx: dict[str, Any]) -> dict[str, str]:
    logger.info("Worker heartbeat tick")
    return {"status": "alive"}
