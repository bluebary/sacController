# SAC (Secure Access Controller) - 심층 기술 리서치

> 작성일: 2026-03-27
> 대상: idea.md 기능 정의서 기반 코드베이스 분석 및 구현 전략 도출

---

## 1. 현재 코드베이스 구조 및 상태 분석

### 1.1 프로젝트 초기화 상태

현재 프로젝트는 **초기 스캐폴딩(scaffolding) 단계**로, 실제 비즈니스 로직은 전혀 구현되어 있지 않다. 존재하는 파일과 그 세부 내역을 정밀하게 분석한 결과는 다음과 같다:

| 파일/디렉터리 | 상태 | 세부 분석 |
|---|---|---|
| `main.py` | 플레이스홀더 | `main()` 함수가 "Hello from saccontroller!" 출력만 수행. 엔트리포인트 구조만 존재하며 어떠한 프레임워크 초기화, 설정 로드, 서버 기동 코드도 없음 |
| `pyproject.toml` | 최소 구성 | 프로젝트명 `saccontroller`, 버전 `0.1.0`, Python `>=3.12` 요구. **런타임/개발 의존성 모두 비어 있음** (`dependencies = []`). 빌드 시스템, 스크립트 엔트리포인트, 테스트 설정 등 미정의 |
| `.python-version` | 설정 완료 | Python 3.12로 고정. uv가 이 파일을 참조하여 인터프리터 버전을 결정함 |
| `uv.lock` | 동기화됨 | `pyproject.toml`과 일치하는 최소 lock 상태. saccontroller 자체만 editable source로 등록 |
| `.gitignore` | 기본 구성 | `__pycache__/`, `*.py[oc]`, `build/`, `dist/`, `*.egg-info`, `.venv` 제외 |
| `.venv/` | 자동 생성 | uv sync에 의해 생성된 Python 3.12 가상환경. Git에서 제외됨 |
| `Document/idea.md` | 기능 정의서 | 378줄의 상세 기능 정의서. 7개 핵심 기능 영역, 4단계 개발 계획, 보안/컴플라이언스 요구사항 포함 |
| `CLAUDE.md` | AI 가이드 | idea.md 기반으로 생성된 개발 가이드. 기술 스택, 패키지 규칙, 아키텍처 요약 포함 |

### 1.2 Git 이력

- **커밋 이력 없음**: 모든 파일이 untracked 상태(`??`). 초기 커밋이 아직 이루어지지 않은 완전한 신규 프로젝트
- **원격 저장소 미설정**: `.git/config`에 remote 정의가 없음

### 1.3 재사용 가능한 코드 및 패턴

현 시점에서 재사용 가능한 기존 코드는 **존재하지 않는다**. 그러나 다음 구조적 요소는 유지하여 발전시킬 수 있다:

- **`pyproject.toml` 기반 프로젝트 관리**: uv 전용 워크플로우가 이미 구축되어 있으므로 의존성 추가만 하면 됨
- **`main.py` 엔트리포인트**: 향후 FastAPI/ASGI 서버 기동 코드의 진입점으로 확장 가능
- **Python 3.12 고정**: 최신 Python 기능(타입 힌트 개선, `match` 문, `ExceptionGroup` 등) 활용 가능

---

## 2. idea.md 기능 요구사항 심층 분석

### 2.1 기능 영역별 복잡도 평가

idea.md에 정의된 7개 핵심 기능 영역을 기술적 복잡도, 외부 의존성, 보안 민감도 관점에서 심층 분석한다.

#### 2.1.1 인증 (Authentication) - 복잡도: 높음

**기술적 인트리케이시(intricacies)**:

