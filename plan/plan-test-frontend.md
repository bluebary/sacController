# SAC Frontend 테스트 계획서

> 작성일: 2026-03-29
> 기반 문서: plan/plan-test.md (전체 인덱스), plan/plan-frontend.md
> 대상 범위: Phase F1 ~ F3 Frontend 코드
> 상태: **미착수**
> 우선순위: 낮음 — Backend 테스트 완료 후 필요 시 진행

### 진행 현황

| Phase | 설명 | 상태 |
|-------|------|------|
| TF1 infra + core | 테스트 인프라 + 스토어/인터셉터/감사 컴포넌트 | ✅ 완료 (011_T7F3K9) |
| TF1 remaining | 잔여 컴포넌트 + 페이지 단위 테스트 | ✅ 완료 (012_P9W2R4) |
| TF2 infra | Playwright E2E 인프라 + 기본 시나리오 16개 | ✅ 완료 (013_Q6T8V1) |
| **TF3** | **Playwright E2E 전체 통합 테스트 (112개)** | **✅ 완료 (015_W8K4N6)** |

---

## 1. 테스트 전략

### 테스트 피라미드

```
        ╱  E2E (Playwright)  ╲        — 브라우저 전체 흐름
       ╱  통합 테스트           ╲      — 컴포넌트 + API mock
      ╱  단위 테스트              ╲    — 스토어, 유틸, 컴포넌트
```

### 도구 선정

| 도구 | 용도 | 근거 |
|------|------|------|
| **Vitest** | 단위/통합 테스트 러너 | Vite 네이티브 통합, Jest 호환 API, 빠른 실행 |
| **React Testing Library (RTL)** | 컴포넌트 렌더링 테스트 | 사용자 관점 테스트, React 공식 권장 |
| **MSW (Mock Service Worker)** | API 요청 mock | 네트워크 레벨 인터셉트, 실제 fetch/axios 동작 유지 |
| **Playwright** | E2E 브라우저 테스트 | 크로스 브라우저, 안정적인 자동 대기 |

---

## 2. 테스트 환경 구성

### 2.1 필요 의존성

```json
{
  "devDependencies": {
    "vitest": "^3.0",
    "@testing-library/react": "^16.0",
    "@testing-library/jest-dom": "^6.0",
    "@testing-library/user-event": "^14.0",
    "msw": "^2.0",
    "jsdom": "^25.0",
    "@playwright/test": "^1.50"
  }
}
```

### 2.2 Vitest 설정

```typescript
// vitest.config.ts
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    include: ['src/**/*.test.{ts,tsx}'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html'],
      include: ['src/**/*.{ts,tsx}'],
      exclude: ['src/test/**', 'src/**/*.d.ts'],
    },
  },
});
```

### 2.3 MSW 핸들러 구성

```typescript
// src/test/handlers.ts
import { http, HttpResponse } from 'msw';

export const handlers = [
  // 인증 API mock
  http.post('/api/auth/login', () => {
    return HttpResponse.json({
      access_token: 'mock-jwt-token',
      refresh_token: 'mock-refresh-token',
      user: { id: 1, username: 'testuser', roles: ['admin'] },
    });
  }),

  // 서버 목록 mock
  http.get('/api/assets/servers', () => {
    return HttpResponse.json({
      items: [
        { id: 1, hostname: 'test-server', ip: '10.0.0.1', protocol: 'ssh' },
      ],
      total: 1,
    });
  }),

  // ... 기타 엔드포인트
];
```

### 2.4 E2E 환경 (Playwright)

```
[E2E 테스트 실행]
  │
  ├── docker-compose.test.yml up (Backend + DB + Redis)
  ├── Frontend dev server (vite dev)
  │
  ├── Playwright 브라우저 자동화
  │     ├── 로그인 → MFA → 대시보드
  │     ├── 서버 등록 → SSH 접속
  │     └── 관리 기능 (사용자, 역할, 로그)
  │
  └── 종료 + 정리
```

### 2.5 CI 환경 (GitHub Actions)

