# SAC Backend 구현 계획서

> 기반 문서: plan/plan.md (전략/의사결정), plan/research.md (기술 리서치)
> 개발 순서: Phase B1-1 → B1-2 → B1-3 → B2 → B3 → B4

---

## Phase B1-1: 인프라 기반 + 프록시 POC

> 구현 계획: [implement_plan_20260327_001_B1K7P3.md](implement_plan_20260327_001_B1K7P3.md)
> 목표: 기술적 불확실성 해소. SSH/RDP 웹 프록시의 실현 가능성 검증.
> 완료 기준: 브라우저에서 WebSocket을 통해 SSH 접속 및 RDP 화면 확인 가능 (인증 없이)

### Todo

- [ ] **프로젝트 구조 스캐폴딩**
  - `src/sac/` 패키지 구조 생성 (app.py, config.py, core/)
  - FastAPI 앱 팩토리 패턴 구현
  - 환경변수 기반 설정 관리 (Pydantic Settings)
  - pyproject.toml에 Phase 1 핵심 의존성 추가

- [ ] **Docker Compose 기본 구성**
  - PostgreSQL 16 컨테이너 (볼륨 마운트)
  - Redis 7 컨테이너
  - guacd 컨테이너 (Apache Guacamole 공식 이미지)
  - SAC 백엔드 컨테이너 (개발용 hot-reload)
  - 네트워크 설정 (sac-network)

- [ ] **데이터베이스 연결 + 마이그레이션 체계**
  - SQLAlchemy 2.0 async 엔진 설정 (asyncpg)
  - Alembic 초기화 + async 마이그레이션 설정
  - DB 세션 의존성 주입 패턴

- [ ] **Redis 연결**
  - redis-py async 클라이언트 설정
  - 연결 풀 관리 + 헬스체크

- [ ] **WebSocket SSH 프록시 POC**
  - WebSocket 엔드포인트 (`/ws/ssh/{session_id}`)
  - asyncssh (또는 paramiko) 기반 SSH 클라이언트 연결
  - 양방향 스트림 중계 (브라우저 → SAC → 대상 서버)
  - 기본적인 세션 생명주기 관리

- [ ] **WebSocket Telnet 프록시 POC**
  - Telnet 클라이언트 연결 (asyncio 기반)
  - WebSocket 엔드포인트 (`/ws/telnet/{session_id}`)

- [ ] **WebSocket RDP 프록시 POC**
  - Guacamole 프로토콜 클라이언트 구현 (최소: 핸드셰이크 + 스트림 중계)
  - guacd 연결 관리 (TCP 4822)
  - WebSocket 엔드포인트 (`/ws/rdp/{session_id}`)
  - guacd 연동 통합 테스트 (실제 Windows/Linux RDP 접속)

- [ ] **테스트 인프라 구축**
  - pytest + pytest-asyncio 설정
  - testcontainers 또는 Docker Compose 테스트 환경
  - 프록시 단위 테스트 (mock SSH 서버)

- [ ] **초기 Git 커밋 + .gitignore 보완**

### 핵심 코드 구조

```python
# src/sac/app.py — FastAPI 앱 팩토리
from fastapi import FastAPI
from contextlib import asynccontextmanager

from sac.core.database import init_db, close_db
from sac.core.redis import init_redis, close_redis
from sac.proxy.ssh import router as ssh_router
from sac.proxy.rdp import router as rdp_router
from sac.proxy.telnet import router as telnet_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await init_redis()
    yield
    await close_db()
    await close_redis()


def create_app() -> FastAPI:
    app = FastAPI(
        title="SAC - Secure Access Controller",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.include_router(ssh_router, prefix="/ws")
    app.include_router(rdp_router, prefix="/ws")
    app.include_router(telnet_router, prefix="/ws")
    return app
```

