#!/bin/bash
# 통합 테스트 실행 스크립트
# 사용:
#   bash scripts/test.sh              # 전체
#   bash scripts/test.sh unit         # 단위 테스트만 (터널 불필요)
#   bash scripts/test.sh integration  # 통합 테스트
#   bash scripts/test.sh security     # 보안 테스트
#   bash scripts/test.sh api          # API 테스트

set -e

TEST_MARKER="${1:-}"

run_unit() {
  echo "=== Running unit tests (no tunnel required) ==="
  uv run pytest tests/ -m unit --cov=src/sac --cov-report=term-missing -v
}

run_with_tunnel() {
  local marker="$1"
  local marker_flag=""
  if [ -n "$marker" ]; then
    marker_flag="-m $marker"
  fi

  # 1. SSH 터널 확인
  if ! nc -z localhost 15432 2>/dev/null; then
    echo "=== Opening SSH tunnels to Oracle test server ==="
    bash "$(dirname "$0")/tunnel-test.sh" open
  else
    echo "SSH tunnels already open"
  fi

  # 2. 원격 컨테이너 상태 확인
  echo "=== Checking remote containers ==="
  ssh oracle "cd sacController && docker compose -f docker/docker-compose.test.yml ps --format '{{.Name}} {{.Status}}'" 2>/dev/null || \
    echo "(Could not check container status)"

  # 3. 마이그레이션 (필요 시 — 이미 적용된 경우 no-op)
  echo "=== Running migrations ==="
  DATABASE_URL=postgresql+asyncpg://sac_test:sac_test_password@localhost:15432/sac_test \
    uv run alembic upgrade head

  # 4. 테스트 실행
  echo "=== Running tests [${marker:-all}] ==="
  DATABASE_URL=postgresql+asyncpg://sac_test:sac_test_password@localhost:15432/sac_test \
  REDIS_URL=redis://localhost:16379/0 \
  VAULT_MASTER_KEY=dGVzdGtleXRlc3RrZXl0ZXN0a2V5dGVzdDAxMjM0NTY= \
    uv run pytest tests/ $marker_flag --cov=src/sac --cov-report=term-missing -v
}

case "$TEST_MARKER" in
  unit)
    run_unit
    ;;
  integration|security|api|"")
    run_with_tunnel "$TEST_MARKER"
    ;;
  *)
    run_with_tunnel "$TEST_MARKER"
    ;;
esac
