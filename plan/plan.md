# SAC (Secure Access Controller) - 구현 계획서

> 작성일: 2026-03-27
> 기반 문서: Document/idea.md (기능 정의서), plan/research.md (기술 리서치)
> 최종 점검일: 2026-03-29

### 전체 진행 현황

| Phase | 설명 | 상태 | 완료일 |
|-------|------|------|--------|
| B1-1 | 인프라 + 프록시 POC | ✅ 완료 | 2026-03-27 |
| B1-2 | 인증 + 자산 + RBAC | ✅ 완료 | 2026-03-27 |
| B1-3 | 감사 로깅 + 통합 (MVP) | ✅ 완료 | 2026-03-27 |
| F1 | MVP Frontend | ✅ 완료 | 2026-03-27 |
| B2 | 핵심 강화 | ✅ 완료 | 2026-03-27 |
| F2 | 강화 Frontend | ✅ 완료 | 2026-03-27 |
| B3 | 엔터프라이즈 | ✅ 완료 | 2026-03-27 |
| F3 | 엔터프라이즈 Frontend | ✅ 완료 | 2026-03-28 |
| **Backend 테스트** | **T1~T5** — [walkthrough](walkthrough_20260330_T1T5_BACKEND.md) | **✅ 완료** | **2026-03-30** |
| **Backend 리뷰** | **B1-1~B3 통합** — [review](review_20260330_BACKEND_ALL.md) · [recheck](review_20260330_BACKEND_CRITICAL_RECHECK.md) | **✅ Review Complete** | **2026-03-30** |
| **FD1** | **Session Audit Trails UI 리디자인** — [implement_plan](implement_plan_20260330_010_R5K2N8.md) · [walkthrough](walkthrough_20260330_010_R5K2N8.md) · [review](review_20260330_010_R5K2N8.md) · [fix-walkthrough](walkthrough_20260330_010_R5K2N8_review_fix.md) | **✅ Review Complete** | **2026-03-30** |
| **Frontend 테스트 TF1** | **테스트 인프라 + 단위 테스트** — [implement_plan](implement_plan_20260330_011_T7F3K9.md) · [walkthrough](walkthrough_20260331_011_T7F3K9.md) | **✅ 완료** | **2026-03-31** |
| **Frontend 테스트 TF1-remaining** | **잔여 컴포넌트 단위 테스트** — [implement_plan](implement_plan_20260331_012_P9W2R4.md) · [walkthrough](walkthrough_20260331_012_P9W2R4.md) | **✅ 완료** | **2026-03-31** |
| **Frontend 테스트 TF2** | **Playwright E2E 테스트** — [implement_plan](implement_plan_20260331_013_Q6T8V1.md) · [walkthrough](walkthrough_20260331_013_Q6T8V1.md) | **✅ 완료** | **2026-03-31** |
| **Frontend 테스트 TF3** | **Playwright E2E 전체 통합 테스트 (112개)** — [walkthrough](walkthrough_20260401_015_W8K4N6.md) | **✅ 완료** | **2026-04-01** |
| B4/F4 | 고도화 | ⬜ 별도 요청 시 | — |

> **다음 단계**: 테스트 인프라 구축 (Phase T1) → [plan-test.md](plan-test.md) 참조

---

## 1. Phase 분리 전략

### 선택 전략: Risk-first + Dependency-first 복합 전략

#### Risk-first를 주 축으로 선택한 근거

1. **Guacamole 프로토콜 Python 구현**이 프로젝트 실현 가능성을 좌우하는 최대 불확실성 요소. RDP 지원이 성립하지 않으면 핵심 요구사항 자체가 무너진다.
2. **WebSocket 양방향 프록시**의 안정성이 검증되지 않은 상태에서 상위 기능을 구현하면 재작업 위험이 크다.
3. 1인 개발 체제에서 **실패를 빨리(Fail Fast)** 발견하는 것이 최우선.

#### Dependency-first를 보조 축으로 적용한 근거

1. 각 Phase 내부에서 기술적 의존 관계가 명확: 인프라 → DB 모델 → API → 프록시 → 감사.
2. Phase 간에도 선후 관계 존재: 인증 없이 접근제어 불가, 프록시 없이 세션 녹화 불가.

#### Incremental Delivery 제약 조건

각 Phase 완료 시점에 **독립적으로 배포 가능한 상태**를 목표로 한다.

---

## 2. Phase 흐름 개요