```python
# src/sac/proxy/ssh.py — SSH 프록시 WebSocket 핸들러
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


@router.websocket("/ssh/{session_id}")
async def ssh_proxy(websocket: WebSocket, session_id: str):
    await websocket.accept()

    async with connect_ssh(target_host, target_port, username, ...) as ssh_conn:
        async with ssh_conn.create_process(term_type="xterm-256color") as process:
            async def ws_to_ssh():
                try:
                    while True:
                        data = await websocket.receive_bytes()
                        process.stdin.write(data)
                except WebSocketDisconnect:
                    process.stdin.write_eof()

            async def ssh_to_ws():
                try:
                    async for data in process.stdout:
                        await websocket.send_bytes(
                            data.encode() if isinstance(data, str) else data
                        )
                except Exception:
                    await websocket.close()

            await asyncio.gather(ws_to_ssh(), ssh_to_ws())
```

```python
# src/sac/proxy/guacamole.py — Guacamole 프로토콜 파서 (최소 구현)
class GuacamoleInstruction:
    """Guacamole 프로토콜 명령어 파싱/직렬화."""

    def __init__(self, opcode: str, args: list[str] | None = None):
        self.opcode = opcode
        self.args = args or []

    def encode(self) -> str:
        elements = [self.opcode] + self.args
        return ",".join(f"{len(e)}.{e}" for e in elements) + ";"

    @classmethod
    def decode(cls, data: str) -> "GuacamoleInstruction":
        elements = []
        pos = 0
        while pos < len(data) and data[pos] != ";":
            dot = data.index(".", pos)
            length = int(data[pos:dot])
            value = data[dot + 1 : dot + 1 + length]
            elements.append(value)
            pos = dot + 1 + length
            if pos < len(data) and data[pos] == ",":
                pos += 1
        return cls(opcode=elements[0], args=elements[1:]) if elements else cls("")
```

```yaml
# docker/docker-compose.yml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: sac
      POSTGRES_USER: sac
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-sac_dev_password}
    ports: ["5432:5432"]
    volumes: [postgres_data:/var/lib/postgresql/data]
    networks: [sac-network]

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]
    networks: [sac-network]

  guacd:
    image: guacamole/guacd:1.5.5
    ports: ["4822:4822"]
    networks: [sac-network]

  sac-backend:
    build: { context: .., dockerfile: docker/Dockerfile }
    ports: ["8000:8000"]
    environment:
      DATABASE_URL: postgresql+asyncpg://sac:${POSTGRES_PASSWORD:-sac_dev_password}@postgres:5432/sac
      REDIS_URL: redis://redis:6379/0
      GUACD_HOST: guacd
      GUACD_PORT: 4822
    depends_on: [postgres, redis, guacd]
    networks: [sac-network]
    volumes: [../src:/app/src]

volumes:
  postgres_data:

networks:
  sac-network:
    driver: bridge
```

### 완료 게이트

| 검증 항목 | 합격 기준 |
|---|---|
| SSH 프록시 | WebSocket으로 Linux SSH 접속, 명령어 입출력 정상 |
| Telnet 프록시 | WebSocket으로 Telnet 접속 가능 |
| RDP 프록시 | WebSocket으로 guacd 경유 RDP 화면 수신 |
| 세션 안정성 | 5분 이상 유지, 비정상 종료 시 리소스 정리 |
| DB/Redis | 정상 연결 + 마이그레이션 실행 가능 |

---

## Phase B1-2: 인증 + 자산 관리 + RBAC

> 구현 계획: [implement_plan_20260327_002_A9R2X5.md](implement_plan_20260327_002_A9R2X5.md)
> 목표: 사용자 인증, 서버 자산 관리, 역할 기반 접근제어를 구현하여 프록시와 통합.
> 선행 조건: Phase B1-1 완료 (프록시 POC 통과)
> 완료 기준: 인증된 사용자가 권한이 부여된 서버에만 접속 가능

### Todo

