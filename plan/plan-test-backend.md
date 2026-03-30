# SAC Backend 테스트 계획서

> 작성일: 2026-03-28
> 최종 점검일: 2026-03-29
> 기반 문서: plan/plan-test.md (전체 인덱스), plan/plan-backend.md
> 대상 범위: Phase B1-1 ~ B3 Backend 코드
> 상태: **미착수**

### 진행 현황

| Phase | 설명 | 상태 | 완료일 |
|-------|------|------|--------|
| T1 | 테스트 인프라 구축 + 기존 Gap 보완 | ✅ 완료 | 2026-03-30 |
| T2 | API 엔드포인트 통합 테스트 (B1 범위) | ✅ 완료 | 2026-03-30 |
| T3 | Phase B2 기능 테스트 | ✅ 완료 | 2026-03-30 |
| T4 | Phase B3 기능 테스트 | ✅ 완료 | 2026-03-30 |
| T5 | 보안 테스트 | ✅ 완료 | 2026-03-30 |

**최종 결과**: 235/236 통과 (99.6%) — 잔여 1건은 Redis SSH 터널 간헐적 불안정 (인프라 이슈)

---

## 1. 테스트 전략

### 테스트 피라미드

```
        ╱  E2E (소수)  ╲          — 브라우저 전체 흐름
       ╱  통합 테스트    ╲         — 실제 DB/Redis + API 엔드포인트
      ╱  단위 테스트       ╲       — 서비스/유틸 로직 (mock)
```

### 우선순위 원칙

1. **보안 관련 모듈 최우선** — 인증, RBAC, 정책 엔진, 감사 로그
2. **실제 DB 통합 테스트** — mock으로는 발견 못하는 쿼리/트리거 오류 검증
3. **API 엔드포인트 테스트** — 전체 요청-응답 사이클 검증
4. **프록시 기능** — WebSocket 핸드셰이크 + 인증 통합

---

## 2. 테스트 환경 구성

### 2.1 환경 전략: Oracle Cloud VM (전용 테스트 서버)

#### 서버 스펙

| 항목 | 값 |
|------|-----|
| 접속 | `ssh oracle` (SSH config 설정 완료) |
| OS | Ubuntu 20.04 LTS (x86_64) |
| CPU | 2 vCPU |
| RAM | **1GB** (경량 설정 필수) |
| Disk | 78GB (여유 ~69GB) |
| Docker | 28.1.1 + Compose v2.35.1 |

#### 전략 결정: **Oracle Cloud VM에서 Docker Compose로 전체 테스트 인프라 운영**

**근거**:
1. **상시 가용** — 별도 기동/종료 없이 항상 접근 가능. 로컬 리소스 절약.
2. **실제 네트워크 환경** — 프록시 E2E까지 하나의 환경에서 커버.
3. **비용 0원** — Oracle Cloud Always Free Tier.

**제약 사항 (1GB RAM)**:
- 모든 컨테이너에 메모리 제한(`mem_limit`) 필수
- PostgreSQL `shared_buffers=64MB`, `work_mem=2MB`로 경량화
- 동시 실행 컨테이너 수 최소화 — 기본 3개(PG+Redis+SSH), 필요 시 guacd/LDAP 추가 기동
- swap 2GB 설정 권장 (`fallocate -l 2G /swapfile`)

### 2.2 아키텍처

