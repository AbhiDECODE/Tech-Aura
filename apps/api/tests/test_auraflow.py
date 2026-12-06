from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from httpx import AsyncClient

from tests.conftest import make_jwt


async def _setup_org(
    client: AsyncClient,
    *,
    sub: str,
    email: str,
    name: str,
    slug: str,
) -> dict[str, str]:
    token = make_jwt(sub=sub, email=email, full_name=name)
    headers = {"Authorization": f"Bearer {token}"}
    await client.post(
        "/api/v1/organizations",
        json={"name": name, "slug": slug},
        headers=headers,
    )
    return headers


@pytest.mark.asyncio
async def test_demo_workflow_end_to_end_branching_and_human_approval_resume(
    client: AsyncClient,
) -> None:
    owner_headers = await _setup_org(
        client,
        sub="af_owner",
        email="af-owner@acme.dev",
        name="AuraFlow Corp",
        slug="auraflow-corp",
    )

    emp_token = make_jwt(sub="af_emp", email="af-emp@acme.dev", full_name="Emp User")
    emp_headers = {"Authorization": f"Bearer {emp_token}"}
    await client.post("/api/v1/users/sync", json={}, headers=emp_headers)
    roles = (await client.get("/api/v1/roles", headers=owner_headers)).json()
    emp_role = next(r for r in roles if r["slug"] == "employee")
    await client.post(
        "/api/v1/memberships",
        json={"user_email": "af-emp@acme.dev", "role_id": emp_role["id"]},
        headers=owner_headers,
    )

    # Seed flagship end-to-end demo workflow
    seed_res = await client.post("/api/v1/workflows/seed-demo", headers=owner_headers)
    assert seed_res.status_code == 201
    wf = seed_res.json()
    assert len(wf["active_version"]["nodes"]) == 8

    # High-value run ($8,500 >= $5,000) -> branches TRUE -> Finance AI -> pauses at Human Approval
    run_high = await client.post(
        f"/api/v1/workflows/{wf['id']}/trigger",
        json={
            "idempotency_key": "demo-high-001",
            "payload": {"requester": "Ava Chen", "amount": 8500},
        },
        headers=owner_headers,
    )
    assert run_high.status_code == 200
    exe = run_high.json()
    assert exe["status"] == "awaiting_approval"
    step_types = [s["node_type"] for s in exe["step_logs"]]
    assert step_types == [
        "manual_trigger",
        "data_transformation",
        "conditional_branch",
        "ai_agent",
        "human_approval",
    ]

    # Idempotency check: repeating trigger with same key returns same execution ID
    replay_idem = await client.post(
        f"/api/v1/workflows/{wf['id']}/trigger",
        json={
            "idempotency_key": "demo-high-001",
            "payload": {"requester": "Ava Chen", "amount": 8500},
        },
        headers=owner_headers,
    )
    assert replay_idem.json()["id"] == exe["id"]

    approvals = (await client.get("/api/v1/workflows/approvals", headers=owner_headers)).json()
    assert len(approvals) == 1
    apr_id = approvals[0]["id"]

    # Employee without workflows:approve cannot approve
    assert (
        await client.post(
            f"/api/v1/workflows/approvals/{apr_id}/decide",
            json={"decision": "approved"},
            headers=emp_headers,
        )
    ).status_code == 403

    # Owner approves -> workflow resumes through Email Action & End Workflow to COMPLETED
    resumed = (
        await client.post(
            f"/api/v1/workflows/approvals/{apr_id}/decide",
            json={"decision": "approved", "note": "Budget verified."},
            headers=owner_headers,
        )
    ).json()
    assert resumed["status"] == "completed"
    resumed_types = [s["node_type"] for s in resumed["step_logs"]]
    assert "email_action" in resumed_types
    assert "end_workflow" in resumed_types

    # Low-value run ($1,200 < $5,000) -> branches FALSE -> auto-notification -> COMPLETED immediately
    run_low = (
        await client.post(
            f"/api/v1/workflows/{wf['id']}/trigger",
            json={
                "idempotency_key": "demo-low-002",
                "payload": {"requester": "Liam Patel", "amount": 1200},
            },
            headers=owner_headers,
        )
    ).json()
    assert run_low["status"] == "completed"
    assert [s["node_type"] for s in run_low["step_logs"]] == [
        "manual_trigger",
        "data_transformation",
        "conditional_branch",
        "notification",
        "end_workflow",
    ]