- [ ] **사용자 인증 시스템**
  - User DB 모델 (id, username, email, password_hash, is_active, mfa_enabled, ...)
  - 비밀번호 해싱 (argon2id, OWASP 권장 파라미터)
  - 회원가입 API (`POST /api/auth/register`) — 초기에는 관리자만 사용자 생성
  - 로그인 API (`POST /api/auth/login`) — JWT Access + Refresh Token 발급
  - 토큰 갱신 API (`POST /api/auth/refresh`)
  - 로그아웃 API (`POST /api/auth/logout`) — Redis 블랙리스트

- [ ] **비밀번호 정책 엔진**
  - 복잡도 규칙 (최소 길이, 대소문자/숫자/특수문자 조합)
  - 변경 주기 강제 (password_changed_at 필드)
  - 이전 N개 비밀번호 재사용 금지 (password_history 테이블)
  - 로그인 실패 시 계정 잠금 (failed_attempts + locked_until)

- [ ] **MFA - TOTP**
  - TOTP 시크릿 생성 + 암호화 저장
  - QR 코드 생성 API (`POST /api/auth/mfa/totp/setup`)
  - TOTP 검증 API (`POST /api/auth/mfa/totp/verify`)
  - 복구 코드 생성 및 관리

- [ ] **MFA - 이메일**
  - 인증 코드 생성 (6자리, 5분 TTL, Redis 저장)
  - 이메일 발송 서비스 (aiosmtplib)
  - 이메일 인증 코드 검증 API

- [ ] **서버 등록 및 관리 API**
  - Server 모델 (id, hostname, ip, port, os_type, protocol, status, ...)
  - CRUD API (`/api/assets/servers`)
  - 서버 연결 테스트 API

- [ ] **서버 그룹/태그 관리**
  - ServerGroup 모델 + Tag 모델 (다대다 관계)
  - 그룹/태그 기반 서버 필터링 API

- [ ] **계정 관리 (서버 접속 계정)**
  - ServerAccount 모델 (id, server_id, username, auth_type, encrypted_password/key)
  - User <-> ServerAccount 매핑 테이블
  - 접속 계정 CRUD API

- [ ] **SSH 키 관리**
  - SSH 공개키 등록 API
  - 대상 서버 authorized_keys 배포/회수 자동화

- [ ] **RBAC 기반 접근제어**
  - Role 모델 + Permission 모델 + 매핑 테이블
  - 기본 역할 시드 데이터 (super_admin, admin, operator, viewer)
  - 접근 검증 미들웨어/의존성

- [ ] **접근 정책 엔진 (기본)**
  - Policy 모델 (조건: IP 범위, 대상: 서버 그룹, 효과: allow/deny)
  - 정책 평가 엔진 (deny-first 전략)
  - IP 기반 접근제어

- [ ] **프록시 통합**
  - WebSocket 핸드셰이크 시 JWT 인증 검증
  - RBAC 권한 확인 + 정책 엔진 평가
  - 세션 상태 Redis 저장

### 핵심 코드 구조

```python
# src/sac/auth/models.py
import uuid
from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from sac.core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    mfa_totp_secret: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mfa_totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    mfa_email_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    password_changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    roles: Mapped[list["Role"]] = relationship(secondary="user_roles", back_populates="users")
    password_history: Mapped[list["PasswordHistory"]] = relationship(back_populates="user")


class PasswordHistory(Base):
    __tablename__ = "password_history"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    user: Mapped["User"] = relationship(back_populates="password_history")
```

```python
# src/sac/rbac/models.py
class Role(Base):
    __tablename__ = "roles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False)

    users: Mapped[list["User"]] = relationship(secondary="user_roles", back_populates="roles")
    permissions: Mapped[list["Permission"]] = relationship(secondary="role_permissions", back_populates="roles")


class Permission(Base):
    __tablename__ = "permissions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resource_type: Mapped[str] = mapped_column(String(50))   # "server", "server_group"
    resource_id: Mapped[str | None] = mapped_column(String(255), nullable=True)  # null = 전체
    action: Mapped[str] = mapped_column(String(50))           # "connect", "manage", "view_logs"

    roles: Mapped[list["Role"]] = relationship(secondary="role_permissions", back_populates="permissions")
```

