# SAC Frontend

SAC(Secure Access Controller) 웹 프론트엔드 — 서버 접근 통제·감사·관리를 위한 관리자 대시보드.

## 기술 스택

| 항목 | 기술 |
|------|------|
| Framework | React 19 + TypeScript 5.9 |
| Build | Vite 8 |
| UI | Ant Design 6, @ant-design/icons |
| 상태 관리 | Zustand 5 |
| 서버 상태 | TanStack Query 5 |
| 라우팅 | React Router 7 |
| HTTP | Axios |
| WebSSH/Telnet | xterm.js 6 (+ fit, web-links 애드온) |
| WebRDP | guacamole-common-js |
| 단위 테스트 | Vitest 4 + Testing Library + MSW 2 |
| E2E 테스트 | Playwright (Chromium) |

## 시작하기

```bash
npm install
npm run dev          # http://localhost:5173
```

백엔드 API는 Vite proxy를 통해 연결된다 (`vite.config.ts` 참고).

## 스크립트

| 명령어 | 설명 |
|--------|------|
| `npm run dev` | 개발 서버 실행 |
| `npm run build` | TypeScript 빌드 + Vite 프로덕션 번들 |
| `npm run lint` | ESLint 실행 |
| `npm run preview` | 프로덕션 빌드 프리뷰 |
| `npm test` | Vitest 단위 테스트 실행 |
| `npm run test:watch` | Vitest watch 모드 |
| `npm run test:coverage` | 커버리지 포함 테스트 |
| `npm run test:e2e` | Playwright E2E 테스트 (dev server 자동 시작) |
| `npm run test:e2e:ui` | Playwright UI 모드 |
| `npm run test:e2e:headed` | Playwright headed 모드 |

## 프로젝트 구조

```
frontend/
├── src/
│   ├── api/            # Axios 클라이언트, API 함수
│   ├── components/     # 재사용 컴포넌트 (audit, layout, rdp, terminal)
│   ├── pages/          # 페이지 컴포넌트 (Dashboard, Login, Servers, Users, Logs, …)
│   ├── stores/         # Zustand 스토어 (auth, session)
│   ├── utils/          # 유틸리티 함수
│   └── test/           # 테스트 설정 (MSW handlers, setup, utils)
├── tests/
│   └── e2e/            # Playwright E2E 테스트
│       └── fixtures/   # 공통 mock 헬퍼
├── vitest.config.ts    # Vitest 설정
└── playwright.config.ts # Playwright 설정
```

## 테스트

- **단위 테스트** (76개): `npm test` — Vitest + jsdom + MSW로 API 모킹
- **E2E 테스트** (16개): `npm run test:e2e` — Playwright + `page.route()`로 API 모킹, 백엔드 불필요

E2E 테스트 최초 실행 시 Chromium 설치 필요:

```bash
npx playwright install chromium
```