@pytest.mark.asyncio
async def test_validation_security_versioning_activation_and_cancellation(
    client: AsyncClient,
) -> None:
    headers = await _setup_org(
        client,
        sub="val_owner",
        email="val@acme.dev",
        name="Validator Corp",
        slug="validator-corp",
    )

    # Reject arbitrary user-supplied code in data transformation or config
    code_res = await client.post(
        "/api/v1/workflows",
        json={
            "name": "Unsafe Code Attempt",
            "slug": "unsafe-code",
            "nodes": [
                {"id": "t1", "type": "manual_trigger", "label": "Start"},
                {
                    "id": "x1",
                    "type": "data_transformation",
                    "label": "Hack",
                    "config": {"code": "__import__('os').system('id')"},
                },
            ],
            "edges": [{"id": "e1", "source": "t1", "target": "x1"}],
        },
        headers=headers,
    )
    assert code_res.status_code == 422

    # Reject cycle in DAG
    cycle_res = await client.post(
        "/api/v1/workflows",
        json={
            "name": "Cycle Flow",
            "slug": "cycle-flow",
            "nodes": [
                {"id": "t1", "type": "manual_trigger", "label": "Start"},
                {"id": "d1", "type": "delay", "label": "Wait 1", "config": {"delay_seconds": 0}},
                {"id": "d2", "type": "delay", "label": "Wait 2", "config": {"delay_seconds": 0}},
            ],
            "edges": [
                {"id": "e1", "source": "t1", "target": "d1"},
                {"id": "e2", "source": "d1", "target": "d2"},
                {"id": "e3", "source": "d2", "target": "d1"},
            ],
        },
        headers=headers,
    )
    assert cycle_res.status_code == 422

    # Reject SSRF private metadata URL
    ssrf_res = await client.post(
        "/api/v1/workflows",
        json={
            "name": "SSRF Flow",
            "slug": "ssrf-flow",
            "nodes": [
                {"id": "t1", "type": "manual_trigger", "label": "Start"},
                {
                    "id": "a1",
                    "type": "api_request",
                    "label": "Metadata",
                    "config": {"url": "http://169.254.169.254/latest/meta-data"},
                },
            ],
            "edges": [{"id": "e1", "source": "t1", "target": "a1"}],
        },
        headers=headers,
    )
    assert ssrf_res.status_code == 422

    # Valid workflow creation -> save v2 -> pause -> cancel paused approval run
    wf = (
        await client.post(
            "/api/v1/workflows",
            json={
                "name": "Approval Flow",
                "slug": "approval-flow",
                "nodes": [
                    {"id": "t1", "type": "manual_trigger", "label": "Start"},
                    {"id": "h1", "type": "human_approval", "label": "Gate"},
                    {"id": "end1", "type": "end_workflow", "label": "Done"},
                ],
                "edges": [
                    {"id": "e1", "source": "t1", "target": "h1"},
                    {"id": "e2", "source": "h1", "target": "end1"},
                ],
            },
            headers=headers,
        )
    ).json()
    assert wf["latest_version_number"] == 1

    v2 = (
        await client.put(
            f"/api/v1/workflows/{wf['id']}/versions",
            json={
                "nodes": [
                    {"id": "t1", "type": "manual_trigger", "label": "Start"},
                    {"id": "d1", "type": "delay", "label": "Quick Pause", "config": {"delay_seconds": 0}},
                    {"id": "h1", "type": "human_approval", "label": "Gate"},
                    {"id": "end1", "type": "end_workflow", "label": "Done"},
                ],
                "edges": [
                    {"id": "e1", "source": "t1", "target": "d1"},
                    {"id": "e2", "source": "d1", "target": "h1"},
                    {"id": "e3", "source": "h1", "target": "end1"},
                ],
            },
            headers=headers,
        )
    ).json()
    assert v2["latest_version_number"] == 2

    versions = (await client.get(f"/api/v1/workflows/{wf['id']}/versions", headers=headers)).json()
    assert [v["version_number"] for v in versions] == [2, 1]

    paused_exe = (
        await client.post(f"/api/v1/workflows/{wf['id']}/trigger", json={}, headers=headers)
    ).json()
    assert paused_exe["status"] == "awaiting_approval"

    cancelled = (
        await client.post(
            f"/api/v1/workflows/executions/{paused_exe['id']}/cancel",
            headers=headers,
        )
    ).json()
    assert cancelled["status"] == "cancelled"

    # Deactivate prevents further triggers
    await client.patch(f"/api/v1/workflows/{wf['id']}/activation?is_active=false", headers=headers)
    blocked = await client.post(f"/api/v1/workflows/{wf['id']}/trigger", json={}, headers=headers)
    assert blocked.status_code == 422


