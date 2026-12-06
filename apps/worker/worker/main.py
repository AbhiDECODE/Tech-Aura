from __future__ import annotations

import logging
from typing import Any

from arq import cron
from arq.connections import RedisSettings

from worker.config import get_worker_settings
from worker.tasks.ai_tasks import execute_agent_job
from worker.tasks.system import system_heartbeat
from worker.tasks.workflow_tasks import execute_workflow_job, scheduled_workflow_sweep

logging.basicConfig(level=logging.INFO)


async def startup(ctx: dict[str, Any]) -> None:
    ctx["service"] = "techaura-worker"


async def shutdown(_ctx: dict[str, Any]) -> None:
    pass


class WorkerSettings:
    functions = [system_heartbeat, execute_agent_job, execute_workflow_job]
    cron_jobs = [cron(scheduled_workflow_sweep, minute={0, 15, 30, 45})]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = RedisSettings.from_dsn(get_worker_settings().redis_url)
    max_jobs = 20
    job_timeout = 300
