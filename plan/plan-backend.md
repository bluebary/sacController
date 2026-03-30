# SAC Backend 구현 계획서

> 기반 문서: plan/plan.md (전략/의사결정), plan/research.md (기술 리서치)
> 개발 순서: Phase B1-1 → B1-2 → B1-3 → B2 → B3 → B4
> 최종 점검일: 2026-03-29
> 현재 상태: **Phase B1-1 ~ B3 전체 완료** — 테스트 미착수 항목 및 기술 부채는 하단 요약 참조

---

## ✅ Phase B1-1: 인프라 기반 + 프록시 POC

> 구현 계획: [implement_plan_20260327_001_B1K7P3.md](implement_plan_20260327_001_B1K7P3.md)
> Walkthrough: [walkthrough_20260327_001_B1K7P3.md](walkthrough_20260327_001_B1K7P3.md)
> 완료일: 2026-03-27
> 목표: 기술적 불확실성 해소. SSH/RDP 웹 프록시의 실현 가능성 검증.
> 완료 기준: 브라우저에서 WebSocket을 통해 SSH 접속 및 RDP 화면 확인 가능 (인증 없이)

### Todo

- [x] **프로젝트 구조 스캐폴딩**
  - `src/sac/` 패키지 구조 생성 (app.py, config.py, core/)
  - FastAPI 앱 팩토리 패턴 구현
  - 환경변수 기반 설정 관리 (Pydantic Settings)
  - pyproject.toml에 Phase 1 핵심 의존성 추가

- [x] **Docker Compose 기본 구성**
  - PostgreSQL 16 컨테이너 (볼륨 마운트)
  - Redis 7 컨테이너
  - guacd 컨테이너 (Apache Guacamole 공식 이미지)
  - SAC 백엔드 컨테이너 (개발용 hot-reload)
  - 네트워크 설정 (sac-network)

- [x] **데이터베이스 연결 + 마이그레이션 체계**
  - SQLAlchemy 2.0 async 엔진 설정 (asyncpg)
  - Alembic 초기화 + async 마이그레이션 설정
  - DB 세션 의존성 주입 패턴

- [x] **Redis 연결**
  - redis-py async 클라이언트 설정
  - 연결 풀 관리 + 헬스체크

- [x] **WebSocket SSH 프록시 POC**
  - WebSocket 엔드포인트 (`/ws/ssh/{session_id}`)
  - asyncssh 기반 SSH 클라이언트 연결
  - 양방향 스트림 중계 (브라우저 → SAC → 대상 서버)
  - 기본적인 세션 생명주기 관리

- [x] **WebSocket Telnet 프록시 POC**
  - Telnet 클라이언트 연결 (asyncio 기반)
  - WebSocket 엔드포인트 (`/ws/telnet/{session_id}`)

- [x] **WebSocket RDP 프록시 POC**
  - Guacamole 프로토콜 클라이언트 구현 (최소: 핸드셰이크 + 스트림 중계)
  - guacd 연결 관리 (TCP 4822)
  - WebSocket 엔드포인트 (`/ws/rdp/{session_id}`)
  - guacd 연동 통합 테스트 (실제 Windows/Linux RDP 접속)

- [ ] **테스트 인프라 구축** *(미완 — 후속 Sprint)*
  - pytest + pytest-asyncio 설정
  - testcontainers 또는 Docker Compose 테스트 환경
  - 프록시 단위 테스트 (mock SSH 서버)

- [x] **초기 Git 커밋 + .gitignore 보완**

### 완료 게이트

| 검증 항목 | 합격 기준 |
|---|---|
| SSH 프록시 | WebSocket으로 Linux SSH 접속, 명령어 입출력 정상 |
| Telnet 프록시 | WebSocket으로 Telnet 접속 가능 |
| RDP 프록시 | WebSocket으로 guacd 경유 RDP 화면 수신 |
| 세션 안정성 | 5분 이상 유지, 비정상 종료 시 리소스 정리 |
| DB/Redis | 정상 연결 + 마이그레이션 실행 가능 |

---

## ✅ Phase B1-2: 인증 + 자산 관리 + RBAC

> 구현 계획: [implement_plan_20260327_002_A9R2X5.md](implement_plan_20260327_002_A9R2X5.md)
> Walkthrough: [walkthrough_20260327_002_A9R2X5.md](walkthrough_20260327_002_A9R2X5.md)
> 완료일: 2026-03-27
> 목표: 사용자 인증, 서버 자산 관리, 역할 기반 접근제어를 구현하여 프록시와 통합.
> 선행 조건: Phase B1-1 완료 (프록시 POC 통과)
> 완료 기준: 인증된 사용자가 권한이 부여된 서버에만 접속 가능