- **로컬 계정 + MFA (TOTP + 이메일)**: 단순 ID/PW를 넘어 TOTP 시크릿 관리(암호화 저장, QR 코드 생성, 시간 동기화 허용 오차), 이메일 발송 인프라(SMTP 설정 또는 외부 이메일 서비스), 인증 코드 TTL 관리가 필요
- **비밀번호 정책 엔진**: 복잡도 규칙(길이, 특수문자, 대소문자 혼합), 변경 주기 강제, 이전 N개 비밀번호 재사용 금지(해시 이력 저장), 계정 잠금 정책(실패 횟수 기반)
- **SSH 키 관리 자동화**: 사용자가 등록한 공개키를 대상 서버의 `~/.ssh/authorized_keys`에 배포하고, 키 회수 시 삭제하는 메커니즘 필요. 서버 접속을 위한 SAC 서비스 계정의 SSH 키도 별도 관리 필수
- **JWT 토큰 체계**: Access Token(짧은 만료) + Refresh Token(긴 만료) 이중 구조. Refresh Token 로테이션, 블랙리스트(Redis 기반 즉시 무효화) 고려

**핵심 의존성**: `argon2-cffi` 또는 `bcrypt` (비밀번호 해싱), `pyotp` (TOTP), `pyjwt` 또는 `python-jose` (JWT), SMTP 라이브러리

#### 2.1.2 인가 (Authorization) - 복잡도: 매우 높음

**기술적 인트리케이시**:

- **RBAC 모델 설계**: User → Role → Permission 3단계 매핑에서, Permission은 "어떤 서버 그룹에 대해 어떤 작업(접속/명령어/파일전송)을 할 수 있는가"로 세분화. 다중 역할 할당, 역할 상속(hierarchy), 서버 그룹 단위 일괄 적용 등 정교한 모델 필요
- **명령어 필터링**: 프록시 레이어에서 실시간으로 명령어 스트림을 파싱해야 함. 단순 문자열 매칭이 아닌, 파이프(`|`), 리다이렉션(`>`), 명령어 연결(`;`, `&&`, `||`), 별명(alias), 변수 치환(`$()`) 등을 고려한 정교한 파서 필요. 이는 보안상 매우 도전적인 영역
- **SAC 프록시 레벨 sudo 제어**: 서버의 sudoers를 수정하지 않고 프록시에서 `sudo` 명령 자체를 차단/허용하는 방식. 세션별 상태를 Redis에서 관리하며, 시간 기반 자동 만료 처리

**핵심 리스크**: 명령어 필터링 우회 가능성이 가장 큰 보안 위험. 인코딩, 이스케이프, heredoc, 스크립트 실행 등 다양한 우회 기법에 대한 방어가 필요

#### 2.1.3 세션 관리 (Session Management) - 복잡도: 매우 높음

**기술적 인트리케이시**:

- **WebSSH/Telnet 프록시**: Python 백엔드가 WebSocket으로 브라우저(Xterm.js)와 통신하면서, 동시에 `paramiko`(SSH) 또는 `telnetlib`(Telnet)으로 대상 서버와 통신하는 **양방향 프록시** 구현 필요. 각 세션은 독립적인 비동기 스트림 처리 요구
- **WebRDP (Guacamole 연동)**: SAC 백엔드가 `guacd` 데몬과 Guacamole 프로토콜(`guacamole-protocol`)로 통신해야 함. Java 기반 `guacamole-client`를 Python으로 대체하므로, Guacamole 프로토콜의 핸드셰이크, 명령어 구조, 이미지 스트리밍을 직접 구현해야 하는 상당한 작업량 발생
- **프로토콜 터널링 (HTTPS 443 통합)**: WebSocket(SSH/Telnet)과 Guacamole 스트림(RDP) 모두를 단일 HTTPS 포트에서 서빙. WebSocket 업그레이드와 일반 HTTP API를 같은 서버에서 라우팅
- **세션 녹화**: SSH/Telnet은 텍스트 스트림(asciinema 형식), RDP는 Guacamole의 세션 녹화 기능 활용. 저장 위치(로컬/NFS/S3), 보관 기간 기반 자동 삭제, 녹화 파일 크기 관리
- **유휴 세션 타임아웃**: 브라우저 탭 비활성(visibility API) + WebSocket 하트비트 기반 감지. 네트워크 끊김과 유휴 상태를 구분하는 로직 필요

