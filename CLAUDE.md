# SAC (Secure Access Controller) - 프로젝트 가이드

## 프로젝트 개요

온프레미스 / 프라이빗 클라우드(VM) 환경의 서버 접근을 중앙에서 통제·감사·관리하는 시스템.
SSH/Telnet(CLI) 및 RDP(GUI) 접속을 웹 브라우저에서 통합 제공하며, 별도 클라이언트 설치 불필요.

## 기술 스택

| 계층          | 기술                                                               |
| ------------- | ------------------------------------------------------------------ |
| Backend       | Python (FastAPI)                                                   |
| Frontend      | React + TypeScript (Vite, Ant Design 5, TanStack Query, Zustand)   |
| Database      | PostgreSQL                                                         |
| Cache         | Redis                                                              |
| WebRDP 엔진   | Apache Guacamole (`guacd` 데몬만 사용, 별도 컨테이너)              |
| WebSSH/Telnet | Python(paramiko/telnetlib) + WebSocket, 브라우저 렌더링은 Xterm.js |
| 세션 녹화     | Guacamole Video / asciinema                                        |
| 인증          | OIDC / SAML / MFA                                                  |
| 배포          | Docker Compose / K8s                                               |
| 패키지 관리   | **uv** (전용)                                                      |

> **Apache Guacamole 사용 범위**
> - `guacd` (C 데몬): RDP/VNC 프로토콜 변환 → 별도 컨테이너로 사용
> - `guacamole-common-js`: 브라우저 RDP 화면 렌더링 → Frontend에서 사용
> - `guacamole-client` (Java 웹앱): **미사용** — SAC Backend(Python)가 대체

## 패키지 관리 규칙 (필수)

> **모든 패키지 관리는 반드시 `uv`만 사용. `pip`, `pip-tools`, `poetry`, `conda` 등 사용 금지.**

| 작업                    | 명령어                   |
| ----------------------- | ------------------------ |
| 가상환경 생성 및 동기화 | `uv sync`                |
| 패키지 추가 (런타임)    | `uv add <package>`       |
| 패키지 추가 (개발용)    | `uv add --dev <package>` |
| 패키지 제거             | `uv remove <package>`    |
| 스크립트 실행           | `uv run <script.py>`     |
| lock 파일 갱신          | `uv lock`                |

- 의존성 정의는 `pyproject.toml`에서만 관리, `requirements.txt` 생성 금지
- `.venv` 디렉터리는 Git에 포함하지 않음
- `uv.lock` 파일은 반드시 Git에 커밋

## 아키텍처 핵심 개념

### 접근 흐름
1. 사용자가 WebUI에 로그인 (MFA 필수)
2. 접속 가능한 서버 목록에서 서버 선택
3. 관리자가 사전 설정한 서버 계정(Account)으로 자동 접속
4. SAC 프록시 레벨에서 명령어 필터링 및 권한 제어

### 권한 상승 (SAC 프록시 레벨 제어)
- 서버의 sudoers 파일 직접 수정 없이 SAC 명령어 필터에서 제어
- CLI에서 접속 중인 세션 내 `!escalate --reason "사유"` 로 요청
- 관리자는 WebUI 또는 `sac-cli escalate approve` 로 승인
- 승인 시 허용 시간 지정, 만료 후 자동 차단 복귀
- 요청자·승인자 모두 사유 입력 필수 (감사 로그 기록)

## 개발 단계

개발 순서: **Backend 구현 → 기능 테스트 → Frontend 구현**

### Phase 1 (MVP)
- 사용자 인증 (로컬 계정 + MFA: TOTP + 이메일)
- 서버 등록·관리, 서버 그룹/태그, 계정 매핑
- WebSSH/Telnet 프록시 (WebSocket), WebRDP 프록시 (Guacamole 연동)
- HTTPS 443 단일 포트 터널링
- RBAC 기반 접근제어, 접근 정책 엔진
- 접근 로그, 명령어 로깅, 유휴 세션 타임아웃

### Phase 2 (핵심 강화)
- 세션 녹화 (텍스트/영상) 및 재생, 녹화 정책 관리
- 명령어 필터링 (화이트/블랙리스트)
- 임시 권한 상승 (CLI `!escalate` 포함)
- 실시간 세션 모니터링 및 강제 종료
- IP/시간 기반 접근제어
- 파일 전송 (Web SFTP), 파일 전송 로그
- 로그 무결성 보장 (해싱/서명)
- 실시간 알림 (이메일/Webhook)

### Phase 3 (엔터프라이즈)
- SSO 연동 (LDAP/AD/SAML)
- 승인 워크플로우 (웹 및 CLI 기반)
- 비밀번호 볼트 및 자동 로테이션
- SIEM 연동 (ElasticSearch), 감사 리포트 자동 생성

### Phase 4 (고도화 — 별도 요청 시에만 구현)
- SMS MFA, 인증서 기반 인증, 이상 접근 탐지
- REST API 고도화, HA 구성, 대규모 성능 최적화
- 퍼블릭 클라우드(AWS/GCP/Azure) 지원
- LLM 연동 (정책 위반 분석, 대화형 자동화)

## 보안 요구사항

- 전구간 TLS/SSH 암호화
- 비밀번호 해싱: bcrypt/argon2
- JWT 서명 + 짧은 만료시간 + Refresh Token
- 감사 로그: Append-Only (삭제/수정 불가)
- SAC 관리 네트워크와 서비스 네트워크 분리

## 테스트
- 외부 클라우드에 백엔드용 별도 Test서버 마련
- ssh oracle 명령어로 접속 가능
- frontend는 local에서 직접 구동
- backend서버는 rsync를 통해서 소스 변경사항을 반영

## 컴플라이언스 참고

ISMS-P, 개인정보보호법(접근 기록 최소 12개월 보관), 전자금융감독규정, ISO 27001, NIST SP 800-53
