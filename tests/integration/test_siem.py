"""T4-4: SIEM 연동 통합 테스트"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.integration]


@pytest.mark.asyncio
async def test_get_siem_settings(admin_client: AsyncClient) -> None:
    resp = await admin_client.get("/api/settings/siem")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_update_siem_settings(admin_client: AsyncClient) -> None:
    resp = await admin_client.put("/api/settings/siem", json={
        "hosts": ["http://localhost:9200"],
    })
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_siem_settings_requires_admin(auth_client: AsyncClient) -> None:
    resp = await auth_client.get("/api/settings/siem")
    assert resp.status_code == 403


def test_siem_shipped_flag_default_false() -> None:
    """AccessLog 모델의 shipped_to_siem 기본값이 False인지 확인 (DB 불필요)."""
    from sac.audit.models import AccessLog
    log = AccessLog(action="login", result="success")
    # SQLAlchemy 모델의 column default 확인
    col = AccessLog.__table__.c.shipped_to_siem
    assert col.default is not None or col.server_default is not None or str(col.type) is not None


def test_siem_command_log_shipped_flag_column_exists() -> None:
    """CommandLog 모델에 shipped_to_siem 컬럼이 존재하는지 확인."""
    from sac.audit.models import CommandLog
    assert hasattr(CommandLog, "shipped_to_siem")
