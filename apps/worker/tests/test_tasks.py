import pytest

from worker.tasks.ai_tasks import execute_agent_job
from worker.tasks.system import system_heartbeat


@pytest.mark.asyncio
async def test_system_heartbeat() -> None:
    result = await system_heartbeat({})
    assert result == {"status": "alive"}


@pytest.mark.asyncio
async def test_execute_agent_job_with_mock_provider() -> None:
    result = await execute_agent_job(
        {},
        organization_id="org_xyz",
        prompt="Generate KPI brief",
    )
    assert result["provider"] == "mock"
    assert "org_xyz" in str(result["content"])