**핵심 리스크**: Guacamole 프로토콜의 Python 구현체 부재가 가장 큰 기술적 도전. `guacamole-client`의 Java 코드를 참고하여 Python으로 프로토콜 핸들러를 작성해야 할 수 있음

#### 2.1.4 감사 및 로깅 (Audit & Logging) - 복잡도: 중간

**기술적 인트리케이시**:

- **Append-Only 로그**: 데이터베이스 레벨에서 UPDATE/DELETE를 금지하는 구조 필요. PostgreSQL의 트리거 또는 별도 감사 테이블 + Row-Level Security 활용
- **로그 무결성**: 각 로그 엔트리에 이전 엔트리의 해시를 포함하는 **체인 해싱** 방식 또는 주기적 서명 적용
- **명령어 로깅**: 프록시에서 캡처한 명령어 스트림을 파싱하여 개별 명령어 단위로 구조화 저장. 출력(stdout/stderr)도 함께 기록할지는 정책에 따라 결정
- **컴플라이언스 보관 기간**: 개인정보보호법 기준 최소 12개월 보관. 파티셔닝 또는 아카이빙 전략 필요

#### 2.1.5 자산 관리 (Asset Management) - 복잡도: 중간

- **서버 등록/관리**: IP, 포트, OS 종류, 접속 프로토콜(SSH/Telnet/RDP), 상태 정보 관리
- **사용자→서버 계정 매핑**: SAC 사용자가 특정 서버에 접속할 때 사용할 서버 측 계정(Account) 매핑. 다대다 관계 관리
- **비밀번호 볼트**: 대상 서버 계정의 비밀번호를 암호화 저장(AES-256-GCM 등). 향후 자동 로테이션(서버에 접속하여 비밀번호 변경 자동 실행)

#### 2.1.6 알림 및 정책 (Alert & Policy) - 복잡도: 중간

- **접근 정책 엔진**: 조건(시간, IP, 역할, 서버 그룹)을 조합한 룰 기반 엔진. 정책 평가 순서(우선순위), 충돌 해결 전략(deny-first 또는 allow-first)
- **실시간 알림**: 이벤트 기반 알림 발송. 초기에는 이메일 + Webhook, Phase 4에서 Slack 등 확장

#### 2.1.7 관리 콘솔 (Admin Console) - 복잡도: 중간~높음

- **Frontend 기술 미정**: idea.md에서 Frontend를 "미정"으로 명시. Xterm.js와 `guacamole-common-js`를 통합하는 SPA 프레임워크 선택 필요
- **대시보드**: 실시간 세션 현황, 접속 통계, 알림 요약 등 WebSocket 기반 실시간 업데이트

---

## 3. 기술 스택 심층 분석 및 제약사항

### 3.1 Python 백엔드 프레임워크 선택

idea.md는 "Python"만 명시하고 구체적 웹 프레임워크를 지정하지 않았다. 요구사항을 종합하면:

| 요구사항 | 영향 |
|---|---|
| WebSocket 양방향 프록시 (SSH/Telnet/RDP) | 비동기(async) 지원 필수 |
| REST API (관리 콘솔, 외부 연동) | 표준 HTTP 라우팅 필요 |
| 실시간 세션 모니터링/알림 | WebSocket 서버 사이드 이벤트 필요 |
| 단일 포트(443) 통합 | WebSocket + HTTP 동시 서빙 |
| 1인 개발 | 생산성 높은 프레임워크 |

**가장 적합한 후보**: **FastAPI** (Starlette 기반, async/await 네이티브, WebSocket 지원, OpenAPI 자동 생성, 타입 힌트 기반 검증)

**대안**: Litestar (FastAPI 대비 성능 우수, 그러나 생태계 작음), Django Channels (기존 Django 에코시스템 활용 가능하지만 비동기 지원이 보조적)