```
[Backend]                                 [Frontend]

Phase B1-1: 인프라 + 프록시 POC
  │  ← 가장 큰 불확실성 먼저 해소
  ▼
Phase B1-2: 인증 + 자산 + RBAC
  │  ← 검증된 프록시 위에 접근제어
  ▼
Phase B1-3: 감사 로깅 + 통합 (MVP)
  │                                        Phase F1: MVP Frontend ──┐
  ▼                                          │  로그인/MFA, 대시보드, │
Phase B2: 핵심 강화                           │  WebSSH/RDP, 권한관리  │
  │  ← 세션 녹화, 명령어 필터,               ▼                       │
  │    권한 상승, 실시간 모니터링        Phase F2: 강화 Frontend     │
  ▼                                          │  녹화 재생, 모니터링,  │
Phase B3: 엔터프라이즈                        │  필터 관리, SFTP       │
  │  ← SSO, 워크플로우, 볼트, SIEM          ▼                       │
  ▼                                     Phase F3: 엔터프라이즈 FE   │
Phase B4: 고도화 (별도 요청 시)          Phase F4: 고도화 FE         │
```

> **개발 순서**: 각 Phase에서 **Backend 완료 → Frontend 착수** (idea.md 원칙 준수)

---

## 3. 핵심 기술 결정 및 트레이드오프

### 3.1 웹 프레임워크: FastAPI

| 평가 항목 | FastAPI | Django + Channels | Litestar |
|---|---|---|---|
| 비동기 WebSocket 네이티브 | O | 부분적 | O |
| OpenAPI 자동 생성 | O | X | O |
| 생태계/커뮤니티 | 매우 큼 | 가장 큼 | 작음 |
| 학습 곡선 | 낮음 | 중간 | 중간 |

**결정**: FastAPI. WebSocket 프록시가 핵심인 본 프로젝트에서 비동기 네이티브 지원과 1인 개발 생산성이 결정적.

**트레이드오프**: Django의 성숙한 Admin/Auth를 포기하나, SAC의 인증/인가가 Django 기본을 넘어서므로 어차피 커스텀 구현 필요.

### 3.2 ORM: SQLAlchemy 2.0 (async) + Alembic

비동기 지원(asyncpg), 성숙한 마이그레이션(Alembic), 복잡한 RBAC 다대다 관계 표현에 적합.

### 3.3 Guacamole 연동: pyguacamole 평가 → 자체 구현 대비

`pyguacamole` 비동기 미지원·기능 부족 시 Guacamole 프로토콜 스펙 기반 최소 자체 구현. Phase B1-1에서 조기 판단.

### 3.4 SSH 프록시: asyncssh 우선

전체 아키텍처가 asyncio 기반이므로 네이티브 비동기 SSH가 자연스러움. 호환성 문제 시 paramiko로 폴백. Phase B1-1 POC에서 검증.

### 3.5 비밀번호 해싱: argon2id

OWASP 2024 기준 1순위 권장. bcrypt 대비 GPU/ASIC 공격에 더 강함.

### 3.6 Frontend 프레임워크: React + TypeScript 확정

Xterm.js + guacamole-common-js 통합 레퍼런스가 가장 풍부하고, 관리 콘솔 UI 라이브러리(Ant Design) 품질이 우수하며, 장기 유지보수 인력 풀이 가장 넓어 React + TypeScript로 확정.

| 항목 | 선택 |
|---|---|
| 프레임워크 | React + TypeScript |
| 빌드 | Vite |
| 라우팅 | React Router v7 |
| 서버 상태 | TanStack Query (React Query) |
| 클라이언트 상태 | Zustand |
| UI 컴포넌트 | Ant Design 5 |
| HTTP | Axios + TanStack Query |

---

## 4. Phase 간 의존성

```
✅ Phase B1-1 (인프라 + 프록시 POC) — [implement_plan](implement_plan_20260327_001_B1K7P3.md) | [walkthrough](walkthrough_20260327_001_B1K7P3.md)
    │  산출물: Docker 환경, DB/Redis, 프록시 WebSocket 엔드포인트
    ▼
✅ Phase B1-2 (인증 + 자산 + RBAC) — [implement_plan](implement_plan_20260327_002_A9R2X5.md) | [walkthrough](walkthrough_20260327_002_A9R2X5.md)
    │  산출물: JWT 인증, User/Role/Server CRUD, 프록시 접근제어
    ▼
✅ Phase B1-3 (감사 로깅 + 통합) — [implement_plan](implement_plan_20260327_003_C5M8W2.md) | [walkthrough](walkthrough_20260327_003_C5M8W2.md)
    │  산출물: Append-Only 감사 로그, HTTPS 터널링, MVP 완성
    │
    ├──────────────────────────────────▶ ✅ Phase F1 (MVP Frontend) — [implement_plan](implement_plan_20260327_006_F4H9K1.md) | [walkthrough](walkthrough_20260327_006_F4H9K1.md)
    ▼
✅ Phase B2 (핵심 강화) — [implement_plan](implement_plan_20260327_004_D7N3Q8.md) | [walkthrough](walkthrough_20260327_004_D7N3Q8.md)
    │  [병렬 가능] 세션 녹화, 명령어 필터, 모니터링, 파일 전송, 알림
    │  [순차 필수] 명령어 필터링 → 임시 권한 상승
    │
    ├──────────────────────────────────▶ ✅ Phase F2 (강화 Frontend) — [implement_plan](implement_plan_20260327_007_G8L2V6.md) | [walkthrough](walkthrough_20260327_007_G8L2V6.md)
    ▼
✅ Phase B3 (엔터프라이즈) — [implement_plan](implement_plan_20260327_005_E2T6J4.md) | [walkthrough](walkthrough_20260327_005_E2T6J4.md)
    │  [대부분 독립적] SSO, 워크플로우, 볼트, SIEM, 리포트
    │
    ├──────────────────────────────────▶ ✅ Phase F3 (엔터프라이즈 FE) — [implement_plan](implement_plan_20260327_009_J6W4M7.md) | [walkthrough](walkthrough_20260328_009_J6W4M7.md)
    ▼
Phase B4 / F4 (고도화) — 별도 요청 시 — [implement_plan](implement_plan_20260327_008_H3P5Y9.md)
```

