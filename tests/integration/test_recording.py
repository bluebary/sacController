"""T3-1: 세션 녹화 통합 테스트"""
import json
import tempfile
import uuid
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from sac.audit.models import RecordingFile

pytestmark = [pytest.mark.integration]


@pytest.mark.asyncio
async def test_recording_file_saved_to_db(db_session: AsyncSession) -> None:
    session_id = str(uuid.uuid4())
    with tempfile.TemporaryDirectory() as tmpdir:
        file_path = str(Path(tmpdir) / f"{session_id}.cast")
        Path(file_path).write_text('{"version": 2, "width": 80, "height": 24}\n')

        rec = RecordingFile(
            session_id=session_id,
            file_path=file_path,
            file_size=Path(file_path).stat().st_size,
        )
        db_session.add(rec)
        await db_session.commit()
        await db_session.refresh(rec)

    assert rec.id is not None
    assert rec.session_id == session_id


@pytest.mark.asyncio
async def test_recording_list_api(admin_client: AsyncClient, db_session: AsyncSession) -> None:
    session_id = str(uuid.uuid4())
    rec = RecordingFile(
        session_id=session_id,
        file_path="/tmp/test.cast",
        file_size=100,
    )
    db_session.add(rec)
    await db_session.commit()

    resp = await admin_client.get("/api/audit/recordings")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_recording_stream_not_found(admin_client: AsyncClient) -> None:
    from httpx import AsyncClient as _AC
    resp = await admin_client.get(f"/api/audit/recordings/{uuid.uuid4()}/stream")
    assert resp.status_code == 404


def test_asciicast_recorder_creates_valid_file() -> None:
    from sac.proxy.recording import AsciicastRecorder

    with tempfile.TemporaryDirectory() as tmpdir:
        session_id = str(uuid.uuid4())
        rec = AsciicastRecorder(session_id=session_id, user="testuser", server="10.0.0.1", storage_path=tmpdir)
        rec.write_output("$ ls\r\n")
        rec.write_output("file1.txt\r\n")
        rec.close()

        cast_files = list(Path(tmpdir).glob("*.cast"))
        assert len(cast_files) == 1

        content = cast_files[0].read_text()
        lines = content.strip().split("\n")
        assert len(lines) >= 1
        header = json.loads(lines[0])
        assert header["version"] == 2
        assert header["width"] == 220  # 기본값


def test_asciicast_recorder_event_format() -> None:
    from sac.proxy.recording import AsciicastRecorder

    with tempfile.TemporaryDirectory() as tmpdir:
        session_id = str(uuid.uuid4())
        rec = AsciicastRecorder(session_id=session_id, user="u", server="s", storage_path=tmpdir)
        rec.write_output("hello")
        rec.close()

        cast_files = list(Path(tmpdir).glob("*.cast"))
        content = cast_files[0].read_text()
        lines = content.strip().split("\n")
        assert len(lines) >= 2
        event = json.loads(lines[1])
        assert len(event) == 3
        assert event[1] == "o"
        assert event[2] == "hello"
