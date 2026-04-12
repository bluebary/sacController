#!/usr/bin/env bash
# SAC 개발 환경 종료 스크립트
# - 로컬: SSH 터널, Vite 프론트엔드 종료
# - Oracle VM: FastAPI 백엔드 종료 (컨테이너는 유지)
#
# 옵션:
#   --all   Oracle VM 인프라 컨테이너까지 종료
#
# 사용법: bash scripts/dev-stop.sh [--all]

ORACLE_HOST="oracle"
ORACLE_DIR="~/sacController"
STOP_INFRA=false

for arg in "$@"; do
  case $arg in
    --all) STOP_INFRA=true ;;
  esac
done

echo "========================================"
echo "  SAC 개발 환경 종료"
echo "========================================"

# 1. 로컬 프론트엔드 종료
echo ""
echo "[1/3] 프론트엔드 종료..."
pkill -f "vite" 2>/dev/null && echo "      [OK] Vite 종료" || echo "      실행 중인 Vite 없음"

# 2. SSH 터널 종료 + 로컬 8000 포트 점유 프로세스 정리
echo ""
echo "[2/3] SSH 터널 종료..."
pkill -f "ssh -fN.*-L 8000:localhost:8000.*${ORACLE_HOST}" 2>/dev/null && echo "      [OK] 터널 종료" || echo "      활성 터널 없음"
# 로컬 8000 포트를 점유한 잔여 프로세스 정리
PIDS=$(lsof -ti :8000 2>/dev/null)
if [ -n "$PIDS" ]; then
  kill $PIDS 2>/dev/null && echo "      [OK] 로컬 8000 포트 잔여 프로세스 종료"
fi

# 3. Oracle VM 백엔드 종료
echo ""
echo "[3/3] Oracle VM 백엔드 종료..."
ssh "$ORACLE_HOST" "pkill -f 'uvicorn main:app' 2>/dev/null && echo '      [OK] 백엔드 종료'" || echo "      실행 중인 백엔드 없음"

# --all: 인프라 컨테이너도 종료
if $STOP_INFRA; then
  echo ""
  echo "[+] Oracle VM 인프라 컨테이너 종료..."
  ssh "$ORACLE_HOST" "sudo docker compose -f ${ORACLE_DIR}/docker/docker-compose.test.yml --profile proxy down"
  echo "      [OK] 컨테이너 종료"
fi

echo ""
echo "========================================"
echo "  종료 완료"
echo "========================================"
if ! $STOP_INFRA; then
  echo "  (Oracle VM 인프라 컨테이너는 유지됩니다)"
  echo "  컨테이너까지 종료: bash scripts/dev-stop.sh --all"
fi
echo ""