### 3.2 Guacamole 프로토콜 Python 구현

가장 중대한 기술적 도전이다. `guacamole-client`(Java)가 수행하는 역할을 Python으로 대체해야 한다:

- **Guacamole 프로토콜 구조**: 길이-접두사(length-prefixed) 기반 텍스트 프로토콜. 명령어 형식은 `<길이>.<명령>,<길이>.<인자1>,<길이>.<인자2>,...;`
- **기존 Python 라이브러리**: `pyguacamole`(비공식)이 존재하나 유지보수 상태 확인 필요. 자체 구현이 필요할 수 있음
- **구현 범위**: 핸드셰이크, 연결 파라미터 전달, 이미지/오디오 스트림 중계, 세션 녹화 연동, 키보드/마우스 입력 전달

### 3.3 데이터베이스 설계 고려사항

PostgreSQL 기반으로 다음 도메인을 커버해야 한다:

- **사용자/역할/권한 도메인**: 다대다 관계 중심, RBAC 모델 정규화
- **자산 도메인**: 서버, 서버 그룹, 태그, 서버 계정
- **세션/감사 도메인**: 대용량 시계열 데이터, Append-Only 제약, 파티셔닝 전략
- **정책 도메인**: 조건부 규칙 저장, JSON 기반 유연한 정책 정의

**ORM 선택**: SQLAlchemy 2.0 (async 지원, 성숙한 생태계) + Alembic (마이그레이션)

### 3.4 Redis 활용 범위

- **세션 상태 관리**: 활성 세션 목록, 세션별 권한 상승 상태, 유휴 타이머
- **JWT 블랙리스트**: 로그아웃/무효화된 토큰 관리
- **실시간 이벤트 Pub/Sub**: 세션 모니터링, 관리자 알림 전달
- **Rate Limiting**: 로그인 시도 제한, API 호출 제한

### 3.5 Docker Compose 구성

최소 구성으로 다음 컨테이너가 필요하다:

```
services:
  sac-backend:     # Python FastAPI 서버
  sac-frontend:    # (향후) SPA 정적 파일 서빙 또는 Nginx
  guacd:           # Apache Guacamole RDP/VNC 프로토콜 변환 데몬
  postgres:        # PostgreSQL 데이터베이스
  redis:           # Redis 캐시/세션 스토어
```

---

## 4. 기술적 위험 요소 및 대응 전략

### 4.1 위험도: 높음

| 위험 | 상세 설명 | 대응 전략 |
|---|---|---|
| **Guacamole 프로토콜 Python 구현** | Java `guacamole-client`를 Python으로 대체하는 작업의 복잡도가 과소평가될 수 있음. 프로토콜 핸들링, 오류 복구, 성능 최적화 등 | `pyguacamole` 등 기존 라이브러리 우선 평가 → 부족 시 Guacamole 프로토콜 스펙 기반 최소 구현 → 점진적 확장 |
| **명령어 필터링 우회** | 셸 명령어의 다양한 인코딩/변형/체이닝을 통한 필터 우회가 보안상 치명적 | Phase 1에서는 명령어 로깅에 집중, Phase 2에서 필터링 도입 시 정규식 기반 + 추가 파서 레이어. **100% 차단은 불가능**하므로 감사 로그 + 실시간 모니터링으로 보완 |
| **비동기 프록시 안정성** | 수백 개 동시 WebSocket 세션의 양방향 프록시에서 메모리 누수, 좀비 세션, 연결 끊김 처리 | asyncio 기반 구현, 세션당 리소스 제한, 하트비트 메커니즘, graceful shutdown 구현 |

### 4.2 위험도: 중간