```
[개발자 로컬 머신 (macOS)]
  │
  ├── pytest 실행 (uv run pytest)
  │     │
  │     ├── 단위 테스트 → mock (외부 의존 없음, 로컬 실행)
  │     │
  │     └── 통합/API/보안/프록시 테스트
  │           │
  │           ▼  SSH 터널 (ssh oracle -L ...)
  │
  │     [Oracle Cloud VM — ssh oracle]
  │     ┌──────────────────────────────────────────────┐
  │     │  docker-compose.test.yml                     │
  │     │                                              │
  │     │  ┌────────────┐  ┌────────────┐              │
  │     │  │ PostgreSQL  │  │   Redis    │  ← 상시     │
  │     │  │ :15432      │  │   :16379   │    가동      │
  │     │  │ mem: 128MB  │  │ mem: 64MB  │              │
  │     │  └────────────┘  └────────────┘              │
  │     │                                              │
  │     │  ┌────────────┐  ← 상시 가동                 │
  │     │  │  openssh   │  SSH 프록시 테스트 대상        │
  │     │  │  :12222    │  mem: 32MB                    │
  │     │  └────────────┘                              │
  │     │                                              │
  │     │  ┌────────────┐  ← 필요 시만 가동 (T3/T4)    │
  │     │  │   guacd    │  RDP 프록시 테스트             │
  │     │  │  :14822    │  mem: 128MB                   │
  │     │  └────────────┘                              │
  │     │                                              │
  │     │  ┌────────────┐  ← 필요 시만 가동 (T4)       │
  │     │  │  openldap  │  SSO 테스트                   │
  │     │  │  :10389    │  mem: 64MB                    │
  │     │  └────────────┘                              │
  │     └──────────────────────────────────────────────┘
```

### 2.3 Docker Compose 구성

#### `docker/docker-compose.test.yml`

```yaml
# Oracle Cloud VM 전용 테스트 환경
# 접속: ssh oracle → 프로젝트 디렉터리에서 docker compose -f docker/docker-compose.test.yml up -d
services:

  # === 상시 가동 (기본 프로필) ===

  postgres-test:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: sac_test
      POSTGRES_USER: sac_test
      POSTGRES_PASSWORD: sac_test_password
    ports: ["15432:5432"]
    mem_limit: 128m
    command: >
      postgres
        -c shared_buffers=64MB
        -c work_mem=2MB
        -c maintenance_work_mem=32MB
        -c max_connections=30
        -c effective_cache_size=128MB
    volumes:
      - pgdata-test:/var/lib/postgresql/data
    networks: [sac-test-network]
    restart: unless-stopped

  redis-test:
    image: redis:7-alpine
    ports: ["16379:6379"]
    mem_limit: 64m
    command: redis-server --maxmemory 48mb --maxmemory-policy allkeys-lru
    networks: [sac-test-network]
    restart: unless-stopped

  # 프록시 통합 테스트용 SSH 서버
  openssh-test:
    image: linuxserver/openssh-server:latest
    environment:
      USER_NAME: testuser
      USER_PASSWORD: testpassword
      PASSWORD_ACCESS: "true"
    ports: ["12222:2222"]
    mem_limit: 32m
    networks: [sac-test-network]
    restart: unless-stopped

  # === 필요 시만 가동 (프로필 분리) ===

  guacd-test:
    image: guacamole/guacd:1.5.5
    ports: ["14822:4822"]
    mem_limit: 128m
    networks: [sac-test-network]
    profiles: [proxy]

  openldap-test:
    image: osixia/openldap:1.5.0
    environment:
      LDAP_ORGANISATION: "SAC Test"
      LDAP_DOMAIN: "sac-test.local"
      LDAP_ADMIN_PASSWORD: "admin_password"
    ports: ["10389:389"]
    mem_limit: 64m
    networks: [sac-test-network]
    profiles: [sso]

volumes:
  pgdata-test:

networks:
  sac-test-network:
    driver: bridge
```

#### 컨테이너 프로필별 기동

```bash
# 기본 (PG + Redis + SSH) — 상시 가동, ~224MB
ssh oracle "cd sacController && docker compose -f docker/docker-compose.test.yml up -d"

# guacd 추가 (RDP 프록시 테스트 시)
ssh oracle "cd sacController && docker compose -f docker/docker-compose.test.yml --profile proxy up -d guacd-test"

# openldap 추가 (SSO 테스트 시)
ssh oracle "cd sacController && docker compose -f docker/docker-compose.test.yml --profile sso up -d openldap-test"

# 전체 기동 (~448MB)
ssh oracle "cd sacController && docker compose -f docker/docker-compose.test.yml --profile proxy --profile sso up -d"

# 불필요한 컨테이너 정리
ssh oracle "cd sacController && docker compose -f docker/docker-compose.test.yml --profile proxy --profile sso stop guacd-test openldap-test"
```

### 2.4 SSH 터널 설정 (로컬 → Oracle)

로컬에서 pytest를 실행하고 Oracle VM의 서비스에 접근하기 위해 SSH 터널을 사용한다.