@pytest.mark.asyncio
async def test_webhook_schedule_dbevent_dlq_replay_quota_and_tenant_isolation(
    client: AsyncClient,
) -> None:
    alpha = await _setup_org(
        client,
        sub="dlq_alpha",
        email="alpha@dlq.dev",
        name="Alpha Flow",
        slug="alpha-flow",
    )
    beta = await _setup_org(
        client,
        sub="dlq_beta",
        email="beta@dlq.dev",
        name="Beta Flow",
        slug="beta-flow",
    )

    # Webhook trigger workflow + invalid vs valid token check
    wh_wf = (
        await client.post(
            "/api/v1/workflows",
            json={
                "name": "Webhook Listener",
                "slug": "webhook-listener",
                "nodes": [
                    {"id": "w1", "type": "webhook_trigger", "label": "Inbound Hook"},
                    {"id": "end1", "type": "end_workflow", "label": "Done"},
                ],
                "edges": [{"id": "e1", "source": "w1", "target": "end1"}],
            },
            headers=alpha,
        )
    ).json()
    token = wh_wf["webhook_token"]
    assert token.startswith("whsec_")

    bad_wh = await client.post(
        f"/api/v1/workflows/{wh_wf['id']}/webhook",
        json={"event": "ping"},
        headers={**alpha, "X-AuraFlow-Token": "wrong-token"},
    )
    assert bad_wh.status_code == 403

    good_wh = await client.post(
        f"/api/v1/workflows/{wh_wf['id']}/webhook",
        json={"event": "ping"},
        headers={**alpha, "X-AuraFlow-Token": token},
    )
    assert good_wh.status_code == 200
    assert good_wh.json()["status"] == "completed"

    # Database event + Schedule trigger workflows
    await client.post(
        "/api/v1/workflows",
        json={
            "name": "Invoice DB Hook",
            "slug": "invoice-db-hook",
            "nodes": [
                {
                    "id": "db1",
                    "type": "database_event_trigger",
                    "label": "Invoice Event",
                    "config": {"event_name": "finance.invoice.created"},
                },
                {"id": "n1", "type": "notification", "label": "Notify"},
                {"id": "e_end", "type": "end_workflow", "label": "Done"},
            ],
            "edges": [
                {"id": "e1", "source": "db1", "target": "n1"},
                {"id": "e2", "source": "n1", "target": "e_end"},
            ],
        },
        headers=alpha,
    )
    db_runs = (
        await client.post(
            "/api/v1/workflows/events/database",
            json={"event_name": "finance.invoice.created", "payload": {"amount": 4200}},
            headers=alpha,
        )
    ).json()
    assert len(db_runs) == 1 and db_runs[0]["status"] == "completed"

    # API Request failure -> retries + Dead-Letter Queue + Replay
    api_wf = (
        await client.post(
            "/api/v1/workflows",
            json={
                "name": "External API Sync",
                "slug": "external-api-sync",
                "settings": {"max_attempts": 2, "backoff_base_seconds": 0.01, "timeout_seconds": 5},
                "nodes": [
                    {"id": "t1", "type": "manual_trigger", "label": "Start"},
                    {
                        "id": "req1",
                        "type": "api_request",
                        "label": "Call CRM Webhook",
                        "config": {"method": "POST", "url": "https://hooks.example.com/crm"},
                    },
                    {"id": "end1", "type": "end_workflow", "label": "Done"},
                ],
                "edges": [
                    {"id": "e1", "source": "t1", "target": "req1"},
                    {"id": "e2", "source": "req1", "target": "end1"},
                ],
            },
            headers=alpha,
        )
    ).json()

    with patch("app.modules.workflows.engine.httpx.AsyncClient.request") as mock_req:
        mock_req.side_effect = httpx.ConnectError("Upstream timeout")
        failed_run = (
            await client.post(f"/api/v1/workflows/{api_wf['id']}/trigger", json={}, headers=alpha)
        ).json()
    assert failed_run["status"] == "dead_letter"
    assert failed_run["attempt"] == 2

    dlqs = (await client.get("/api/v1/workflows/dead-letters", headers=alpha)).json()
    assert len(dlqs) == 1
    dlq_id = dlqs[0]["id"]

    # Replay succeeds when external API recovers
    ok_resp = MagicMock()
    ok_resp.status_code = 200
    ok_resp.text = '{"ok":true}'
    ok_resp.raise_for_status = MagicMock()
    with patch("app.modules.workflows.engine.httpx.AsyncClient.request", new=AsyncMock(return_value=ok_resp)):
        replayed = (
            await client.post(
                f"/api/v1/workflows/dead-letters/{dlq_id}/replay",
                headers=alpha,
            )
        ).json()
    assert replayed["status"] == "completed"

    # Cross-org isolation: Beta sees 0 workflows or DLQs
    assert (await client.get("/api/v1/workflows", headers=beta)).json() == []
    assert (await client.get("/api/v1/workflows/dead-letters", headers=beta)).json() == []

    # Per-organization usage quota enforcement
    quota_res = await client.put(
        "/api/v1/workflows/quota",
        json={"max_workflows": 10, "max_monthly_executions": 4},
        headers=alpha,
    )
    assert quota_res.status_code == 200
    # Already executed 4 runs in Alpha above (good_wh, db_runs, failed_run, replayed) -> next returns 429
    over_quota = await client.post(
        f"/api/v1/workflows/{wh_wf['id']}/webhook",
        json={"event": "quota_check"},
        headers={**alpha, "X-AuraFlow-Token": token},
    )
    assert over_quota.status_code == 429