| 위험 | 상세 설명 | 대응 전략 |
|---|---|---|
| **SSH 키 배포 자동화** | 대상 서버에 공개키를 배포하려면 SAC가 해당 서버에 최초 접근할 수 있는 별도 수단(서비스 계정)이 필요 | 서버 등록 시 초기 접속 정보(서비스 계정)를 함께 등록하도록 설계 |
| **프로토콜 터널링 복잡도** | 단일 443 포트에서 WebSocket(SSH/Telnet), Guacamole WebSocket(RDP), REST API를 모두 라우팅 | FastAPI/Starlette의 라우팅 + WebSocket 엔드포인트를 경로(path)로 구분 (`/ws/ssh`, `/ws/rdp`, `/api/...`) |
| **Telnet 프로토콜 보안** | Telnet은 평문 통신으로, 레거시 장비 지원을 위한 것이나 보안 위험 존재 | SAC→대상 서버 구간만 Telnet 사용, 사용자→SAC 구간은 항상 HTTPS/WSS 암호화. 문서에 Telnet 위험성 명시 |

### 4.3 위험도: 낮음

| 위험 | 상세 설명 | 대응 전략 |
|---|---|---|
| **Frontend 기술 미정** | Frontend 프레임워크가 결정되지 않아 Phase 1-F 진입 시 지연 가능 | Backend-first 개발 전략이므로 Phase 1-B 완료 전까지 결정하면 됨. React + TypeScript가 Xterm.js/guacamole-common-js 통합에 가장 검증된 조합 |
| **1인 개발 병목** | 보안 시스템 특성상 코드 리뷰, 보안 테스트 등이 1인 체제에서 부족할 수 있음 | 자동화된 보안 테스트(SAST/DAST), 린트 규칙, 타입 체크 강화로 보완 |

---

## 5. 의존성 및 통합 포인트 상세 분석

### 5.1 Python 패키지 의존성 (예상)

#### Phase 1 MVP 핵심 의존성

```
# 웹 프레임워크 및 서버
fastapi            # 비동기 웹 프레임워크
uvicorn[standard]  # ASGI 서버
websockets         # WebSocket 프로토콜 지원

# 데이터베이스
sqlalchemy[asyncio] # 비동기 ORM
asyncpg             # PostgreSQL 비동기 드라이버
alembic             # DB 마이그레이션
redis[hiredis]      # Redis 클라이언트 (C 바인딩 포함)

# 인증/보안
argon2-cffi         # 비밀번호 해싱 (argon2)
pyjwt[crypto]       # JWT 토큰 (RSA/ECDSA 서명)
pyotp               # TOTP MFA
qrcode[pil]         # TOTP QR 코드 생성

# SSH/Telnet 프록시
paramiko            # SSH 클라이언트 라이브러리

# Guacamole 연동
pyguacamole         # Guacamole 프로토콜 클라이언트 (평가 필요)

# 유틸리티
pydantic            # 데이터 검증 (FastAPI 내장)
python-multipart    # 폼 데이터 처리
cryptography        # 암호화 유틸리티 (SSH 키 생성 등)
```

#### Phase 2 추가 의존성 (예상)

```
# 세션 녹화
asciinema           # 터미널 녹화 (또는 자체 구현)

# 파일 전송
asyncssh            # SFTP 비동기 지원 (paramiko 대안/보완)

# 알림
aiosmtplib          # 비동기 이메일 발송
httpx               # 비동기 HTTP 클라이언트 (Webhook)
```

### 5.2 외부 시스템 통합 포인트

| 통합 대상 | 프로토콜 | 방향 | Phase |
|---|---|---|---|
| 대상 서버 (Linux) | SSH (22), Telnet (23) | SAC → 서버 | 1 |
| 대상 서버 (Windows) | RDP (3389) via guacd | SAC → guacd → 서버 | 1 |
| guacd 컨테이너 | Guacamole Protocol (4822) | SAC ↔ guacd | 1 |
| PostgreSQL | TCP (5432) | SAC ↔ DB | 1 |
| Redis | TCP (6379) | SAC ↔ Cache | 1 |
| SMTP 서버 | SMTP/SMTPS (25/465/587) | SAC → SMTP | 1 (MFA 이메일) |
| LDAP/AD | LDAP/LDAPS (389/636) | SAC → LDAP | 3 |
| ElasticSearch | REST (9200) | SAC → ES | 3 |