```yaml
# .github/workflows/test-frontend.yml
name: SAC Frontend Test Suite

on: [push, pull_request]

jobs:
  test-unit:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: frontend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '22' }
      - run: npm ci
      - run: npx vitest run --coverage

  test-e2e:
    if: github.event_name == 'workflow_dispatch'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '22' }
      - run: npx playwright install --with-deps
      - run: cd frontend && npm ci
      # Backend 기동 후 E2E 실행
      - run: docker compose -f docker/docker-compose.test.yml up -d --wait
      - run: cd frontend && npx playwright test
      - run: docker compose -f docker/docker-compose.test.yml down -v
```

---

## 3. Phase 별 테스트 계획

### Phase TF1: 테스트 인프라 + 단위 테스트

> 목표: 테스트 환경 구축 + 핵심 로직 단위 테스트
> 선행 조건: 없음 (Backend T1과 병렬 가능)

#### TF1-1: 테스트 인프라

- [ ] **Vitest + RTL 설정**
  - `vitest.config.ts` 생성
  - `src/test/setup.ts` — jest-dom matchers, MSW 서버 설정
  - `src/test/handlers.ts` — 주요 API mock 핸들러

- [ ] **MSW 핸들러 구성**
  - 인증 API (`/api/auth/*`) — login, refresh, logout
  - 자산 API (`/api/assets/*`) — servers, groups, accounts
  - RBAC API (`/api/rbac/*`) — roles, permissions
  - 감사 API (`/api/audit/*`) — access-logs, command-logs
  - 세션 API (`/api/sessions/*`) — 활성 세션
  - 기타 B2/B3 API (recordings, command-filters, escalations, alerts, vault, workflow, sso, siem, reports)

#### TF1-2: Zustand 스토어 단위 테스트

- [ ] **test authStore**
  - login → 토큰 저장 + 사용자 정보 설정
  - logout → 상태 초기화
  - token refresh → 새 토큰 갱신
  - MFA 단계 전환 (mfa_required → totp/email 입력)

- [ ] **test sessionStore** (존재 시)
  - 세션 생성/종료 상태 관리
  - 활성 탭 관리

#### TF1-3: API 클라이언트 단위 테스트

- [ ] **test axios 인터셉터**
  - 요청 시 Authorization 헤더 자동 첨부
  - 401 응답 → token refresh → 재요청
  - refresh 실패 → 로그아웃 + 리다이렉트

#### TF1-4: 컴포넌트 단위 테스트

- [ ] **인증 관련**
  - LoginForm — 입력 검증, 제출, 에러 표시
  - MfaSetup — QR 코드 표시, 단계별 UI

- [ ] **레이아웃**
  - MainLayout — 사이드바 렌더링, 메뉴 항목
  - Header — 사용자 정보 표시, 로그아웃 버튼

- [ ] **데이터 테이블**
  - Servers 페이지 — 서버 목록 렌더링, 필터, 페이지네이션
  - Users 페이지 — 사용자 목록, 역할 배지
  - Logs 페이지 — 탭 전환, 필터 동작

- [ ] **터미널/RDP**
  - XtermTerminal — 마운트/언마운트 시 리소스 정리
  - GuacamoleDisplay — 캔버스 렌더링 (기본 마운트 확인)

- [ ] **관리 기능 (B2/B3)**
  - Recordings — 목록 렌더링, 재생기 선택 분기
  - CommandFilters — CRUD 폼, 패턴 테스트
  - Escalations — 탭 전환, 승인/거부 모달
  - Alerts — 규칙 CRUD 폼
  - FileBrowser — 디렉터리 탐색, 업로드 UI
  - Vault — 시크릿 목록 (값 마스킹 확인)
  - SsoSettings — 프로바이더 CRUD
  - Reports — 생성 폼, 다운로드 버튼

---

### ✅ Phase TF2: Playwright E2E 인프라 + 기본 시나리오

> 완료: 013_Q6T8V1 (2026-03-31)
> Walkthrough: [walkthrough_20260331_013_Q6T8V1.md](walkthrough_20260331_013_Q6T8V1.md)

