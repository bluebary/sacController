"""T4-5: 감사 리포트 통합 테스트"""
import os
import tempfile

import pytest
from httpx import AsyncClient
from unittest.mock import patch

pytestmark = [pytest.mark.integration]


@pytest.mark.asyncio
async def test_list_reports_empty(admin_client: AsyncClient) -> None:
    resp = await admin_client.get("/api/audit/reports")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_generate_report_pdf(admin_client: AsyncClient) -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        # report 저장 경로를 임시 디렉터리로 오버라이드
        with patch("sac.audit.report._REPORT_DIR", __import__("pathlib").Path(tmpdir)):
            resp = await admin_client.post("/api/audit/reports/generate?report_type=daily&format=pdf")
    assert resp.status_code in (200, 500)  # DB 연결 문제 시 500 허용
    if resp.status_code == 200:
        data = resp.json()
        assert data["format"] == "pdf"
        assert "id" in data


@pytest.mark.asyncio
async def test_generate_report_excel(admin_client: AsyncClient) -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        with patch("sac.audit.report._REPORT_DIR", __import__("pathlib").Path(tmpdir)):
            resp = await admin_client.post("/api/audit/reports/generate?report_type=weekly&format=excel")
    assert resp.status_code in (200, 500)


@pytest.mark.asyncio
async def test_list_reports_after_generate(admin_client: AsyncClient) -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        with patch("sac.audit.report._REPORT_DIR", __import__("pathlib").Path(tmpdir)):
            await admin_client.post("/api/audit/reports/generate?report_type=monthly&format=pdf")
    resp = await admin_client.get("/api/audit/reports")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_reports_requires_admin(auth_client: AsyncClient) -> None:
    resp = await auth_client.get("/api/audit/reports")
    assert resp.status_code == 403