### 5.3 프론트엔드 통합 라이브러리

| 라이브러리 | 용도 | 버전 주의사항 |
|---|---|---|
| `xterm.js` | WebSSH/Telnet 터미널 렌더링 | v5.x 기준, `@xterm/xterm` 네임스페이스 변경 |
| `xterm-addon-fit` | 터미널 자동 크기 조정 | xterm.js 버전 호환성 확인 필요 |
| `xterm-addon-web-links` | 터미널 내 URL 클릭 | 선택적 |
| `guacamole-common-js` | RDP 화면 렌더링 (Guacamole 클라이언트) | Apache 공식 릴리즈 사용 |

---

## 6. 아키텍처 설계 시 고려사항

### 6.1 프로젝트 디렉터리 구조 (제안)

```
saccontroller/
├── main.py                    # 애플리케이션 엔트리포인트
├── pyproject.toml
├── uv.lock
├── alembic/                   # DB 마이그레이션
│   ├── alembic.ini
│   └── versions/
├── src/
│   └── sac/
│       ├── __init__.py
│       ├── app.py             # FastAPI 앱 팩토리
│       ├── config.py          # 설정 관리 (환경변수 기반)
│       ├── auth/              # 인증 모듈
│       │   ├── models.py      # User, MFA 관련 DB 모델
│       │   ├── schemas.py     # Pydantic 스키마
│       │   ├── service.py     # 인증 비즈니스 로직
│       │   ├── jwt.py         # JWT 토큰 관리
│       │   ├── mfa.py         # TOTP/이메일 MFA
│       │   └── router.py      # API 라우터
│       ├── rbac/              # 역할 기반 접근제어
│       │   ├── models.py
│       │   ├── service.py
│       │   └── router.py
│       ├── assets/            # 자산(서버) 관리
│       │   ├── models.py
│       │   ├── service.py
│       │   └── router.py
│       ├── proxy/             # 세션 프록시
│       │   ├── ssh.py         # SSH 프록시 (paramiko + WebSocket)
│       │   ├── telnet.py      # Telnet 프록시
│       │   ├── rdp.py         # RDP 프록시 (guacd 연동)
│       │   ├── guacamole.py   # Guacamole 프로토콜 구현
│       │   └── session.py     # 세션 생명주기 관리
│       ├── audit/             # 감사 로깅
│       │   ├── models.py
│       │   ├── service.py
│       │   └── router.py
│       ├── policy/            # 접근 정책 엔진
│       │   ├── models.py
│       │   ├── engine.py      # 정책 평가 엔진
│       │   └── router.py
│       └── core/              # 공통 유틸리티
│           ├── database.py    # DB 연결 관리
│           ├── redis.py       # Redis 연결 관리
│           ├── security.py    # 암호화 유틸리티
│           └── exceptions.py  # 커스텀 예외
├── tests/                     # 테스트
│   ├── conftest.py
│   ├── test_auth/
│   ├── test_proxy/
│   └── ...
├── docker/                    # Docker 관련 파일
│   ├── Dockerfile
│   └── docker-compose.yml
└── Document/
    └── idea.md
```

### 6.2 핵심 설계 원칙

1. **모듈 간 느슨한 결합**: 각 기능 영역(auth, rbac, assets, proxy, audit, policy)을 독립 모듈로 분리. FastAPI의 라우터(APIRouter) 기반 조합
2. **비동기 우선**: 모든 I/O 작업(DB, Redis, SSH, WebSocket)을 async/await로 처리
3. **보안 기본값(Secure by Default)**: 인증 미통과 시 모든 접근 차단, 명령어 필터는 기본 차단(deny-first) 정책
4. **감사 추적 완전성**: 모든 상태 변경 및 접근 시도를 빠짐없이 기록
5. **설정의 외부화**: 데이터베이스 URL, Redis URL, JWT 시크릿, SMTP 설정 등 모든 환경 의존 설정을 환경변수/설정 파일로 외부화

