# SAC Frontend 구현 계획서

> 기반 문서: plan/plan.md (전략/의사결정), Document/idea.md (기능 정의서)
> 개발 순서: Phase F1 → F2 → F3 → F4
> 착수 조건: 각 Phase의 대응 Backend Phase가 완료된 후 착수
> 최종 점검일: 2026-03-29
> 현재 상태: **Phase F1 ~ F3 전체 완료** — 기술 부채는 하단 요약 참조

---

## 프레임워크: React + TypeScript (확정)

### 선정 근거

1. Xterm.js, guacamole-common-js 통합 레퍼런스가 가장 풍부
2. 관리 콘솔 UI 라이브러리(Ant Design) 품질이 우수
3. 장기 유지보수 인력 풀이 가장 넓어 팀 확장/인수인계에 유리

### 기술 스택 (실제 적용 버전)

| 항목 | 기술 | 실제 버전 |
|---|---|---|
| 프레임워크 | **React + TypeScript** | React 19.2.4 / TS 5.9.3 |
| 빌드 도구 | **Vite** | 8.0.1 |
| 라우팅 | **React Router v7** | 7.13.2 (react-router 단일 패키지) |
| 서버 상태 | **TanStack Query (React Query)** | 5.95.2 |
| 클라이언트 상태 | **Zustand** | 5.0.12 |
| UI 컴포넌트 | **Ant Design** | 6.3.4 |
| HTTP 클라이언트 | **Axios** | 1.13.6 |
| WebSocket | **네이티브 WebSocket API** | — |

### 핵심 프론트엔드 라이브러리

| 라이브러리 | 용도 | 실제 버전 |
|---|---|---|
| `@xterm/xterm` | WebSSH/Telnet 터미널 렌더링 | 6.0.0 |
| `@xterm/addon-fit` | 터미널 자동 크기 조정 | 0.11.0 |
| `@xterm/addon-web-links` | 터미널 내 URL 클릭 | 0.12.0 |
| `guacamole-common-js` | RDP 화면 렌더링 | 1.5.0 |
| `@types/guacamole-common-js` | guacamole 타입 정의 | 1.5.5 |

---

## ✅ Phase F1: MVP Frontend

> 구현 계획: [implement_plan_20260327_006_F4H9K1.md](implement_plan_20260327_006_F4H9K1.md)
> Walkthrough: [walkthrough_20260327_006_F4H9K1.md](walkthrough_20260327_006_F4H9K1.md)
> 완료일: 2026-03-27

> 목표: Backend MVP(Phase B1-3)에 대응하는 웹 UI 제공.
> 선행 조건: **Phase B1-3 완료** (인증 API, 자산 API, 프록시 WebSocket, 감사 API 모두 동작)
> 완료 기준: 브라우저에서 로그인 → 서버 선택 → SSH/RDP 접속 → 로그 조회까지 전체 흐름 동작

### Todo

- [x] **프론트엔드 프로젝트 초기화**
  - React + TypeScript + Vite 스캐폴딩
  - 디렉터리 구조 설계 (pages/, components/, hooks/, api/, stores/)
  - API 클라이언트 설정 (JWT 자동 첨부, 토큰 갱신 인터셉터)
  - 라우팅 설정 (React Router)
  - Vite 개발 프록시 설정 (`/api/*`, `/ws/*` → 백엔드 8000)

- [x] **로그인 및 MFA 인증 화면**
  - 로그인 폼 (username + password)
  - MFA 단계 분기 (TOTP 입력 / 이메일 코드 입력)
  - TOTP 초기 설정 화면 (QR 코드 표시 + 3단계 Steps UI)
  - JWT 토큰 관리 (localStorage)
  - 세션 만료 처리 (자동 로그아웃 + 리다이렉트)

- [x] **기본 관리 콘솔 레이아웃**
  - 사이드바 네비게이션 (대시보드, 서버, 사용자, 역할, 터미널, RDP, 로그)
  - 상단 헤더 (사용자 정보, 드롭다운 로그아웃)
  - 접이식 사이드바 (collapsible Sider)

- [x] **대시보드**
  - Statistic 카드: 총 서버 수, 최근 접속 이벤트 수, 로그인 성공 수
  - 최근 접근 로그 테이블 (top 10)

- [x] **서버 관리 UI**
  - 서버 목록 (테이블, 검색/필터)
  - 서버 등록/수정 Modal (Form)
  - 태그 표시
  - 서버 계정 매핑 Drawer (인라인 추가/삭제)

- [x] **사용자 관리 UI**
  - 사용자 목록 + 생성 Modal
  - 사용자별 역할 할당 (Tag closable + Select 추가)
  - MFA 상태 배지 (TOTP/Email/None)

- [x] **권한 관리 UI**
  - 역할(Role) 목록 + 생성 Modal
  - 역할별 권한(Permission) 설정 Modal (resource_type:action 인라인 추가/삭제)