---

## 5. 프로젝트 디렉터리 구조

```
saccontroller/
├── main.py                         # uvicorn 엔트리포인트
├── pyproject.toml
├── uv.lock
├── .python-version                 # Python 3.12
├── .gitignore
├── .env.example
├── CLAUDE.md
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/
├── src/
│   └── sac/
│       ├── __init__.py
│       ├── app.py                  # FastAPI 앱 팩토리
│       ├── config.py               # Pydantic Settings
│       ├── core/
│       │   ├── database.py         # async SQLAlchemy 엔진
│       │   ├── redis.py            # async Redis 클라이언트
│       │   ├── security.py         # 암호화 유틸리티
│       │   ├── dependencies.py     # FastAPI 공통 의존성
│       │   └── exceptions.py
│       ├── auth/
│       │   ├── models.py
│       │   ├── schemas.py
│       │   ├── service.py
│       │   ├── jwt.py
│       │   ├── mfa.py
│       │   ├── password_policy.py
│       │   └── router.py
│       ├── rbac/
│       │   ├── models.py
│       │   ├── service.py
│       │   └── router.py
│       ├── assets/
│       │   ├── models.py
│       │   ├── service.py
│       │   └── router.py
│       ├── proxy/
│       │   ├── ssh.py
│       │   ├── telnet.py
│       │   ├── rdp.py
│       │   ├── guacamole.py
│       │   └── session.py
│       ├── audit/
│       │   ├── models.py
│       │   ├── service.py
│       │   └── router.py
│       └── policy/
│           ├── models.py
│           ├── engine.py
│           └── router.py
├── frontend/                       # Phase F1에서 생성
│   └── React + TypeScript + Vite
├── tests/
│   ├── conftest.py
│   ├── test_auth/
│   ├── test_rbac/
│   ├── test_assets/
│   ├── test_proxy/
│   ├── test_audit/
│   └── test_policy/
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── Document/
│   └── idea.md
└── plan/
    ├── research.md
    ├── plan.md                     # 이 파일 (전략/의사결정/개요)
    ├── plan-backend.md             # Backend Phase별 상세 구현 계획
    └── plan-frontend.md            # Frontend Phase별 상세 구현 계획
```

---

## 6. 핵심 의존성 요약

### Backend (pyproject.toml)

```toml
[project]
dependencies = [
    # 웹 프레임워크
    "fastapi>=0.115",
    "uvicorn[standard]>=0.34",
    # 데이터베이스
    "sqlalchemy[asyncio]>=2.0",
    "asyncpg>=0.30",
    "alembic>=1.14",
    # 캐시
    "redis[hiredis]>=5.2",
    # 인증/보안
    "argon2-cffi>=23.1",
    "pyjwt[crypto]>=2.10",
    "pyotp>=2.9",
    "qrcode[pil]>=8.0",
    "cryptography>=44.0",
    # SSH 프록시
    "asyncssh>=2.18",
    # 이메일
    "aiosmtplib>=3.0",
    # 유틸리티
    "pydantic-settings>=2.7",
    "python-multipart>=0.0.18",
]

[dependency-groups]
dev = [
    "pytest>=8.3",
    "pytest-asyncio>=0.25",
    "httpx>=0.28",
    "ruff>=0.9",
    "mypy>=1.14",
]
```

> `pyguacamole` 포함 여부는 Phase B1-1 POC에서 평가 후 결정.

### Frontend (React + TypeScript)

| 라이브러리 | 용도 |
|---|---|
| `react` + `react-dom` | UI 프레임워크 |
| `typescript` | 타입 안전성 |
| `vite` | 빌드 도구 |
| `react-router` v7 | SPA 라우팅 |
| `@tanstack/react-query` | 서버 상태 관리 |
| `zustand` | 클라이언트 상태 관리 |
| `antd` v5 | UI 컴포넌트 (관리 콘솔) |
| `axios` | HTTP 클라이언트 |
| `@xterm/xterm` v5.x | WebSSH/Telnet 터미널 렌더링 |
| `@xterm/addon-fit` | 터미널 자동 크기 조정 |
| `guacamole-common-js` | RDP 화면 렌더링 |