### Todo

- [x] **사용자 인증 시스템**
  - User DB 모델 (id, username, email, password_hash, is_active, mfa_enabled, ...)
  - 비밀번호 해싱 (argon2id, OWASP 권장 파라미터)
  - 회원가입 API (`POST /api/auth/register`)
  - 로그인 API (`POST /api/auth/login`) — JWT Access + Refresh Token 발급
  - 토큰 갱신 API (`POST /api/auth/refresh`)
  - 로그아웃 API (`POST /api/auth/logout`) — Redis 블랙리스트

- [x] **비밀번호 정책 엔진**
  - 복잡도 규칙 (최소 길이, 대소문자/숫자/특수문자 조합)
  - 변경 주기 강제 (password_changed_at 필드)
  - 이전 N개 비밀번호 재사용 금지 (password_history 테이블)
  - 로그인 실패 시 계정 잠금 (failed_attempts + locked_until)

- [x] **MFA - TOTP**
  - TOTP 시크릿 생성 + 암호화 저장
  - QR 코드 생성 API (`POST /api/auth/mfa/setup-totp`)
  - TOTP 검증 API
  - MFA 세션 토큰 (Redis, 5분 TTL)

- [x] **MFA - 이메일**
  - 인증 코드 생성 (6자리, 5분 TTL, Redis 저장)
  - 이메일 발송 서비스 (aiosmtplib)
  - 이메일 인증 코드 검증 API

- [x] **서버 등록 및 관리 API**
  - Server 모델 (id, hostname, ip, port, os_type, protocol, status, ...)
  - CRUD API (`/api/assets/servers`)

- [x] **서버 그룹/태그 관리**
  - ServerGroup 모델 + Tag 모델 (다대다 관계)
  - 그룹/태그 기반 서버 필터링 API

- [x] **계정 관리 (서버 접속 계정)**
  - ServerAccount 모델 (id, server_id, username, auth_type, encrypted_credential)
  - User <-> ServerAccount 매핑 테이블
  - 접속 계정 CRUD API

- [ ] **SSH 키 관리** *(미완 — 후속 Sprint)*
  - SSH 공개키 등록 API
  - 대상 서버 authorized_keys 배포/회수 자동화

- [x] **RBAC 기반 접근제어**
  - Role 모델 + Permission 모델 + 매핑 테이블
  - 기본 역할 시드 데이터 (super_admin, admin, operator, viewer)
  - 접근 검증 의존성 (`require_roles`, `require_permission`)

- [x] **접근 정책 엔진 (기본)**
  - Policy 모델 (조건: IP 범위, 대상: 서버 그룹, 효과: allow/deny)
  - 정책 평가 엔진 (deny-first 전략)
  - IP 기반 접근제어

- [x] **프록시 통합**
  - WebSocket 핸드셰이크 시 JWT 인증 검증
  - RBAC 권한 확인 + 정책 엔진 평가
  - 세션 상태 Redis 저장

### 완료 게이트

| 검증 항목 | 합격 기준 |
|---|---|
| 인증 흐름 | 로그인 → MFA 검증 → JWT 발급 → API 접근 정상 |
| 비밀번호 정책 | 복잡도, 재사용 금지, 계정 잠금 동작 |
| RBAC | 역할별 접근 제한 동작 |
| 프록시 통합 | 인증 + 권한 확인 후에만 세션 생성 |
| 정책 엔진 | IP 기반 접근 차단 동작 |

---

## ✅ Phase B1-3: 감사 로깅 + 세션 관리 완성 + 통합

> 구현 계획: [implement_plan_20260327_003_C5M8W2.md](implement_plan_20260327_003_C5M8W2.md)
> Walkthrough: [walkthrough_20260327_003_C5M8W2.md](walkthrough_20260327_003_C5M8W2.md)
> 완료일: 2026-03-27
> 목표: 모든 접근과 명령어를 기록하여 컴플라이언스 요건 충족. MVP 완성.
> 선행 조건: Phase B1-2 완료
> 완료 기준: 누가, 언제, 어디에, 무엇을 했는지 모든 감사 추적 가능

### Todo

- [x] **접근 로그**
  - AccessLog 모델 (user_id, server_id, action, result, ip_address, timestamp, log_hash)
  - Append-Only 설계 (PostgreSQL TRIGGER로 UPDATE/DELETE 차단)
  - 모든 인증 시도(성공/실패) 자동 기록 미들웨어
  - 프록시 세션 시작/종료 이벤트 기록