- [x] Playwright 설치 + `playwright.config.ts` (Chromium, baseURL localhost:5173)
- [x] `tests/e2e/fixtures/mocks.ts` — `page.route()` 기반 API mock 헬퍼
- [x] `login.spec.ts` — 4개 (폼 렌더, 로그인 성공/실패)
- [x] `dashboard.spec.ts` — 4개 (렌더, 사이드바, 헤더)
- [x] `servers.spec.ts` — 4개 (목록, 추가 버튼, 모달, 검색)
- [x] `logs.spec.ts` — 4개 (필터, 내보내기, 빈 상태)

**총 16개 테스트 통과**

---

### Phase TF3: Playwright E2E 전체 통합 테스트 (014_M3X7R2)

> 목표: F1~F3 전체 20개 페이지, 94개 API 엔드포인트에 대한 종합 E2E 테스트
> 선행 조건: TF2 완료
> 현재 상태: ⬜ 계획 수립 완료
> 총 테스트: 기존 16개 + 신규 83개 = **99개**

#### 테스트 전략

1. **API Mock 기반**: `page.route()`로 백엔드 없이 독립 실행
2. **사용자 시나리오 중심**: 단순 렌더링이 아닌 CRUD 흐름 + 상호작용
3. **권한 분리**: 일반 사용자(viewer) vs 관리자(admin) 시나리오 구분
4. **기존 패턴 재사용**: `mockAuthRoutes()`, `injectTokens()` 확장

#### 파일 구조

```
tests/e2e/
├── fixtures/
│   ├── mocks.ts              ← 기존 (확장)
│   ├── mock-data.ts          ← NEW: 공용 mock 데이터 상수
│   └── helpers.ts            ← NEW: 공용 헬퍼 (인증 후 이동 등)
├── login.spec.ts             ← 기존 (확장: +4)
├── mfa-setup.spec.ts         ← NEW
├── dashboard.spec.ts         ← 기존 (확장: +3)
├── servers.spec.ts           ← 기존 (확장: +6)
├── logs.spec.ts              ← 기존 (확장: +5)
├── users.spec.ts             ← NEW
├── roles.spec.ts             ← NEW
├── terminal.spec.ts          ← NEW
├── rdp.spec.ts               ← NEW
├── recordings.spec.ts        ← NEW
├── session-monitor.spec.ts   ← NEW
├── command-filters.spec.ts   ← NEW
├── escalations.spec.ts       ← NEW
├── file-browser.spec.ts      ← NEW
├── alerts.spec.ts            ← NEW
├── approvals.spec.ts         ← NEW
├── sso-settings.spec.ts      ← NEW
├── vault.spec.ts             ← NEW
├── reports.spec.ts           ← NEW
├── siem-settings.spec.ts     ← NEW
├── navigation.spec.ts        ← NEW
└── auth-guard.spec.ts        ← NEW
```

#### 구현 Phase 1: 인프라 확장 + 공용 헬퍼

**`fixtures/mock-data.ts`** — 공용 mock 데이터
- `MOCK_USER` (admin), `MOCK_VIEWER` (viewer 역할)
- `MOCK_SERVERS`, `MOCK_ROLES`, `MOCK_ACCESS_LOGS`, `MOCK_RECORDINGS` 등

**`fixtures/helpers.ts`** — 공용 헬퍼
- `setupAuthenticatedPage(page, role?)` — 토큰 주입 + auth mock 설정
- `navigateAs(page, path, role?)` — 인증 후 특정 페이지 이동

**`fixtures/mocks.ts`** — 기존 확장
- 각 페이지별 mock 함수 추가

#### 구현 Phase 2: F1 (MVP) 기능 테스트

##### `login.spec.ts` 확장 (기존 4 + 신규 4 = 8개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 5 | MFA TOTP 단계 전환 | 로그인 시 `mfa_required: true` → TOTP 입력 화면 |
| 6 | MFA 이메일 코드 단계 전환 | 이메일 MFA → 코드 입력 화면 |
| 7 | 토큰 만료 시 로그인 리다이렉트 | `/api/auth/me` 401 → `/login` |
| 8 | SSO 프로바이더 버튼 표시 | SSO providers 존재 시 버튼 렌더링 |