#### `~/.ssh/config` 에 추가 (또는 별도 스크립트)

```bash
# SSH 터널 일괄 생성 스크립트
# scripts/tunnel-test.sh

#!/bin/bash
echo "=== Opening SSH tunnels to Oracle test server ==="
ssh -fN \
  -L 15432:localhost:15432 \
  -L 16379:localhost:16379 \
  -L 12222:localhost:12222 \
  -L 14822:localhost:14822 \
  -L 10389:localhost:10389 \
  oracle

echo "Tunnels open. Run 'pkill -f \"ssh -fN.*oracle\"' to close."
```

```bash
# 터널 열기
bash scripts/tunnel-test.sh

# 터널 닫기
pkill -f "ssh -fN.*oracle"
```

> 터널이 열리면 로컬에서 `localhost:15432` 등으로 접속하므로 **기존 `.env.test`와 pytest 코드 변경 불필요**.

### 2.5 환경 변수 (`.env.test`)

```bash
# 테스트 전용 환경 변수
# SSH 터널 경유로 모두 localhost로 접근
DATABASE_URL=postgresql+asyncpg://sac_test:sac_test_password@localhost:15432/sac_test
REDIS_URL=redis://localhost:16379/0
GUACD_HOST=localhost
GUACD_PORT=14822

# 프록시 테스트 대상 서버
TEST_SSH_HOST=localhost
TEST_SSH_PORT=12222
TEST_SSH_USER=testuser
TEST_SSH_PASSWORD=testpassword

# LDAP 테스트
TEST_LDAP_URL=ldap://localhost:10389
TEST_LDAP_BIND_DN=cn=admin,dc=sac-test,dc=local
TEST_LDAP_BIND_PASSWORD=admin_password

# JWT 테스트 키 (고정값 — 재현성)
JWT_PRIVATE_KEY=test-private-key
JWT_PUBLIC_KEY=test-public-key
```

### 2.6 테스트 실행 스크립트

```bash
#!/bin/bash
# scripts/test.sh — 로컬에서 실행

set -e

TEST_MARKER="${1:-}"   # unit, integration, api, security, 빈값=전체

# 1. SSH 터널 확인 (이미 열려있으면 스킵)
if ! nc -z localhost 15432 2>/dev/null; then
  echo "=== Opening SSH tunnels to Oracle test server ==="
  ssh -fN \
    -L 15432:localhost:15432 \
    -L 16379:localhost:16379 \
    -L 12222:localhost:12222 \
    -L 14822:localhost:14822 \
    -L 10389:localhost:10389 \
    oracle
  sleep 1
fi

# 2. 원격 컨테이너 상태 확인
echo "=== Checking remote containers ==="
ssh oracle "cd sacController && docker compose -f docker/docker-compose.test.yml ps --format '{{.Name}} {{.Status}}'"

# 3. 마이그레이션
echo "=== Running migrations ==="
DATABASE_URL=postgresql+asyncpg://sac_test:sac_test_password@localhost:15432/sac_test \
  uv run alembic upgrade head

# 4. 테스트 실행
echo "=== Running tests ==="
if [ -n "$TEST_MARKER" ]; then
  uv run pytest -m "$TEST_MARKER" --cov=src/sac --cov-report=term-missing
else
  uv run pytest --cov=src/sac --cov-report=html
fi
```

### 2.7 Oracle VM 초기 설정 (1회)

```bash
# Oracle VM에 접속하여 실행
ssh oracle

# 1. swap 추가 (1GB RAM 보완)
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab

# 2. 프로젝트 clone (또는 rsync)
git clone <repo-url> sacController
cd sacController

# 3. 테스트 컨테이너 기동 (기본 프로필)
docker compose -f docker/docker-compose.test.yml up -d

# 4. 상태 확인
docker compose -f docker/docker-compose.test.yml ps
docker stats --no-stream
```

### 2.8 테스트 레벨별 환경 매핑

