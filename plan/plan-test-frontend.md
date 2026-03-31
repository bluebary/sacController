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
| TF1 remaining | 잔여 컴포넌트 + 페이지 단위 테스트 | ⬜ 승인 대기 (012_P9W2R4) |
| TF2 | Playwright E2E 테스트 | ⬜ 승인 대기 (013_Q6T8V1) |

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

### Phase TF2: 통합/E2E 테스트

> 목표: 주요 사용자 시나리오 브라우저 검증
> 선행 조건: TF1 완료 + Backend API 안정 (T2+)
> 도구: Playwright

#### TF2-1: Playwright 인프라

- [ ] **Playwright 설정**
  - `playwright.config.ts` — baseURL, 브라우저 설정
  - `tests/e2e/` 디렉터리 구조
  - 인증 상태 재사용 (`storageState`)

#### TF2-2: 인증 흐름 E2E

- [ ] **로그인 → MFA → 대시보드 진입**
  - 로그인 폼 입력 → 제출
  - MFA 코드 입력 (TOTP)
  - 대시보드 페이지 도달 확인

- [ ] **세션 만료 → 자동 리다이렉트**
  - 토큰 만료 후 API 호출 → 로그인 페이지로 이동

- [ ] **권한 없는 페이지 접근 → 리다이렉트**
  - viewer로 `/users` 접근 → 대시보드로 리다이렉트

#### TF2-3: 서버 관리 E2E

- [ ] **서버 등록 → 목록 표시**
  - 서버 생성 폼 작성 → 제출 → 목록에 표시 확인

- [ ] **서버 → SSH 접속 → 명령어 실행**
  - 서버 선택 → 터미널 탭 열림 → 프롬프트 표시 확인

#### TF2-4: 관리 기능 E2E

- [ ] **녹화 목록 → 재생**
- [ ] **명령어 필터 생성 → 패턴 테스트**
- [ ] **알림 규칙 생성**
- [ ] **로그 조회 + 필터링**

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