```python
# src/sac/auth/jwt.py
from datetime import datetime, timedelta
import jwt
from sac.config import settings

ACCESS_TOKEN_EXPIRE = timedelta(minutes=15)
REFRESH_TOKEN_EXPIRE = timedelta(days=7)


def create_access_token(user_id: str, roles: list[str]) -> str:
    payload = {
        "sub": user_id,
        "roles": roles,
        "type": "access",
        "exp": datetime.utcnow() + ACCESS_TOKEN_EXPIRE,
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm="RS256")


def create_refresh_token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "type": "refresh",
        "exp": datetime.utcnow() + REFRESH_TOKEN_EXPIRE,
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm="RS256")
```

### 완료 게이트

| 검증 항목 | 합격 기준 |
|---|---|
| 인증 흐름 | 로그인 → MFA 검증 → JWT 발급 → API 접근 정상 |
| 비밀번호 정책 | 복잡도, 재사용 금지, 계정 잠금 동작 |
| RBAC | 역할별 접근 제한 동작 |
| 프록시 통합 | 인증 + 권한 확인 후에만 세션 생성 |
| 정책 엔진 | IP 기반 접근 차단 동작 |

---

## Phase B1-3: 감사 로깅 + 세션 관리 완성 + 통합

> 구현 계획: [implement_plan_20260327_003_C5M8W2.md](implement_plan_20260327_003_C5M8W2.md)
> 목표: 모든 접근과 명령어를 기록하여 컴플라이언스 요건 충족. MVP 완성.
> 선행 조건: Phase B1-2 완료
> 완료 기준: 누가, 언제, 어디에, 무엇을 했는지 모든 감사 추적 가능

### Todo

- [ ] **접근 로그**
  - AccessLog 모델 (user_id, server_id, action, result, ip_address, timestamp)
  - Append-Only 테이블 설계 (PostgreSQL TRIGGER로 UPDATE/DELETE 차단)
  - 모든 인증 시도(성공/실패) 자동 기록 미들웨어
  - 프록시 세션 시작/종료 이벤트 기록

- [ ] **명령어 로깅**
  - CommandLog 모델 (session_id, command, timestamp)
  - SSH/Telnet 프록시 스트림에서 명령어 캡처 로직
  - 명령어 파싱 (Enter 키 기준 명령어 단위 분리)

- [ ] **유휴 세션 타임아웃 고도화**
  - WebSocket 하트비트 메커니즘 (ping/pong)
  - 설정 가능한 타임아웃 값 (기본 15분)
  - 타임아웃 경고 → 세션 종료 → 감사 로그 기록

- [ ] **프로토콜 터널링 (HTTPS 443 통합)**
  - Uvicorn TLS 설정 또는 Nginx 리버스 프록시
  - WebSocket 경로 라우팅 (`/ws/ssh/`, `/ws/rdp/`, `/ws/telnet/`)
  - REST API 경로 (`/api/...`)
  - CORS 설정

- [ ] **로그 조회 API**
  - 접근 로그 조회 (필터: 사용자, 서버, 기간, 결과)
  - 명령어 로그 조회 (필터: 세션, 키워드, 기간)
  - 페이지네이션 + 정렬

- [ ] **통합 테스트**
  - E2E: 로그인 → 서버 접속 → 명령어 실행 → 로그 확인
  - 보안: 인증 우회 시도, 권한 없는 서버 접속 시도
  - 성능: 동시 10세션 안정성 확인

### 핵심 코드 구조

```python
# src/sac/audit/models.py — Append-Only 감사 로그
class AccessLog(Base):
    __tablename__ = "access_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    server_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("servers.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(50))     # "login", "login_failed", "session_start", "session_end"
    result: Mapped[str] = mapped_column(String(20))      # "success", "failure", "denied"
    detail: Mapped[str | None] = mapped_column(String(500), nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45))  # IPv6 대응
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, index=True)


class CommandLog(Base):
    __tablename__ = "command_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(50), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    server_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("servers.id"))
    command: Mapped[str] = mapped_column(String(4000))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, index=True)
```