| 테스트 레벨 | 실행 위치 | 인프라 (Oracle VM) | 필요 프로필 |
|------------|----------|-------------------|------------|
| **단위 테스트** | 로컬 (mock) | 없음 | — |
| **통합 테스트** | 로컬 → SSH 터널 | PostgreSQL + Redis | 기본 |
| **API 테스트** | 로컬 → SSH 터널 | PostgreSQL + Redis | 기본 |
| **프록시 SSH** | 로컬 → SSH 터널 | openssh-test | 기본 |
| **프록시 RDP** | 로컬 → SSH 터널 | guacd | `proxy` |
| **SSO 테스트** | 로컬 → SSH 터널 | openldap | `sso` |
| **보안 테스트** | 로컬 → SSH 터널 | PostgreSQL + Redis | 기본 |

### 2.9 테스트 DB 격리 전략

```
[테스트 세션 시작]
  │
  ├── SSH 터널 열기 (scripts/tunnel-test.sh)
  ├── alembic upgrade head (스키마 생성 + 시드 데이터)
  │
  ├── [각 테스트 함수]
  │     ├── BEGIN TRANSACTION (SAVEPOINT)
  │     ├── 테스트 실행 (INSERT/UPDATE/SELECT)
  │     └── ROLLBACK TO SAVEPOINT ← 테스트 간 격리
  │
  └── (컨테이너는 상시 가동 — 종료 불필요)
```

- **트랜잭션 롤백 방식**: 각 테스트가 SAVEPOINT 내에서 실행되어 테스트 간 데이터 오염 없음
- **볼륨 영속화**: tmpfs 대신 named volume 사용 — 매번 마이그레이션 재실행 불필요 (스키마 변경 시만)
- **DB 초기화 필요 시**: `ssh oracle "docker compose -f docker/docker-compose.test.yml down -v && docker compose -f docker/docker-compose.test.yml up -d"`
- **Append-Only 트리거 테스트 예외**: 감사 로그 트리거 검증 시에는 별도 세션에서 COMMIT 후 UPDATE/DELETE 시도

### 2.10 CI 환경 (GitHub Actions)

```yaml
# .github/workflows/test.yml
name: SAC Backend Test Suite

on: [push, pull_request]

jobs:
  test-unit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v4
      - run: uv sync
      - run: uv run pytest tests/unit -m unit --cov=src/sac

  test-integration:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16-alpine
        env: { POSTGRES_DB: sac_test, POSTGRES_USER: sac_test, POSTGRES_PASSWORD: sac_test_password }
        ports: ["5432:5432"]
        options: --health-cmd pg_isready --health-interval 10s --health-timeout 5s --health-retries 5
      redis:
        image: redis:7-alpine
        ports: ["6379:6379"]
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v4
      - run: uv sync
      - run: uv run alembic upgrade head
        env: { DATABASE_URL: "postgresql+asyncpg://sac_test:sac_test_password@localhost:5432/sac_test" }
      - run: uv run pytest tests/integration tests/security --cov=src/sac
        env:
          DATABASE_URL: "postgresql+asyncpg://sac_test:sac_test_password@localhost:5432/sac_test"
          REDIS_URL: "redis://localhost:6379/0"
```

> CI에서는 GitHub Actions 내장 서비스를 사용. Oracle VM은 로컬 개발 전용.

---

## 3. Phase 별 테스트 계획

### Phase T1: 테스트 인프라 구축 + 기존 Gap 보완

> 목표: 통합 테스트가 가능한 기반 마련, 기존 단위 테스트 Gap 보완
> 우선순위: **최우선**

#### T1-1: 테스트 인프라

- [ ] **Oracle VM 초기 설정**
  - swap 2GB 추가 (1GB RAM 보완)
  - 프로젝트 clone 또는 rsync 설정
  - `scripts/tunnel-test.sh` SSH 터널 스크립트 작성

- [ ] **테스트용 Docker Compose 구성 (Oracle VM)**
  - `docker/docker-compose.test.yml` — PostgreSQL + Redis + openssh (상시), guacd + openldap (프로필 분리)
  - 메모리 제한 설정 (전체 ~224MB 기본, ~448MB 전체)
  - PostgreSQL 경량 파라미터 적용 (shared_buffers=64MB)
  - 컨테이너 상시 가동 (`restart: unless-stopped`)

