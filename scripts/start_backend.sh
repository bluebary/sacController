#!/bin/bash
# Oracle VM에서 직접 실행되는 백엔드 시작 스크립트
cd ~/sacController

pkill -f 'uvicorn main:app' 2>/dev/null
sleep 1

nohup ~/.local/bin/uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload > backend.log 2>&1 &
echo $! > backend.pid
echo "Started uvicorn (PID $(cat backend.pid))"