- [x] **명령어 로깅**
  - CommandLog 모델 (session_id, command, timestamp, log_hash)
  - SSH/Telnet 프록시 스트림에서 명령어 캡처 로직

- [x] **유휴 세션 타임아웃 고도화**
  - WebSocket 하트비트 메커니즘 (ping/pong)
  - 설정 가능한 타임아웃 값 (기본 15분)
  - 타임아웃 경고 → 세션 종료 → 감사 로그 기록

- [x] **프로토콜 터널링 (HTTPS 443 통합)**
  - Uvicorn TLS 설정 또는 Nginx 리버스 프록시
  - WebSocket 경로 라우팅 (`/ws/ssh/`, `/ws/rdp/`, `/ws/telnet/`)
  - REST API 경로 (`/api/...`)
  - CORS 설정

- [x] **로그 조회 API**
  - 접근 로그 조회 (필터: 사용자, 서버, 기간, 결과)
  - 명령어 로그 조회 (필터: 세션, 키워드, 기간)
  - 페이지네이션 + 정렬

- [ ] **통합 테스트** *(미완 — 후속 Sprint)*
  - E2E: 로그인 → 서버 접속 → 명령어 실행 → 로그 확인
  - 보안: 인증 우회 시도, 권한 없는 서버 접속 시도
  - 성능: 동시 10세션 안정성 확인

### 완료 게이트 (Backend MVP 완성)

| 검증 항목 | 합격 기준 |
|---|---|
| 감사 로그 | 모든 인증 시도, 세션 시작/종료, 명령어 실행 기록됨 |
| Append-Only | UPDATE/DELETE 시도 시 에러 발생 확인 |
| 유휴 타임아웃 | 설정 시간 경과 후 자동 세션 종료 + 로그 |
| HTTPS 통합 | 단일 포트(443)에서 WebSocket + REST API 서빙 |

---

## ✅ Phase B2: 핵심 강화

> 구현 계획: [implement_plan_20260327_004_D7N3Q8.md](implement_plan_20260327_004_D7N3Q8.md)
> Walkthrough: [walkthrough_20260327_004_D7N3Q8.md](walkthrough_20260327_004_D7N3Q8.md)
> 완료일: 2026-03-27
> 목표: 세션 녹화, 명령어 필터링, 실시간 모니터링 등 보안 강화 기능 추가.
> 선행 조건: Phase B1-3 완료 (Backend MVP)
> 완료 기준: 세션 녹화/재생, 명령어 차단, 관리자 실시간 감시 동작

### Todo

- [x] **세션 녹화 (텍스트/영상)**
  - SSH/Telnet: asciicast v2 형식 저장
  - RDP: guacd 세션 녹화 기능 활용
  - 녹화 파일 저장 경로 관리 (로컬 + NFS)
  - 녹화 정책 관리 (저장 위치, 보관 기간, 자동 삭제 스케줄러)

- [x] **세션 재생 API (관리자 전용)**
  - 녹화 파일 목록 조회 API
  - 녹화 파일 스트리밍 재생 API

- [x] **명령어 필터링 (화이트/블랙리스트)**
  - CommandFilter 모델 (pattern, type, action: block/warn)
  - 기본 위험 명령어 시드
  - 프록시 레이어 실시간 명령어 매칭
  - 차단 시 사용자 알림 + 감사 로그
  - 필터 관리 API (CRUD)

- [x] **임시 권한 상승 (SAC 프록시 sudo 제어)**
  - EscalationRequest 모델
  - `!escalate --reason "사유"` 프록시 스트림 인터셉트
  - 관리자 승인/거부 API
  - Redis 세션별 sudo 허용 상태 (TTL 자동 만료)

- [x] **실시간 세션 모니터링 + 강제 종료**
  - 관리자용 WebSocket 엔드포인트 (활성 세션 피드)
  - 세션 강제 종료 API (`DELETE /api/sessions/{session_id}`)
  - Redis Pub/Sub 기반 세션 이벤트 브로드캐스트

- [x] **시간 기반 접근제어**
  - 정책 엔진에 시간 조건 추가 (weekday 09:00-18:00 등)

- [x] **파일 전송 (Web SFTP)**
  - asyncssh SFTP 클라이언트 프록시
  - 파일 업로드/다운로드 REST API
  - 파일 전송 크기 제한 + 로그

- [x] **로그 무결성 보장**
  - 체인 해싱 (각 엔트리에 이전 해시 포함)
  - 주기적 무결성 검증 배치
  - 무결성 위반 시 알림

- [x] **실시간 알림 시스템**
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

## ✅ Phase B3: 엔터프라이즈 기능