```sql
-- Alembic 마이그레이션에서 Append-Only TRIGGER 생성
CREATE OR REPLACE FUNCTION prevent_modify_audit_log()
RETURNS TRIGGER AS $$
BEGIN
  RAISE EXCEPTION 'Audit logs are append-only. UPDATE and DELETE are prohibited.';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER access_logs_no_modify
  BEFORE UPDATE OR DELETE ON access_logs
  FOR EACH ROW EXECUTE FUNCTION prevent_modify_audit_log();

CREATE TRIGGER command_logs_no_modify
  BEFORE UPDATE OR DELETE ON command_logs
  FOR EACH ROW EXECUTE FUNCTION prevent_modify_audit_log();
```

### 완료 게이트 (Backend MVP 완성)

| 검증 항목 | 합격 기준 |
|---|---|
| 감사 로그 | 모든 인증 시도, 세션 시작/종료, 명령어 실행 기록됨 |
| Append-Only | UPDATE/DELETE 시도 시 에러 발생 확인 |
| 유휴 타임아웃 | 설정 시간 경과 후 자동 세션 종료 + 로그 |
| HTTPS 통합 | 단일 포트(443)에서 WebSocket + REST API 서빙 |
| E2E | 전체 흐름 통합 테스트 통과 |

---

## Phase B2: 핵심 강화

> 구현 계획: [implement_plan_20260327_004_D7N3Q8.md](implement_plan_20260327_004_D7N3Q8.md)
> 목표: 세션 녹화, 명령어 필터링, 실시간 모니터링 등 보안 강화 기능 추가.
> 선행 조건: Phase B1-3 완료 (Backend MVP)
> 완료 기준: 세션 녹화/재생, 명령어 차단, 관리자 실시간 감시 동작

### Todo

- [ ] **세션 녹화 (텍스트/영상)**
  - SSH/Telnet: asciicast v2 형식 저장
  - RDP: guacd 세션 녹화 기능 활용
  - 녹화 파일 저장 경로 관리 (로컬 + NFS)
  - 녹화 정책 관리 (저장 위치, 보관 기간, 자동 삭제 스케줄러)

- [ ] **세션 재생 API (관리자 전용)**
  - 녹화 파일 목록 조회 API
  - 녹화 파일 스트리밍 재생 API
  - 관리자 권한 검증

- [ ] **명령어 필터링 (화이트/블랙리스트)**
  - CommandFilter 모델 (pattern, type, action: block/warn)
  - 기본 위험 명령어 시드 (`rm -rf /`, `dd if=`, `mkfs`, `shutdown`, ...)
  - 프록시 레이어 실시간 명령어 매칭
  - 차단 시 사용자 알림 + 감사 로그
  - 필터 관리 API (CRUD)

- [ ] **임시 권한 상승 (SAC 프록시 sudo 제어)**
  - EscalationRequest 모델 (requester, session_id, reason, status, approver, approved_until)
  - `!escalate --reason "사유"` 프록시 스트림 인터셉트
  - 관리자 승인/거부 API
  - Redis 세션별 sudo 허용 상태 (TTL 자동 만료)
  - sudo 명령어 필터 연동

- [ ] **실시간 세션 모니터링 + 강제 종료**
  - 관리자용 WebSocket 엔드포인트 (활성 세션 피드)
  - 세션 화면 미러링 (관리자 실시간 관찰)
  - 세션 강제 종료 API (`DELETE /api/sessions/{session_id}`)
  - Redis Pub/Sub 기반 세션 이벤트 브로드캐스트

- [ ] **시간 기반 접근제어**
  - 정책 엔진에 시간 조건 추가 (weekday 09:00-18:00 등)
  - 시간대(timezone) 처리

- [ ] **파일 전송 (Web SFTP)**
  - asyncssh SFTP 클라이언트 프록시
  - 파일 업로드/다운로드 REST API
  - 파일 전송 크기 제한
  - 파일 전송 로그