##### `mfa-setup.spec.ts` (신규 3개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | QR코드 표시 | setup-totp API → QR 이미지 + 시크릿 키 |
| 2 | TOTP 코드 입력 후 완료 | 6자리 입력 → verify-totp-setup → 성공 |
| 3 | 잘못된 코드 에러 | 잘못된 코드 → 에러 표시 |

##### `dashboard.spec.ts` 확장 (기존 4 + 신규 3 = 7개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 5 | 통계 카드 데이터 표시 | 서버 수, 세션 수 등 Statistic 값 |
| 6 | 최근 접근 로그 테이블 렌더 | access-logs 데이터 행 확인 |
| 7 | 사이드바 메뉴 네비게이션 | 메뉴 클릭 → URL 이동 |

##### `servers.spec.ts` 확장 (기존 4 + 신규 6 = 10개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 5 | 서버 생성 모달 제출 | 폼 작성 → Submit → API 호출 + 목록 갱신 |
| 6 | 서버 수정 | 편집 → 모달 pre-filled → Submit |
| 7 | 서버 삭제 확인 | 삭제 → Confirm → API |
| 8 | 검색 필터 동작 | 검색어 입력 → 필터링 |
| 9 | 계정 매핑 Drawer | 서버 행 클릭 → Drawer + 계정 목록 |
| 10 | 계정 추가/삭제 | Drawer 내 계정 추가 → 삭제 |

##### `users.spec.ts` (신규 6개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 사용자 목록 렌더 | 테이블 + 데이터 |
| 2 | 사용자 생성 모달 | Create → 폼 → Submit |
| 3 | 사용자 삭제 | Delete → Confirm → API |
| 4 | 역할 할당 | Tag + Select로 추가 |
| 5 | 역할 제거 | Tag 닫기 → API |
| 6 | MFA 상태 배지 | TOTP/Email/None 배지 |

##### `roles.spec.ts` (신규 5개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 역할 목록 렌더 | 테이블 + 데이터 |
| 2 | 역할 생성 | Create Modal → Submit |
| 3 | 역할 삭제 | Delete → Confirm |
| 4 | 권한 추가 | Permission Modal → resource:action |
| 5 | 권한 제거 | 항목 삭제 |

##### `terminal.spec.ts` (신규 4개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 서버/계정 선택 폼 렌더 | 드롭다운 + 프로토콜 선택 |
| 2 | 세션 생성 → 탭 추가 | Connect → 새 터미널 탭 |
| 3 | 복수 탭 전환 | 탭 2개 → 전환 |
| 4 | 탭 닫기 | X 버튼 → 탭 제거 |

> Note: Xterm.js WebSocket은 mock 불가 → 세션 생성 API + 탭 UI까지만 테스트

##### `rdp.spec.ts` (신규 3개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 서버 선택 폼 렌더 | RDP 서버 목록 + Connect |
| 2 | 세션 생성 요청 | Connect → proxy/session API |
| 3 | Disconnect 버튼 | 세션 활성 시 버튼 표시 |

> Note: Guacamole canvas는 WebSocket 의존 → UI + API 호출까지만 테스트

##### `logs.spec.ts` 확장 (기존 4 + 신규 5 = 9개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 5 | Access Log 데이터 표시 | 로그 행 렌더링 |
| 6 | Command Log 탭 전환 | 탭 → Command Logs API |
| 7 | 날짜 범위 필터 | DatePicker → 필터 API |
| 8 | 페이지네이션 | 2페이지 → offset API |
| 9 | CSV 내보내기 | Export → 다운로드 트리거 |

#### 구현 Phase 3: F2 (강화) 기능 테스트

##### `recordings.spec.ts` (신규 5개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 녹화 목록 렌더 | 테이블 + 항목 |
| 2 | 검색/필터 | 세션 ID/사용자 필터 |
| 3 | SSH 재생 → AsciiPlayer | .cast → AsciiPlayer |
| 4 | RDP 재생 → GuacPlayer | 기타 → GuacPlayer |
| 5 | 재생 컨트롤 | Play/Pause, 속도 버튼 |