- [ ] **conftest.py 고도화**
  - 실제 DB 세션 fixture (`async_db_session`) — 테스트별 트랜잭션 격리
  - Redis fixture (`async_redis`) — 테스트별 flushdb
  - 인증된 사용자 fixture (`auth_client`) — JWT 토큰 자동 첨부
  - 관리자 사용자 fixture (`admin_client`) — super_admin 역할
  - 테스트 데이터 팩토리 (User, Server, Role, Policy 생성 헬퍼)

- [ ] **pytest 설정 보완**
  - `pyproject.toml`에 테스트 마커 등록 (`unit`, `integration`, `api`, `e2e`)
  - `scripts/test.sh` — SSH 터널 확인 + 마이그레이션 + pytest 실행 통합 스크립트
  - 커버리지 설정 (`pytest-cov`)

#### T1-2: 기존 모듈 단위 테스트 보강

- [ ] **test_assets 확장** (현재 2개 → 목표 15+)
  - Server CRUD 서비스 전체 경로 (create, update, delete, list with filters)
  - ServerAccount 암호화/복호화 검증
  - ServerGroup 계층 구조 (parent-child)
  - Tag 연결/해제
  - User-ServerAccount 매핑

- [ ] **test_proxy/test_ssh.py 구현** (현재 placeholder)
  - SSHSession 생성/종료 로직
  - 명령어 캡처 파싱
  - 세션 타임아웃 처리
  - `!escalate` 명령어 인터셉트 파싱

- [ ] **test_proxy/test_telnet.py 신규**
  - Telnet 세션 생성/종료
  - 양방향 데이터 릴레이 mock

---

### Phase T2: API 엔드포인트 통합 테스트 (Phase B1 범위)

> 목표: Phase B1-1 ~ B1-3 기능의 전체 API 요청-응답 검증
> 선행 조건: T1 완료

#### T2-1: 인증 API (`/api/auth`)

- [ ] **test_api_auth.py**
  - `POST /api/auth/register` — 성공, 중복 username, 약한 비밀번호 거부
  - `POST /api/auth/login` — 성공(토큰 발급), 잘못된 비밀번호, 비활성 사용자, 계정 잠금
  - `POST /api/auth/login` + MFA 흐름 — MFA 필요 시 `mfa_required` 응답, TOTP 검증, 이메일 코드 검증
  - `POST /api/auth/refresh` — 정상 갱신, 만료된 토큰, 블랙리스트 토큰
  - `POST /api/auth/logout` — 토큰 블랙리스트 등록 확인
  - 비밀번호 재사용 금지 검증 (password_history)
  - 로그인 실패 횟수 초과 시 계정 잠금

#### T2-2: 자산 관리 API (`/api/assets`)

- [ ] **test_api_assets.py**
  - Server CRUD — 생성, 목록 조회(필터/페이지네이션), 상세 조회, 수정, 삭제
  - ServerGroup CRUD — 생성, 목록, 삭제
  - Tag CRUD — 생성, 목록, 삭제
  - ServerAccount — 생성, 목록, 삭제, 사용자 매핑
  - 권한 검증 — viewer 역할로 생성 시도 → 403

#### T2-3: RBAC API (`/api/rbac`)

- [ ] **test_api_rbac.py**
  - Role CRUD — 생성(super_admin만), 목록 조회, 삭제
  - Permission CRUD — 생성, 목록, 삭제
  - 역할-권한 할당 — `PUT /api/rbac/roles/{id}/permissions`
  - 사용자-역할 할당 — `PUT /api/rbac/users/{id}/roles`
  - 시스템 역할 삭제 시도 → 거부
  - 권한 미달 사용자 접근 → 403

#### T2-4: 정책 API (`/api/policies`)

- [ ] **test_api_policies.py**
  - Policy CRUD — 생성, 목록(priority 정렬), 수정, 삭제
  - 정책 엔진 통합 — IP 조건, 서버 그룹 조건, 시간 조건
  - deny-first 전략 검증 (deny 정책 + allow 정책 동시 존재 시)

#### T2-5: 감사 로그 API (`/api/audit`)