- [x] **웹 터미널 UI (Xterm.js — SSH/Telnet)**
  - Xterm.js 터미널 컴포넌트 (FitAddon, WebLinksAddon)
  - WebSocket 연결 (`/ws/ssh/{session_id}?token=...`, `/ws/telnet/{session_id}?token=...`)
  - 터미널 크기 자동 조정 + 백엔드 resize 메시지 동기화
  - 서버/계정/프로토콜 선택 → 세션 생성 → 터미널 탭 연결
  - 복수 세션 탭 (Ant Design `editable-card` Tabs)

- [x] **웹 RDP UI (Guacamole Client)**
  - guacamole-common-js 기반 RDP 캔버스 컴포넌트
  - WebSocket 연결 (`/ws/rdp/{session_id}?token=...`)
  - 키보드(document 레벨)/마우스 입력 전달
  - 화면 크기 자동 전송 (sendSize)
  - Disconnect 버튼으로 세션 종료

- [x] **로그 조회 UI**
  - Access Logs / Command Logs 탭 분리
  - 접근 로그 필터 (Action, Result, 날짜 범위)
  - 명령어 로그 필터 (키워드, 날짜 범위)
  - 페이지네이션 (50건/페이지)

- [x] **라우팅 + 권한 가드**
  - 미인증 시 `/login` 리다이렉트 (`ProtectedRoute`)
  - admin 전용 페이지 가드 (Users, Roles)

### 기술 부채 (후속 Sprint)

| 항목 | 우선순위 |
|------|---------|
| 에러 바운더리 (React Error Boundary) | 중 |
| ProtectedRoute 초기 로딩 깜빡임 (`isLoadingUser` 상태 추가) | 중 |
| WebSocket 자동 재연결 (지수 백오프) | 중 |
| guacamole 커스텀 타입 선언 파일 (`src/types/guacamole.d.ts`) | 저 |
| `VITE_WS_BASE_URL` 환경변수 `.env.example` 명시화 | 저 |
| `components/common/DataTable.tsx`, `SearchFilter.tsx` 공통 컴포넌트화 | 저 |

### 완료 게이트

| 검증 항목 | 합격 기준 |
|---|---|
| 로그인/MFA | 전체 인증 흐름 UI 동작 ✅ |
| 대시보드 | 통계 카드 + 최근 로그 표시 ✅ |
| 서버 관리 | CRUD + 계정 매핑 동작 ✅ |
| WebSSH | Xterm.js로 SSH 접속 + 명령어 실행 ✅ |
| WebRDP | Guacamole로 RDP 화면 표시 + 입력 ✅ |
| 권한 관리 | 역할/권한 설정 UI 동작 ✅ |
| 로그 조회 | 접근/명령어 로그 필터링 + 페이지네이션 ✅ |

---

## ✅ Phase F2: 강화 Frontend

> 구현 계획: [implement_plan_20260327_007_G8L2V6.md](implement_plan_20260327_007_G8L2V6.md)
> Walkthrough: [walkthrough_20260327_007_G8L2V6.md](walkthrough_20260327_007_G8L2V6.md)
> 완료일: 2026-03-27
> 목표: Backend Phase B2 기능에 대응하는 UI 제공.
> 선행 조건: **Phase B2 완료** + Phase F1 완료 ✅
> 완료 기준: 세션 녹화 재생, 명령어 필터 관리, 권한 상승, 파일 전송 UI 동작

### 구현 내용

- [x] **세션 녹화 재생 UI (관리자 전용)**
  - `frontend/src/pages/Recordings.tsx` — 녹화 목록 페이지 (세션별 검색/필터)
  - `frontend/src/components/player/AsciiPlayer.tsx` — asciicast v2 커스텀 재생기 (play/pause, speed 0.5x-4x)
  - `frontend/src/components/player/GuacPlayer.tsx` — Guacamole.SessionRecording + StaticHTTPTunnel 재생
  - 파일 확장자(.cast/.json vs 기타) 기반 자동 재생기 선택

- [x] **실시간 세션 모니터링 대시보드 (관리자 전용)**
  - `frontend/src/pages/SessionMonitor.tsx` — 활성 세션 실시간 목록 (WebSocket + 5초 폴링)
  - `frontend/src/components/monitor/SessionMirror.tsx` — Xterm.js 기반 read-only 미러 Drawer
  - 세션 강제 종료 버튼 (`DELETE /api/sessions/{session_id}`)

- [x] **명령어 필터 관리 UI (관리자 전용)**
  - `frontend/src/pages/CommandFilters.tsx` — 필터 CRUD + 화이트리스트/블랙리스트 분류
  - 패턴 테스트 (입력한 명령어 → 차단 여부 + 매칭 필터 표시)
  - Backend: `/api/policies/command-filters` CRUD + `/test` 엔드포인트 신규 추가

- [x] **권한 상승 요청/승인 UI (관리자 전용)**
  - `frontend/src/pages/Escalations.tsx` — 탭 기반 (pending/approved/denied/all)
  - 승인 Modal: 허용 시간(분) + 사유 입력
  - 거부 Modal: 사유 입력
  - 10초 폴링으로 실시간 상태 반영