- [ ] **로그 무결성 보장**
  - 체인 해싱 (각 엔트리에 이전 해시 포함)
  - 주기적 무결성 검증 배치
  - 무결성 위반 시 알림

- [ ] **실시간 알림 시스템**
  - 이벤트 트리거 (정책 위반, 강제 종료, 권한 상승 요청 등)
  - 이메일 알림 (aiosmtplib)
  - Webhook 알림 (httpx)
  - 알림 설정 관리 API

### 완료 게이트

| 검증 항목 | 합격 기준 |
|---|---|
| 세션 녹화 | SSH/RDP 세션 녹화 저장 + 재생 동작 |
| 명령어 필터링 | 블랙리스트 명령어 차단 + 로그 기록 |
| 권한 상승 | `!escalate` 요청 → 관리자 승인 → sudo 허용 → 만료 |
| 실시간 모니터링 | 관리자가 활성 세션 관찰 + 강제 종료 동작 |
| SFTP | 브라우저에서 파일 업/다운로드 + 로그 기록 |

---

## Phase B3: 엔터프라이즈 기능

> 구현 계획: [implement_plan_20260327_005_E2T6J4.md](implement_plan_20260327_005_E2T6J4.md)
> 목표: SSO, 승인 워크플로우, 비밀번호 볼트, SIEM으로 엔터프라이즈 운영 환경 지원.
> 선행 조건: Phase B2 완료

### Todo

- [ ] **SSO 연동 (LDAP/AD/SAML/OIDC)**
  - LDAP/Active Directory 인증 연동
  - SAML 2.0 Service Provider 구현
  - OIDC Relying Party 구현
  - SSO 사용자 자동 프로비저닝 (LDAP 그룹 → SAC Role 매핑)

- [ ] **승인 워크플로우**
  - ApprovalRequest 모델 (type, requester, approver, status, reason)
  - 웹 기반 승인/거부 API
  - CLI 기반 승인 (`sac-cli escalate approve --request-id <id>`)
  - 승인 알림 + 감사 로그

- [ ] **비밀번호 볼트 + 자동 로테이션**
  - 서버 계정 비밀번호 암호화 저장 (AES-256-GCM)
  - 자동 로테이션 (SSH → passwd 자동 실행)
  - 로테이션 스케줄 관리 + 실패 알림

- [ ] **SIEM 연동 (ElasticSearch)**
  - 감사 로그 → ES 실시간 전송
  - 로그 포맷 표준화 (CEF/JSON)
  - 연동 설정 관리 API

- [ ] **감사 리포트 자동 생성**
  - 정기 리포트 템플릿 (일간/주간/월간)
  - PDF/Excel 생성 엔진
  - 리포트 조회/다운로드 API

### 완료 게이트

| 검증 항목 | 합격 기준 |
|---|---|
| SSO | LDAP/SAML/OIDC 중 1개 이상 인증 동작 |
| 승인 워크플로우 | 요청 → 승인 → 권한 적용 전체 흐름 |
| 비밀번호 볼트 | 암호화 저장 + 자동 로테이션 동작 |
| SIEM | ES로 로그 전송 확인 |
| 리포트 | PDF 리포트 자동 생성 + 다운로드 |

---

## Phase B4: 고도화 (별도 요청 시에만 구현)

> 구현 계획: [implement_plan_20260327_008_H3P5Y9.md](implement_plan_20260327_008_H3P5Y9.md)
> idea.md Phase 4와 동일. 상세 계획은 Phase B3 완료 후 수립.

- [ ] MFA - SMS 인증 추가
- [ ] 인증서 기반 인증 (X.509)
- [ ] 이상 접근 탐지 (비정상 패턴)
- [ ] 알림 채널 확장 (Slack 등)
- [ ] REST API 고도화 + API 키 관리
- [ ] HA(고가용성) 구성
- [ ] 대규모 환경 성능 최적화
- [ ] 퍼블릭 클라우드(AWS/GCP/Azure) 지원
- [ ] LLM 연동 (정책 위반 분석, 대화형 자동화)
