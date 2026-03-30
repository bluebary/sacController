#!/bin/bash
# SSH 터널 열기 — Oracle Cloud VM 테스트 서버 접근용
# 사용: bash scripts/tunnel-test.sh [open|close|status]

ORACLE_HOST="oracle"
ACTION="${1:-open}"

case "$ACTION" in
  open)
    if nc -z localhost 15432 2>/dev/null; then
      echo "Tunnels already open (port 15432 is listening)"
      exit 0
    fi
    echo "=== Opening SSH tunnels to Oracle test server ==="
    ssh -fN \
      -L 15432:localhost:15432 \
      -L 16379:localhost:16379 \
      -L 12222:localhost:12222 \
      -L 14822:localhost:14822 \
      -L 10389:localhost:10389 \
      "$ORACLE_HOST"
    sleep 1
    if nc -z localhost 15432 2>/dev/null; then
      echo "Tunnels open successfully"
    else
      echo "ERROR: Tunnel failed to open" >&2
      exit 1
    fi
    ;;
  close)
    echo "=== Closing SSH tunnels ==="
    pkill -f "ssh -fN.*$ORACLE_HOST" && echo "Tunnels closed" || echo "No tunnels found"
    ;;
  status)
    if nc -z localhost 15432 2>/dev/null; then
      echo "Tunnels: OPEN (port 15432 responding)"
    else
      echo "Tunnels: CLOSED"
    fi
    ;;
  *)
    echo "Usage: $0 [open|close|status]"
    exit 1
    ;;
esac