---

## 7. Phase 1 MVP 구현 우선순위 분석

idea.md의 Phase 1을 기술적 의존성 관계를 고려하여 더 세분화된 구현 순서를 도출한다:

### 7.1 구현 순서 (의존성 기반)

```
[Phase 1 구현 순서]

Step 1: 프로젝트 기반 구조
  ├── FastAPI 앱 스캐폴딩
  ├── 데이터베이스 연결 + 마이그레이션 체계
  ├── Redis 연결
  ├── 설정 관리 체계
  └── Docker Compose 기본 구성 (postgres, redis, guacd)

Step 2: 인증 기반
  ├── 사용자 모델 + 비밀번호 해싱
  ├── 로그인 API (JWT 발급)
  ├── 비밀번호 정책 엔진
  ├── MFA (TOTP) - QR 등록 + 검증
  └── MFA (이메일) - 인증 코드 발송 + 검증

Step 3: 자산 관리 + RBAC
  ├── 서버 등록/관리 CRUD API
  ├── 서버 그룹/태그 관리
  ├── 서버 계정 등록 + User→Account 매핑
  ├── RBAC 모델 (Role, Permission) + CRUD API
  └── 접근 정책 엔진 (기본)

Step 4: SSH/Telnet 프록시
  ├── WebSocket 엔드포인트 구현
  ├── paramiko 기반 SSH 프록시
  ├── Telnet 프록시
  ├── 유휴 세션 타임아웃
  └── 세션 상태 관리 (Redis)

Step 5: RDP 프록시
  ├── Guacamole 프로토콜 핸들러
  ├── guacd 연동 테스트
  └── WebSocket을 통한 RDP 스트림 중계

Step 6: 감사 로깅
  ├── 접근 로그 (인증 시도 기록)
  ├── 명령어 로깅 (SSH/Telnet 세션)
  └── SSH 키 관리

Step 7: 통합 테스트 + 보안 점검
```

### 7.2 Phase 1 예상 난이도 및 리소스 집중 지점

- **전체 작업량의 약 40%**: Step 4~5 (프록시 구현) — 가장 기술적으로 도전적이며 시간 소요가 큰 영역
- **전체 작업량의 약 25%**: Step 2 (인증) — 보안 민감 영역으로 신중한 구현 필요
- **전체 작업량의 약 20%**: Step 3 (자산 관리 + RBAC) — 데이터 모델 설계가 핵심
- **전체 작업량의 약 15%**: Step 1, 6, 7 — 기반 작업 및 통합

---

## 8. 결론 및 핵심 시사점

### 현 시점 요약

1. **코드베이스는 완전한 백지 상태**이다. 재사용 가능한 기존 코드가 없으므로 아키텍처 설계부터 시작해야 한다.
2. **가장 큰 기술적 도전**은 Guacamole 프로토콜의 Python 구현과 명령어 필터링 보안이다. 이 두 영역은 POC(Proof of Concept)를 먼저 수행하여 실현 가능성을 검증하는 것을 권장한다.
3. **uv 기반 패키지 관리 환경은 이미 준비**되어 있으므로 즉시 의존성 추가 및 개발에 착수할 수 있다.
4. **1인 개발 체제**에서 Phase 1 MVP까지는 상당한 작업량이며, Backend-first 전략이 올바른 접근이다. 특히 프록시 영역의 기술 검증을 초기에 수행하여 전체 일정 리스크를 줄여야 한다.
5. **보안 시스템 특성상** 모든 인증·인가·감사 로직에 대한 자동화 테스트(단위 + 통합)를 병행해야 하며, 이를 위한 테스트 인프라(pytest, testcontainers 등)를 Step 1에서 함께 구축해야 한다.
