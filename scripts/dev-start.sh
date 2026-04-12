#!/usr/bin/env bash
# SAC 개발 환경 구동 스크립트
# - Oracle VM: 인프라(postgres/redis/guacd) + FastAPI 백엔드
# - 로컬: SSH 터널(8000) + Vite 프론트엔드
#
# 사용법: bash scripts/dev-start.sh

set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ORACLE_HOST="oracle"
ORACLE_DIR="~/sacController"

cd "$ROOT"

# 기존 환경 정리
pkill -f "vite" 2>/dev/null || true
pkill -f "ssh -fN.*-L 8000:localhost:8000.*${ORACLE_HOST}" 2>/dev/null || true
PIDS=$(lsof -ti :8000 2>/dev/null) && kill $PIDS 2>/dev/null || true

echo "========================================"
echo "  SAC 개발 환경 구동"
echo "========================================"

# 1. 코드 동기화 (Oracle VM으로 rsync)
echo ""
echo "[1/5] Oracle VM 코드 동기화..."
rsync -az --delete \
  --exclude='.git' \
  --exclude='.venv' \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='frontend/' \
  --exclude='frontend/node_modules' \
  --exclude='.env' \
  "$ROOT/" "${ORACLE_HOST}:${ORACLE_DIR}/"
echo "      [OK] 코드 동기화 완료"

# .env 파일 별도 전송 (존재하는 경우)
if [ -f "$ROOT/.env" ]; then
  scp "$ROOT/.env" "${ORACLE_HOST}:${ORACLE_DIR}/.env"
  echo "      [OK] .env 전송 완료"
fi

# 2. Oracle VM 인프라 컨테이너 구동
echo ""
echo "[2/5] Oracle VM 인프라 컨테이너 구동..."
ssh "$ORACLE_HOST" "sudo docker compose -f ${ORACLE_DIR}/docker/docker-compose.test.yml --profile proxy up -d"
echo "      [OK] postgres/redis/guacd 구동"

# 3. Oracle VM uv 환경 동기화 및 DB 마이그레이션
echo ""
echo "[3/5] Oracle VM 백엔드 환경 준비..."
ssh "$ORACLE_HOST" "cd ${ORACLE_DIR} && ~/.local/bin/uv sync --quiet"
ssh "$ORACLE_HOST" "cd ${ORACLE_DIR} && export DATABASE_URL=\$(grep '^DATABASE_URL=' .env | cut -d= -f2-) && ~/.local/bin/uv run alembic upgrade head"
ssh "$ORACLE_HOST" "cd ${ORACLE_DIR} && export DATABASE_URL=\$(grep '^DATABASE_URL=' .env | cut -d= -f2-) && ~/.local/bin/uv run python scripts/seed_admin.py 2>/dev/null || true"
echo "      [OK] 마이그레이션 및 시드 완료"

# 4. Oracle VM에서 FastAPI 백엔드 구동
echo ""
echo "[4/5] Oracle VM FastAPI 백엔드 구동..."

start_backend() {
  ssh "$ORACLE_HOST" "bash ${ORACLE_DIR}/scripts/start_backend.sh"
}

# 이미 실행 중이면 헬스체크, 아니면 기동
if ssh "$ORACLE_HOST" "curl -s http://localhost:8000/health > /dev/null 2>&1"; then
  echo "      [--] 백엔드 이미 실행 중"
else
  start_backend
  sleep 5
fi

# 백엔드 준비 대기 (최대 40초)
echo "      백엔드 준비 대기..."
BACKEND_OK=false
for i in $(seq 1 20); do
  if ssh "$ORACLE_HOST" "curl -s http://localhost:8000/health > /dev/null 2>&1"; then
    echo "      [OK] 백엔드 준비 완료"
    BACKEND_OK=true
    break
  fi
  # 10초 후에도 응답 없으면 재기동 시도
  if [ "$i" -eq 5 ]; then
    echo "      [RETRY] 응답 없음, 재기동 시도..."
    start_backend
  fi
  sleep 2
done
if [ "$BACKEND_OK" = false ]; then
  echo "      [WARN] 백엔드 응답 없음 — 로그: ssh oracle 'tail -20 ~/sacController/backend.log'"
  ssh "$ORACLE_HOST" "tail -5 ~/sacController/backend.log 2>/dev/null" || true
fi

# 5. SSH 터널 열기 (Oracle:8000 → localhost:8000)
echo ""
echo "[5/5] SSH 터널 열기 (Oracle:8000 → localhost:8000)..."

open_tunnel() {
  pkill -f "ssh -fN.*-L 8000:localhost:8000.*${ORACLE_HOST}" 2>/dev/null || true
  sleep 1
  ssh -fN -L 8000:localhost:8000 "$ORACLE_HOST"
}

TUNNEL_OK=false
for attempt in 1 2 3; do
  open_tunnel
  # 터널 안정화 대기 후 최대 5회 헬스체크
  for i in $(seq 1 5); do
    sleep 1
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
      echo "      [OK] 터널 연결 완료 (시도 ${attempt}, 헬스체크 ${i}회)"
      TUNNEL_OK=true
      break 2
    fi
  done
  echo "      [RETRY] 터널 헬스체크 실패 — 재시도 (${attempt}/3)..."
done

if [ "$TUNNEL_OK" = false ]; then
  echo "      [ERROR] 터널 연결 실패 — 아래 명령으로 백엔드 로그를 확인하세요:"
  echo "              ssh oracle 'tail -20 ~/sacController/backend.log'"
  exit 1
fi

echo ""
echo "========================================"
echo "  구동 완료!"
echo "========================================"
echo ""
echo "  프론트엔드:  cd frontend && npm run dev"
echo "  브라우저:    http://localhost:5173"
echo "  API 문서:    http://localhost:8000/docs"
echo "  계정:        admin / 123Qwe!@#"
echo ""
echo "  백엔드 로그:   ssh oracle 'tail -f ~/sacController/backend.log'"
echo "  종료:          bash scripts/dev-stop.sh"
echo ""