##### `session-monitor.spec.ts` (신규 4개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 활성 세션 목록 | 세션 테이블 |
| 2 | 강제 종료 | Kill → Confirm → DELETE API |
| 3 | 세션 미러 Drawer | 행 클릭 → Mirror Drawer |
| 4 | 빈 세션 상태 | 0개 → Empty |

##### `command-filters.spec.ts` (신규 5개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 필터 목록 렌더 | whitelist/blacklist 표시 |
| 2 | 필터 생성 | Create → 패턴/타입 → Submit |
| 3 | 필터 수정 | Edit → Submit |
| 4 | 필터 삭제 | Delete → Confirm |
| 5 | 패턴 테스트 | 명령어 → Test → 결과 |

##### `escalations.spec.ts` (신규 4개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 탭 분류 렌더 | pending/approved/denied/all |
| 2 | 승인 Modal | Approve → 시간+사유 → Submit |
| 3 | 거부 Modal | Deny → 사유 → Submit |
| 4 | 빈 상태 | Empty 표시 |

##### `file-browser.spec.ts` (신규 5개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 서버 → 디렉터리 목록 | ls API → 파일/폴더 테이블 |
| 2 | 디렉터리 탐색 | 폴더 클릭 → Breadcrumb + 하위 목록 |
| 3 | 파일 다운로드 | Download 버튼 |
| 4 | 파일 업로드 영역 | Upload Dragger |
| 5 | 전송 로그 탭 | Logs 탭 → 이력 |

##### `alerts.spec.ts` (신규 5개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 알림 규칙 목록 | 규칙 테이블 |
| 2 | 규칙 생성 | 이벤트/채널/대상 → Submit |
| 3 | 규칙 삭제 | Delete → Confirm |
| 4 | 알림 이력 탭 | History 탭 → 이력 테이블 |
| 5 | 이력 필터 | 이벤트 타입별 필터 |

#### 구현 Phase 4: F3 (엔터프라이즈) 기능 테스트

##### `sso-settings.spec.ts` (신규 5개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 프로바이더 목록 | LDAP/SAML/OIDC 목록 |
| 2 | 프로바이더 생성 | 타입 + config → Submit |
| 3 | 프로바이더 수정 | Edit → Submit |
| 4 | 프로바이더 삭제 | Delete → Confirm |
| 5 | 타입별 폼 분기 | LDAP/SAML/OIDC 각 필드 |

##### `approvals.spec.ts` (신규 6개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 승인 대기열 (관리자) | Pending 테이블 |
| 2 | 요청 생성 | 서버/사유 → Submit |
| 3 | 승인 처리 | Approve → 기간+사유 |
| 4 | 거부 처리 | Deny → 사유 |
| 5 | 내 요청 목록 | My Requests 탭 |
| 6 | 상태 타임라인 | 상태 변경 이력 |

##### `vault.spec.ts` (신규 5개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 시크릿 목록 | 마스킹된 테이블 |
| 2 | 시크릿 생성 | name/value → Submit |
| 3 | 시크릿 삭제 | Delete → Confirm |
| 4 | 마스터 키 로테이션 | Rotate → Confirm → API |
| 5 | 교체 스케줄 목록 | Rotation Schedules |

##### `reports.spec.ts` (신규 4개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 리포트 목록 | 일간/주간/월간 테이블 |
| 2 | 즉시 생성 | type+format → API |
| 3 | PDF 다운로드 | Download 트리거 |
| 4 | 빈 상태 | Empty |

##### `siem-settings.spec.ts` (신규 3개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 설정 폼 렌더 | ES hosts, 인증 필드 |
| 2 | 설정 저장 | Save → PUT API |
| 3 | 연동 상태 표시 | configured → 배지 |

#### 구현 Phase 5: 크로스커팅 테스트

##### `navigation.spec.ts` (신규 5개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 사이드바 전체 메뉴 (admin) | 모든 메뉴 표시 |
| 2 | 사이드바 접기/펼치기 | collapse 토글 |
| 3 | 각 메뉴 → URL 이동 | 전체 메뉴 네비게이션 |
| 4 | viewer 시 admin 메뉴 숨김 | admin 전용 비표시 |
| 5 | 헤더 사용자 드롭다운 | 프로필 + 로그아웃 |

