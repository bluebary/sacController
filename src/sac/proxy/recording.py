from __future__ import annotations

import json
import os
import time
import uuid
from datetime import datetime
from pathlib import Path

from sac.config import settings


class AsciicastRecorder:
    def __init__(
        self,
        session_id: str,
        user: str,
        server: str,
        storage_path: str | None = None,
    ) -> None:
        self.session_id = session_id
        self._storage_path = Path(storage_path or settings.recording_storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        self.file_path = self._storage_path / f"{session_id}_{timestamp}.cast"
        self._start_time = time.monotonic()
        self._file = open(self.file_path, "w", encoding="utf-8")
        header = {
            "version": 2,
            "width": 220,
            "height": 50,
            "timestamp": int(time.time()),
            "title": f"SAC session {session_id}",
            "env": {"USER": user, "SERVER": server},
        }
        self._file.write(json.dumps(header) + "\n")
        self._file.flush()

    def write_output(self, data: str) -> None:
        elapsed = round(time.monotonic() - self._start_time, 6)
        event = [elapsed, "o", data]
        self._file.write(json.dumps(event) + "\n")
        self._file.flush()

    def close(self) -> None:
        try:
            self._file.close()
        except Exception:
            pass

    def file_size(self) -> int:
        try:
            return os.path.getsize(self.file_path)
        except OSError:
            return 0


async def save_recording_file(session_id: uuid.UUID, file_path: str, file_size: int) -> None:
    from sac.audit.models import RecordingFile
    from sac.core.database import async_session

    async with async_session() as db:
        rec = RecordingFile(
            id=uuid.uuid4(),
            session_id=str(session_id),
            file_path=file_path,
            file_size=file_size,
            recorded_at=datetime.utcnow(),
        )
        db.add(rec)
        await db.commit()
