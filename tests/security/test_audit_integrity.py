"""T5: 감사 로그 무결성 보안 테스트

PostgreSQL 트리거(append-only) 동작을 검증한다.
트리거는 SAVEPOINT 롤백 컨텍스트 안에서도 올바르게 동작한다.
"""
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.security]


@pytest.mark.asyncio
async def test_access_log_update_blocked_by_trigger(db_session: AsyncSession) -> None:
    """PostgreSQL 트리거가 access_logs UPDATE를 차단하는지 확인."""
    from sac.audit.models import AccessLog

    log = AccessLog(action="login", result="success", ip_address="127.0.0.1")
    db_session.add(log)
    await db_session.flush()  # INSERT (트리거 없음)

    # UPDATE 시도 → 트리거가 RAISE EXCEPTION
    with pytest.raises(Exception, match="(?i)(append-only|prohibited|trigger|prevent)"):
        await db_session.execute(
            text("UPDATE access_logs SET result = 'tampered' WHERE id = :id"),
            {"id": str(log.id)},
        )
        await db_session.flush()


@pytest.mark.asyncio
async def test_access_log_delete_blocked_by_trigger(db_session: AsyncSession) -> None:
    """PostgreSQL 트리거가 access_logs DELETE를 차단하는지 확인."""
    from sac.audit.models import AccessLog

    log = AccessLog(action="login", result="success", ip_address="127.0.0.1")
    db_session.add(log)
    await db_session.flush()

    with pytest.raises(Exception, match="(?i)(append-only|prohibited|trigger|prevent)"):
        await db_session.execute(
            text("DELETE FROM access_logs WHERE id = :id"),
            {"id": str(log.id)},
        )
        await db_session.flush()


@pytest.mark.asyncio
async def test_command_log_update_blocked_by_trigger(db_session: AsyncSession) -> None:
    """PostgreSQL 트리거가 command_logs UPDATE를 차단하는지 확인."""
    import uuid as _uuid
    from tests.factories import make_server, make_user
    from sac.audit.models import CommandLog

    user = await make_user(db_session)
    server = await make_server(db_session)
    await db_session.flush()

    log = CommandLog(
        session_id=str(_uuid.uuid4()),
        user_id=user.id,
        server_id=server.id,
        command="ls -la",
    )
    db_session.add(log)
    await db_session.flush()

    with pytest.raises(Exception, match="(?i)(append-only|prohibited|trigger|prevent)"):
        await db_session.execute(
            text("UPDATE command_logs SET command = 'tampered' WHERE id = :id"),
            {"id": str(log.id)},
        )
        await db_session.flush()


def test_chain_hash_tampering_detected_unit() -> None:
    """로그 해시 변조가 탐지되는지 단위 테스트 (DB 불필요).

    _compute_hash는 이전 해시를 체인에 포함하므로 변조 시
    이후 엔트리의 expected 해시와 불일치가 발생한다.
    """
    from datetime import datetime, timezone
    from sac.audit.integrity import _compute_hash
    from sac.audit.models import AccessLog

    now = datetime.now(timezone.utc)

    # 정상 체인 생성
    log1 = AccessLog(action="login", result="success", timestamp=now, user_id=None, server_id=None)
    log1.id = __import__("uuid").uuid4()
    hash1 = _compute_hash(log1, "0" * 64)

    log2 = AccessLog(action="session_start", result="success", timestamp=now, user_id=None, server_id=None)
    log2.id = __import__("uuid").uuid4()
    hash2_correct = _compute_hash(log2, hash1)

    # log1 해시를 변조했을 때 log2의 expected가 달라짐
    tampered_hash1 = "deadbeef" * 8  # 64자
    hash2_tampered = _compute_hash(log2, tampered_hash1)

    assert hash2_correct != hash2_tampered  # 변조가 체인 불일치를 만듦