- [ ] **test_api_audit.py**
  - `GET /api/audit/access-logs` — 필터(사용자, 서버, 기간, 결과), 페이지네이션
  - `GET /api/audit/command-logs` — 필터(세션, 키워드, 기간), 페이지네이션
  - Append-Only 트리거 검증 — 실제 DB에서 UPDATE/DELETE 시 예외 발생 확인
  - 감사 로그 자동 생성 확인 — 로그인 성공/실패 시 access_log 기록됨

#### T2-6: 프록시 인증 통합

- [ ] **test_api_proxy_auth.py**
  - WebSocket 핸드셰이크 시 JWT 토큰 검증
  - 토큰 미제공 → 연결 거부
  - 만료된 토큰 → 연결 거부
  - 권한 없는 서버 접속 시도 → 연결 거부
  - 정책 위반 (IP 차단) → 연결 거부

---

### Phase T3: Phase B2 기능 테스트

> 목표: 핵심 강화 기능 (녹화, 명령어 필터, 모니터링, SFTP, 알림) 검증
> 선행 조건: T2 완료

#### T3-1: 세션 녹화

- [ ] **test_recording.py**
  - asciicast v2 형식 파일 생성 검증
  - 녹화 파일 메타데이터(session_id, 크기, 시간) DB 저장
  - 녹화 정책 적용 (보관 기간, 자동 삭제)
  - 녹화 파일 스트리밍 재생 API (`GET /api/audit/recordings/{id}/stream`)

#### T3-2: 명령어 필터링

- [ ] **test_command_filter.py**
  - 블랙리스트 매칭 — `rm -rf /` 패턴 차단
  - 화이트리스트 매칭 — 허용 목록 외 명령어 차단
  - 정규식 패턴 매칭 정확도
  - `warn` 액션 — 차단 없이 감사 로그 기록
  - `block` 액션 — 명령어 차단 + 감사 로그 기록
  - 필터 CRUD API (`/api/policies/command-filters`)
  - 패턴 테스트 API (`/api/policies/command-filters/test`)

#### T3-3: 권한 상승

- [ ] **test_escalation.py**
  - `!escalate --reason "사유"` 파싱 검증
  - 요청 생성 → pending 상태
  - 관리자 승인 → approved 상태 + Redis sudo 허용 플래그
  - 관리자 거부 → denied 상태
  - TTL 만료 → expired 상태 + sudo 차단 복귀
  - 승인 후 명령어 필터 우회 확인
  - 사유 미입력 거부

#### T3-4: 실시간 모니터링

- [ ] **test_monitor.py**
  - 활성 세션 목록 WebSocket 피드
  - 세션 강제 종료 API (`DELETE /api/sessions/{id}`)
  - 강제 종료 시 감사 로그 기록

#### T3-5: SFTP 파일 전송

- [ ] **test_sftp.py**
  - 디렉터리 조회 API (`GET /api/sftp/{server_id}/ls`)
  - 파일 다운로드 API (`GET /api/sftp/{server_id}/download`)
  - 파일 업로드 API (`POST /api/sftp/{server_id}/upload`)
  - 파일 크기 제한 초과 시 거부
  - 전송 로그 기록 확인 (`file_transfer_logs` 테이블)
  - 권한 없는 서버 파일 접근 → 403

#### T3-6: 로그 무결성

- [ ] **test_integrity.py**
  - 체인 해싱 — 각 로그 엔트리의 `log_hash`에 이전 해시 포함 검증
  - 무결성 검증 배치 — 정상 체인 통과, 변조된 체인 탐지
  - 무결성 위반 시 알림 트리거

#### T3-7: 알림 시스템

- [ ] **test_alerts.py**
  - 알림 규칙 CRUD API (`/api/alerts/rules`)
  - 이메일 알림 발송 (mock SMTP)
  - Webhook 알림 발송 (mock HTTP)
  - 알림 이력 기록 확인
  - 이벤트 트리거 연동 — 정책 위반 시 알림 발생

#### T3-8: 시간 기반 접근제어

- [ ] **test_time_policy.py**
  - 허용 시간대 내 접근 → allow
  - 허용 시간대 외 접근 → deny
  - 요일 조건 검증

---

### Phase T4: Phase B3 기능 테스트

> 목표: 엔터프라이즈 기능 (SSO, 워크플로우, 볼트, SIEM, 리포트) 검증
> 선행 조건: T3 완료