> 구현 계획: [implement_plan_20260327_005_E2T6J4.md](implement_plan_20260327_005_E2T6J4.md)
> Walkthrough: [walkthrough_20260327_005_E2T6J4.md](walkthrough_20260327_005_E2T6J4.md)
> 완료일: 2026-03-27
> 목표: SSO, 승인 워크플로우, 비밀번호 볼트, SIEM으로 엔터프라이즈 운영 환경 지원.
> 선행 조건: Phase B2 완료

### 구현 내용

- [x] **SSO 연동 (LDAP/SAML/OIDC)**
  - `src/sac/auth/sso/ldap.py` — bonsai 비동기 LDAP 인증, 그룹→Role 매핑, 자동 프로비저닝
  - `src/sac/auth/sso/saml.py` — SAML 2.0 SP (python3-saml), 메타데이터/ACS/SLO
  - `src/sac/auth/sso/oidc.py` — OIDC RP (authlib), Authorization Code + PKCE
  - `src/sac/auth/sso/router.py` — SSO 프로바이더 CRUD + 로그인 콜백 엔드포인트
  - `src/sac/auth/sso/models.py` — `SSOProvider` DB 모델 (JSON config 저장)

- [x] **승인 워크플로우**
  - `src/sac/workflow/models.py` — `ApprovalRequest` 모델 (access/escalation 유형)
  - `src/sac/workflow/service.py` — 요청 생성/승인/거부/만료 처리, 알림 연동
  - `src/sac/workflow/router.py` — `/api/approvals/*` REST API
  - `src/sac/cli.py` — `sac-cli escalate list/approve/deny` (click, REST API 사용)

- [x] **비밀번호 볼트 + 자동 로테이션**
  - `src/sac/vault/service.py` — AES-256-GCM 암호화/복호화, 마스터 키 로테이션
  - `src/sac/vault/models.py` — `VaultSecret`, `RotationSchedule` 모델
  - `src/sac/vault/rotation.py` — SSH 비밀번호 자동 교체 스케줄러
  - `src/sac/vault/router.py` — `/api/vault/*` CRUD + 키 로테이션 API

- [x] **SIEM 연동 (ElasticSearch)**
  - `src/sac/audit/siem.py` — 비동기 ES 배치 전송, `shipped_to_siem` 플래그 방식
  - `src/sac/audit/siem_router.py` — `/api/settings/siem` 설정 API
  - `src/sac/audit/models.py` — `AccessLog`, `CommandLog`에 `shipped_to_siem` 필드 추가

- [x] **감사 리포트 자동 생성**
  - `src/sac/audit/report.py` — 일간/주간/월간 PDF(reportlab)/Excel(openpyxl) 생성, 주기적 스케줄러
  - `/api/audit/reports` — 목록/즉시 생성/다운로드 엔드포인트

### 기술 부채 (후속 Sprint)

| 항목 | 우선순위 |
|------|---------|
| SAML SLO 완전 구현 (SP/IdP 개시 로그아웃) | 중 |
| 리포트 메타데이터 DB 저장 (현재 인메모리) | 중 |
| SSO config 민감 정보 볼트 참조로 변환 | 고 |
| SIEM Kafka/Redis Streams 전환 | 저 |
| 비밀번호 교체 롤백 메커니즘 | 중 |
| B3 신규 테이블 Alembic 마이그레이션 파일 생성 | 고 |

### 완료 게이트

| 검증 항목 | 합격 기준 |
|---|---|
| SSO | LDAP/SAML/OIDC 인증 엔드포인트 동작 |
| 승인 워크플로우 | 요청 → 승인 → 상태 반영 전체 흐름 |
| 비밀번호 볼트 | AES-256-GCM 저장 + 키 로테이션 API 동작 |
| SIEM | ES 연동 설정 + 배치 전송 동작 |
| 리포트 | PDF/Excel 생성 + 다운로드 API 동작 |

---

## Phase B4: 고도화 (별도 요청 시에만 구현)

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

---

## 미해결 기술 부채 요약 (전 Phase 통합)

| Phase | 항목 | 우선순위 |
|-------|------|---------|
| B1-1 | 테스트 인프라 (pytest + testcontainers) | 중 |
| B1-2 | SSH 키 관리 (authorized_keys 배포/회수) | 중 |
| B1-3 | E2E 통합 테스트 | 중 |
| B3 | B3 신규 테이블 Alembic 마이그레이션 | 고 |
| B3 | SSO config 민감 정보 볼트 참조 | 고 |
| B3 | SAML SLO 완전 구현 | 중 |
| B3 | 리포트 메타데이터 DB 저장 | 중 |
| B3 | 비밀번호 교체 롤백 메커니즘 | 중 |
