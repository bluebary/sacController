"""T2-5: 감사 로그 API 통합 테스트"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.integration, pytest.mark.api]


@pytest.mark.asyncio
async def test_list_access_logs(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_access_log

    await make_access_log(db_session, action="login", result="success")
    await make_access_log(db_session, action="login", result="failure")
    await db_session.commit()

    resp = await admin_client.get("/api/audit/access-logs")
    assert resp.status_code == 200
    data = resp.json()
    assert "total" in data
    assert "items" in data
    assert data["total"] >= 2


@pytest.mark.asyncio
async def test_access_logs_filter_by_result(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_access_log

    await make_access_log(db_session, action="login", result="success")
    await make_access_log(db_session, action="login", result="failure")
    await db_session.commit()

    resp = await admin_client.get("/api/audit/access-logs?result=success")
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert all(item["result"] == "success" for item in items)


@pytest.mark.asyncio
async def test_access_logs_pagination(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_access_log

    for i in range(5):
        await make_access_log(db_session, action=f"action_{i}", result="success")
    await db_session.commit()

    resp = await admin_client.get("/api/audit/access-logs?limit=2&offset=0")
    assert resp.status_code == 200
    assert len(resp.json()["items"]) <= 2


@pytest.mark.asyncio
async def test_list_command_logs(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    import uuid
    from tests.factories import make_command_log, make_server, make_user

    user = await make_user(db_session)
    server = await make_server(db_session)
    await db_session.commit()

    await make_command_log(db_session, user_id=user.id, server_id=server.id, command="ls -la")
    await make_command_log(db_session, user_id=user.id, server_id=server.id, command="cat /etc/passwd")
    await db_session.commit()

    resp = await admin_client.get("/api/audit/command-logs")
    assert resp.status_code == 200
    assert resp.json()["total"] >= 2


@pytest.mark.asyncio
async def test_command_logs_filter_by_keyword(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_command_log, make_server, make_user

    user = await make_user(db_session)
    server = await make_server(db_session)
    await db_session.commit()

    await make_command_log(db_session, user_id=user.id, server_id=server.id, command="grep pattern file")
    await make_command_log(db_session, user_id=user.id, server_id=server.id, command="ls -la")
    await db_session.commit()

    resp = await admin_client.get("/api/audit/command-logs?keyword=grep")
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert all("grep" in item["command"] for item in items)


@pytest.mark.asyncio
async def test_access_logs_filter_by_action(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    from tests.factories import make_access_log

    await make_access_log(db_session, action="session_start", result="success")
    await make_access_log(db_session, action="login", result="success")
    await db_session.commit()

    resp = await admin_client.get("/api/audit/access-logs?action=session_start")
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert all(item["action"] == "session_start" for item in items)


@pytest.mark.asyncio
async def test_integrity_verify_empty_ok(admin_client: AsyncClient) -> None:
    resp = await admin_client.get("/api/audit/integrity/verify")
    assert resp.status_code == 200
    data = resp.json()
    assert "ok" in data
