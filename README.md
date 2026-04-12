# SAC — Secure Access Controller

온프레미스 / 프라이빗 클라우드 환경의 서버 접근을 중앙에서 통제·감사·관리하는 시스템.
SSH/Telnet(CLI) 및 RDP(GUI) 접속을 웹 브라우저에서 통합 제공하며, 별도 클라이언트 설치가 필요 없다.

## 아키텍처

```
┌─────────────┐     HTTPS/WSS      ┌──────────────────────┐
│  Web Browser │ ◄──────────────── │   Nginx (Reverse Proxy)│
│  (React SPA) │                   └──────────┬───────────┘
└─────────────┘                               │
                                    ┌─────────┴─────────┐
                                    │  FastAPI Backend   │
                                    │  (Python 3.12+)    │
                                    └──┬─────┬──────┬───┘
                                       │     │      │
                                 ┌─────┘     │      └─────┐
                                 ▼           ▼            ▼
                            PostgreSQL    Redis       guacd
                            (DB)         (Cache)     (RDP Proxy)
```

## 기술 스택

| 계층 | 기술 |
|------|------|
| Backend | Python 3.12+, FastAPI, SQLAlchemy, Alembic |
| Frontend | React 19, TypeScript, Vite 8, Ant Design 6 |
| Database | PostgreSQL |
| Cache | Redis |
| WebRDP | Apache Guacamole (`guacd` 데몬 + `guacamole-common-js`) |
| WebSSH/Telnet | paramiko / telnetlib + WebSocket, xterm.js |
| 인증 | JWT + Refresh Token, MFA (TOTP + 이메일) |
| 배포 | Docker Compose |

## 프로젝트 구조

```
sacController/
├── src/sac/              # Backend 소스
│   ├── app.py            # FastAPI 앱 엔트리
│   ├── config.py         # 설정
│   ├── auth/             # 인증 (JWT, MFA, SSO)
│   ├── rbac/             # 역할 기반 접근 제어
│   ├── assets/           # 서버·계정 관리
│   ├── proxy/            # SSH/Telnet/RDP 프록시
│   ├── audit/            # 감사 로그, 세션 녹화
│   ├── policy/           # 명령어 필터, 접근 정책
│   ├── vault/            # 비밀번호 볼트
│   ├── alert/            # 알림
│   ├── workflow/         # 승인 워크플로우
│   └── core/             # 공통 유틸리티
├── frontend/             # React SPA (별도 README 참고)
├── docker/               # Docker 설정
│   ├── docker-compose.yml
│   ├── Dockerfile
│   └── nginx.conf
├── alembic/              # DB 마이그레이션
├── tests/                # Backend 테스트
├── pyproject.toml        # Python 의존성 (uv)
└── uv.lock               # Lock 파일
```

## 시작하기

### 사전 요구사항

- Python 3.12+
- Node.js 20+
- PostgreSQL, Redis
- [uv](https://docs.astral.sh/uv/) (Python 패키지 관리)

### Backend

```bash
uv sync                    # 의존성 설치 + 가상환경 생성
uv run alembic upgrade head # DB 마이그레이션
uv run uvicorn src.sac.app:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev                # http://localhost:5173
```

### Docker

```bash
cd docker
docker compose up -d
```

## 테스트

```bash
# Backend
uv run pytest

# Frontend 단위 테스트
cd frontend && npm test

# Frontend E2E 테스트
cd frontend && npm run test:e2e
```

## 패키지 관리

- **Backend**: `uv` 전용 (`pip`, `poetry` 등 사용 금지)
- **Frontend**: `npm`

## 컴플라이언스

ISMS-P, 개인정보보호법 (접근 기록 최소 12개월 보관), 전자금융감독규정, ISO 27001, NIST SP 800-53