#### T4-1: SSO 연동

- [ ] **test_sso.py**
  - SSO 프로바이더 CRUD API (`/api/auth/sso/providers`)
  - LDAP 인증 흐름 (mock LDAP 서버)
    - 인증 성공 → 자동 프로비저닝 (User 생성 + Role 매핑)
    - 인증 실패 → 거부
    - 그룹 → Role 매핑 규칙 검증
  - OIDC 흐름 (mock IdP)
    - Authorization Code + PKCE 검증
    - 토큰 교환 → 사용자 정보 추출
    - 콜백 처리
  - SAML 흐름 (mock IdP)
    - SP 메타데이터 생성 검증
    - ACS 엔드포인트 응답 처리
  - 비활성 프로바이더 로그인 시도 → 거부

#### T4-2: 승인 워크플로우

- [ ] **test_workflow.py**
  - 접근 요청 생성 (`POST /api/approvals/request`) — type: access
  - 권한 상승 요청 생성 — type: escalation
  - 대기 목록 조회 (`GET /api/approvals/pending`)
  - 승인 (`POST /api/approvals/{id}/approve`) — 상태 변경 확인
  - 거부 (`POST /api/approvals/{id}/deny`) — 사유 기록 확인
  - 내 요청 목록 (`GET /api/approvals/my`)
  - 만료 처리 — `expires_at` 경과 후 상태 expired
  - 비관리자 승인 시도 → 403

#### T4-3: 비밀번호 볼트

- [ ] **test_vault.py**
  - Secret CRUD API (`/api/vault/secrets`)
  - AES-256-GCM 암호화/복호화 정확성 — 저장 후 복호화 시 원본 일치
  - 마스터 키 로테이션 (`POST /api/vault/key-rotation`) — 기존 시크릿 재암호화 확인
  - RotationSchedule CRUD
  - 자동 로테이션 스케줄러 — 만료된 스케줄 트리거 시 비밀번호 교체 (mock SSH)
  - Secret 목록 조회 시 값 미노출 확인 (마스킹)

#### T4-4: SIEM 연동

- [ ] **test_siem.py**
  - SIEM 설정 API (`/api/settings/siem`)
  - 배치 전송 로직 — `shipped_to_siem=False`인 로그 전송 후 플래그 갱신
  - Elasticsearch 연결 실패 시 graceful 처리 (mock ES)
  - 전송 재시도 로직

#### T4-5: 감사 리포트

- [ ] **test_report.py**
  - 즉시 생성 API — PDF 형식
  - 즉시 생성 API — Excel 형식
  - 생성된 파일 다운로드 API
  - 리포트 목록 조회
  - 주기적 스케줄러 트리거 (mock)

---

### Phase T5: 보안 테스트

> 목표: OWASP 기반 보안 취약점 검증
> 선행 조건: T2 완료 (병렬 가능)

- [ ] **인증 우회 시도**
  - JWT 서명 변조 → 거부
  - 만료된 토큰 재사용 → 거부
  - Refresh 토큰으로 API 직접 호출 → 거부
  - 블랙리스트 토큰 재사용 → 거부

- [ ] **권한 상승 시도**
  - viewer 역할로 admin API 호출 → 403
  - 다른 사용자의 리소스 접근 → 403
  - Role 자가 할당 시도 → 403

- [ ] **입력 검증**
  - SQL Injection 패턴 입력 → 안전한 처리
  - XSS 페이로드 입력 → 이스케이프 확인
  - 과도한 길이 입력 → 검증 오류 (422)
  - 잘못된 타입 입력 → 검증 오류 (422)

- [ ] **감사 로그 무결성**
  - DB 직접 UPDATE 시도 → 트리거 차단
  - DB 직접 DELETE 시도 → 트리거 차단
  - 체인 해싱 변조 탐지

- [ ] **세션 보안**
  - 유휴 세션 타임아웃 동작 확인
  - 동시 세션 처리 (같은 사용자 다중 로그인)

- [ ] **비밀번호 보안**
  - argon2id 해싱 파라미터 OWASP 권장 준수
  - 비밀번호 복잡도 정책 우회 불가
  - 이전 N개 비밀번호 재사용 차단