##### `auth-guard.spec.ts` (신규 4개)

| # | 시나리오 | 검증 |
|---|---------|------|
| 1 | 미인증 → /login | 토큰 없이 /dashboard → /login |
| 2 | 토큰 만료 → 리프레시 | me 401 → refresh → 재진입 |
| 3 | viewer → /users 차단 | 권한 없는 경로 → 리다이렉트 |
| 4 | 로그아웃 → /login | 토큰 삭제 + 상태 초기화 |

#### 테스트 수 요약

| Phase | 영역 | 신규 | 확장 | 소계 |
|-------|------|------|------|------|
| 2 | F1 MVP | 21 | +18 | 39 |
| 3 | F2 강화 | 28 | — | 28 |
| 4 | F3 엔터프라이즈 | 23 | — | 23 |
| 5 | 크로스커팅 | 9 | — | 9 |
| | **합계** | **81** | **+18** | **99** |

기존 16개 + 신규 83개 = **총 99개 테스트**

#### 구현 순서

1. **Phase 1**: 인프라 (`mock-data.ts`, `helpers.ts`, `mocks.ts` 확장)
2. **Phase 2**: F1 기능 (login → mfa → dashboard → servers → users → roles → terminal → rdp → logs)
3. **Phase 3**: F2 기능 (recordings → session-monitor → command-filters → escalations → file-browser → alerts)
4. **Phase 4**: F3 기능 (sso → approvals → vault → reports → siem)
5. **Phase 5**: 크로스커팅 (navigation → auth-guard)

각 Phase 완료 시 `npx playwright test` 전체 통과 확인.

---

## 4. 커버리지 목표

| 영역 | 목표 커버리지 | 비고 |
|------|-------------|------|
| Zustand 스토어 | 90%+ | 핵심 상태 관리 |
| API 클라이언트 (인터셉터) | 90%+ | 인증 흐름 핵심 |
| 페이지 컴포넌트 | 70%+ | 렌더링 + 기본 인터랙션 |
| 공통 컴포넌트 | 80%+ | 재사용 로직 |
| **전체** | **70%+** | |

---

## 5. 테스트 디렉터리 구조 (목표)

```
frontend/
├── vitest.config.ts
├── playwright.config.ts
├── src/
│   ├── test/
│   │   ├── setup.ts                # Vitest setup (jest-dom, MSW)
│   │   ├── handlers.ts             # MSW API mock 핸들러
│   │   ├── server.ts               # MSW 서버 인스턴스
│   │   └── utils.tsx               # 테스트 유틸 (renderWithProviders 등)
│   │
│   ├── stores/
│   │   ├── authStore.ts
│   │   └── authStore.test.ts       # 스토어 단위 테스트
│   │
│   ├── api/
│   │   ├── client.ts
│   │   └── client.test.ts          # 인터셉터 단위 테스트
│   │
│   ├── pages/
│   │   ├── Dashboard.tsx
│   │   ├── Dashboard.test.tsx      # 페이지 단위 테스트
│   │   ├── Servers.tsx
│   │   ├── Servers.test.tsx
│   │   └── ...
│   │
│   └── components/
│       ├── terminal/
│       │   ├── XtermTerminal.tsx
│       │   └── XtermTerminal.test.tsx
│       └── ...
│
└── tests/
    └── e2e/                         # Playwright E2E
        ├── auth.spec.ts
        ├── servers.spec.ts
        ├── terminal.spec.ts
        ├── admin.spec.ts
        └── fixtures/
            └── auth.ts             # 인증 상태 fixture
```

---

## 6. 실행 명령어

```bash
# 단위/통합 테스트
cd frontend && npx vitest run

# 단위/통합 (watch 모드)
cd frontend && npx vitest

# 커버리지 포함
cd frontend && npx vitest run --coverage

# E2E (Playwright)
cd frontend && npx playwright test

# E2E (UI 모드)
cd frontend && npx playwright test --ui

# 특정 파일
cd frontend && npx vitest run src/stores/authStore.test.ts
```
