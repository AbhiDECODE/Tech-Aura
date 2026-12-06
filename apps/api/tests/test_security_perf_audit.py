from __future__ import annotations

import asyncio

import pytest
from httpx import AsyncClient

from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_security_headers_upload_guards_csv_sanitization_and_metrics(
    client: AsyncClient,
) -> None:
    token = make_jwt(sub="aud_owner", email="audit@acme.dev", full_name="Audit Lead")
    headers = {"Authorization": f"Bearer {token}"}
    await client.post(
        "/api/v1/organizations",
        json={"name": "Audit Corp", "slug": "audit-corp"},
        headers=headers,
    )

    # 1. Verify security headers & health/metrics endpoints
    health_res = await client.get("/api/v1/health/metrics")
    assert health_res.status_code == 200
    assert health_res.headers["x-content-type-options"] == "nosniff"
    assert health_res.headers["x-frame-options"] == "DENY"
    assert health_res.headers["referrer-policy"] == "strict-origin-when-cross-origin"

    # 2. Path traversal bypass attempts ('....//' and backslash) must fail 422
    trav1 = await client.post(
        "/api/v1/documents",
        json={
            "file_name": "report.pdf",
            "object_path": "....//etc/passwd",
            "content_type": "application/pdf",
            "size_bytes": 1024,
        },
        headers=headers,
    )
    assert trav1.status_code == 422

    trav2 = await client.post(
        "/api/v1/documents",
        json={
            "file_name": "report.pdf",
            "object_path": "..\\secrets\\env",
            "content_type": "application/pdf",
            "size_bytes": 1024,
        },
        headers=headers,
    )
    assert trav2.status_code == 422

    # 3. Executable / Stored-XSS file types blocked
    xss_upload = await client.post(
        "/api/v1/documents",
        json={
            "file_name": "payload.svg",
            "object_path": "uploads/payload.svg",
            "content_type": "image/svg+xml",
            "size_bytes": 256,
        },
        headers=headers,
    )
    assert xss_upload.status_code == 422

    # Valid PDF upload succeeds cleanly
    ok_upload = await client.post(
        "/api/v1/documents",
        json={
            "file_name": "q4-audit.pdf",
            "object_path": "compliance/q4-audit.pdf",
            "content_type": "application/pdf",
            "size_bytes": 2048,
        },
        headers=headers,
    )
    assert ok_upload.status_code == 201

    # 4. CSV formula injection prevention on analytics export
    await client.post(
        "/api/v1/departments",
        json={"code": "FIN", "name": "=CMD|'/C calc'!A0"},
        headers=headers,
    )
    csv_res = await client.get("/api/v1/analytics/export", headers=headers)
    assert csv_res.status_code == 200
    assert "'=CMD|'/C calc'!A0" in csv_res.text


@pytest.mark.asyncio
async def test_concurrent_multi_tenant_workload_isolation(client: AsyncClient) -> None:
    headers_a = {"Authorization": f"Bearer {make_jwt(sub='conc_a', email='a@conc.dev')}"}
    headers_b = {"Authorization": f"Bearer {make_jwt(sub='conc_b', email='b@conc.dev')}"}
    org_a = (
        await client.post(
            "/api/v1/organizations",
            json={"name": "Conc A", "slug": "conc-a"},
            headers=headers_a,
        )
    ).json()
    org_b = (
        await client.post(
            "/api/v1/organizations",
            json={"name": "Conc B", "slug": "conc-b"},
            headers=headers_b,
        )
    ).json()

    # Concurrent department & deal creation across both tenants
    async def create_dept_and_kpi(hdrs: dict[str, str], idx: int) -> tuple[str, int]:
        await client.post(
            "/api/v1/departments",
            json={"code": f"D{idx}", "name": f"Dept {idx}"},
            headers=hdrs,
        )
        kpi = await client.get("/api/v1/analytics/kpis", headers=hdrs)
        return kpi.json()["organization_id"], kpi.status_code

    results = await asyncio.gather(
        *[create_dept_and_kpi(headers_a, i) for i in range(4)],
        *[create_dept_and_kpi(headers_b, i) for i in range(4)],
    )
    for org_id, status_code in results[:4]:
        assert status_code == 200 and org_id == org_a["id"]
    for org_id, status_code in results[4:]:
        assert status_code == 200 and org_id == org_b["id"]