- [x] **파일 전송 UI (Web SFTP)**
  - `frontend/src/pages/FileBrowser.tsx` — 서버 선택 → 디렉터리 탐색 (Breadcrumb + Table)
  - 드래그 앤 드롭 업로드 (Upload.Dragger) + 업로드 진행률 (Progress)
  - 파일 다운로드 버튼
  - 파일 전송 로그 탭 (Tab 전환)
  - Backend: `/api/sftp/{server_id}/logs` 엔드포인트 신규 추가

- [x] **알림 설정 UI (관리자 전용)**
  - `frontend/src/pages/Alerts.tsx` — 알림 규칙 CRUD + 이력 탭
  - 이벤트 타입/채널(email/webhook)/대상 설정
  - 알림 이력 필터링 (이벤트 타입별)

### 완료 게이트

| 검증 항목 | 합격 기준 |
|---|---|
| 세션 재생 | SSH/RDP 녹화 파일 타임라인 재생 동작 ✅ |
| 실시간 모니터링 | 활성 세션 관찰 + 강제 종료 동작 ✅ |
| 명령어 필터 | 필터 CRUD + 패턴 테스트 동작 ✅ |
| 권한 상승 | 요청 → 승인 → 상태 반영 전체 UI 흐름 ✅ |
| SFTP | 파일 탐색 + 업/다운로드 동작 ✅ |
| 알림 | 알림 규칙 CRUD + 이력 조회 ✅ |

---

## ✅ Phase F3: 엔터프라이즈 Frontend

> 구현 계획: [implement_plan_20260327_009_J6W4M7.md](implement_plan_20260327_009_J6W4M7.md)
> Walkthrough: [walkthrough_20260328_009_J6W4M7.md](walkthrough_20260328_009_J6W4M7.md)
> 완료일: 2026-03-28
> 목표: Backend Phase B3 기능에 대응하는 UI 제공.
> 선행 조건: **Phase B3 완료** ✅ + **Phase F2 완료** ✅

### Todo

- [x] **SSO 로그인 UI**
  - SSO 제공자 선택 화면 (LDAP/SAML/OIDC)
  - SAML/OIDC 리다이렉트 흐름 처리 (code_verifier sessionStorage 저장 + 콜백 처리)
  - SSO 설정 관리 UI (관리자 — 프로바이더 CRUD)

- [x] **승인 워크플로우 UI**
  - 접근/권한상승 요청 폼 (사용자 → 관리자)
  - 승인 대기열 대시보드 (관리자)
  - 승인/거부 + 사유 입력 + 허용 기간 설정
  - 요청 상태 추적 타임라인
  - 내 요청 목록 조회

- [x] **비밀번호 볼트 관리 UI**
  - VaultSecret CRUD (값은 마스킹 표시)
  - 마스터 키 로테이션 폼
  - 자동 교체 스케줄 설정 (서버 계정별 interval_days)
  - 다음 교체 예정일 표시

- [x] **감사 리포트 조회/다운로드 UI**
  - 리포트 목록 (일간/주간/월간, 생성일시)
  - 즉시 생성 버튼 (report_type + format 선택)
  - PDF/Excel 다운로드

- [x] **SIEM 연동 설정 UI**
  - ElasticSearch 연결 설정 (hosts, 인증)
  - 연동 상태 표시 (configured 여부)

### 완료 게이트

| 검증 항목 | 합격 기준 |
|---|---|
| SSO | SSO 로그인 전체 흐름 동작 ✅ |
| 승인 워크플로우 | 요청 → 승인 → 적용 UI 흐름 ✅ |
| 비밀번호 볼트 | 볼트 관리 + 로테이션 동작 ✅ |
| 리포트 | 리포트 생성 + PDF 다운로드 ✅ |
| SIEM | 연동 설정 저장 + 상태 표시 ✅ |

---

## Phase F4: 고도화 (별도 요청 시에만 구현)

> Phase B4에 대응. 상세 계획은 Phase F3 완료 후 수립.

- [ ] SMS MFA 설정 UI
- [ ] 이상 접근 탐지 대시보드
- [ ] Slack 알림 채널 설정
- [ ] API 키 관리 UI
- [ ] LLM 기반 정책 위반 분석 대시보드
- [ ] 대화형 챗봇 UI

---

## 미해결 기술 부채 요약 (F1 + F2)

| Phase | 항목 | 우선순위 |
|-------|------|---------|
| F1 | 에러 바운더리 (React Error Boundary) | 중 |
| F1 | ProtectedRoute 초기 로딩 깜빡임 | 중 |
| F1 | WebSocket 자동 재연결 (지수 백오프) | 중 |
| F1 | guacamole 커스텀 타입 선언 파일 | 저 |
| F1 | `VITE_WS_BASE_URL` `.env.example` 명시화 | 저 |
| F2 | AsciiPlayer seek 기능 (현재 seek 버튼 없음, 재생만 가능) | 중 |
| F2 | SessionMirror: RDP 세션 미러링 (현재 SSH/Telnet만 지원) | 중 |
| F2 | Escalations: 사용자 본인 요청 UI (현재 관리자 승인 UI만 구현) | 저 |
| F2 | FileBrowser: `is_dir` 판별을 permissions 비트마스크 대신 별도 API 필드로 처리 | 저 |