---

## 4. 테스트 실행 구성

### 마커 기반 실행

```bash
# 단위 테스트만 (CI 기본)
uv run pytest -m unit

# 통합 테스트 (DB/Redis 필요)
uv run pytest -m integration

# API 엔드포인트 테스트
uv run pytest -m api

# 보안 테스트
uv run pytest -m security

# 전체 실행
uv run pytest

# 커버리지 포함
uv run pytest --cov=src/sac --cov-report=html
```

### 필요 추가 의존성

```toml
[dependency-groups]
dev = [
    # 기존
    "pytest>=8.3",
    "pytest-asyncio>=0.25",
    "httpx>=0.28",
    "ruff>=0.9",
    "mypy>=1.14",
    # 추가
    "pytest-cov>=6.0",           # 커버리지
    "factory-boy>=3.3",          # 테스트 데이터 팩토리
    "aiosqlite>=0.21",           # 테스트용 SQLite (빠른 단위 테스트)
    "respx>=0.22",               # httpx mock (외부 API 호출)
]
```

---

## 5. 커버리지 목표

| 모듈 | 목표 커버리지 | 비고 |
|------|-------------|------|
| auth (인증/MFA/JWT) | 90%+ | 보안 핵심 |
| rbac (권한) | 90%+ | 보안 핵심 |
| policy (정책 엔진) | 90%+ | 보안 핵심 |
| audit (감사 로그) | 85%+ | 컴플라이언스 |
| assets (자산 관리) | 80%+ | CRUD 중심 |
| proxy (프록시) | 70%+ | WebSocket 테스트 한계 |
| vault (볼트) | 85%+ | 암호화 정확성 |
| workflow (승인) | 80%+ | 상태 전이 |
| alert (알림) | 75%+ | 외부 연동 mock |
| sso (SSO) | 70%+ | 외부 IdP mock |
| **전체** | **80%+** | |

---

## 6. 테스트 디렉터리 구조 (목표)

```
tests/
├── conftest.py                    # 공통 fixture (DB, Redis, 인증 클라이언트, 팩토리)
├── factories.py                   # 테스트 데이터 팩토리 (User, Server, Role 등)
├── markers.py                     # pytest 마커 정의
│
├── unit/                          # 단위 테스트 (mock 기반)
│   ├── test_auth/
│   │   ├── test_jwt.py
│   │   ├── test_mfa.py
│   │   ├── test_password_policy.py
│   │   └── test_login_flow.py
│   ├── test_rbac/
│   │   └── test_permissions.py
│   ├── test_policy/
│   │   ├── test_engine.py
│   │   └── test_command_filter.py
│   ├── test_proxy/
│   │   ├── test_ssh.py
│   │   ├── test_telnet.py
│   │   └── test_guacamole.py
│   ├── test_audit/
│   │   ├── test_access_log.py
│   │   ├── test_command_log.py
│   │   └── test_integrity.py
│   ├── test_vault/
│   │   └── test_encryption.py
│   └── test_assets/
│       └── test_servers.py
│
├── integration/                   # 통합 테스트 (실제 DB/Redis)
│   ├── conftest.py               # DB/Redis 세션 fixture
│   ├── test_api_auth.py
│   ├── test_api_assets.py
│   ├── test_api_rbac.py
│   ├── test_api_policies.py
│   ├── test_api_audit.py
│   ├── test_api_vault.py
│   ├── test_api_workflow.py
│   ├── test_api_alerts.py
│   ├── test_api_sftp.py
│   ├── test_api_sso.py
│   ├── test_api_siem.py
│   ├── test_api_report.py
│   ├── test_proxy_auth.py
│   ├── test_escalation.py
│   ├── test_recording.py
│   └── test_monitor.py
│
├── security/                      # 보안 테스트
│   ├── test_auth_bypass.py
│   ├── test_privilege_escalation.py
│   ├── test_input_validation.py
│   ├── test_audit_integrity.py
│   └── test_session_security.py
│
└── e2e/                           # E2E 테스트
    ├── test_full_flow.py
    └── test_security.py
```

> 기존 `tests/` 하위 파일은 `tests/unit/`으로 이동하여 구조 정리
