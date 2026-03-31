# SAC Frontend — Phase TF2: Playwright E2E Tests

> JobCode: 013_Q6T8V1
> Date: 2026-03-31
> Reference: plan/plan-test-frontend.md (TF2)
> Objective: Set up Playwright E2E infrastructure and write E2E tests for login flow, dashboard render, server management, and session audit log navigation

---

## Summary

This phase adds browser-level E2E testing using Playwright. Unlike TF1 (Vitest + MSW), TF2 runs against a real dev server with a real backend **or** against the dev server with Playwright's API mocking (via `page.route()`). Since the backend may not be available in all environments, we use **Playwright's built-in route interception** (no real backend needed) for the core test suite, leaving the `test:e2e:live` script for real-backend scenarios.

### Phase structure

1. Install Playwright and configure `playwright.config.ts`
2. Create E2E test infrastructure (auth fixture, page objects for Login and Dashboard)
3. Write E2E tests:
   - TF2-1: Login flow (credentials → dashboard)
   - TF2-2: Session expired → redirect to login
   - TF2-3: Dashboard page stat cards render
   - TF2-4: Servers page table render + add modal open
   - TF2-5: Logs page filter + CSV export button

---

## Prerequisites

- `@playwright/test` is NOT yet installed. Install it as a devDependency.
- Playwright requires downloading browser binaries. The `postinstall` script runs `playwright install chromium` (chromium only for CI speed).

---

## Target Files

| File | Action | Description |
|------|--------|-------------|
| `frontend/package.json` | **Modify** | Add `@playwright/test` devDep + `test:e2e` + `test:e2e:ui` scripts |
| `frontend/playwright.config.ts` | **Create** | Playwright config: chromium only, baseURL localhost:5173, route mocking |
| `frontend/tests/e2e/fixtures/auth.ts` | **Create** | Playwright fixture: authenticate and cache storageState |
| `frontend/tests/e2e/fixtures/mocks.ts` | **Create** | Shared `page.route()` mock helpers for API endpoints |
| `frontend/tests/e2e/login.spec.ts` | **Create** | Login flow E2E tests |
| `frontend/tests/e2e/dashboard.spec.ts` | **Create** | Dashboard render E2E tests |
| `frontend/tests/e2e/servers.spec.ts` | **Create** | Servers page E2E tests |
| `frontend/tests/e2e/logs.spec.ts` | **Create** | Logs page filter E2E tests |

---

## Detailed Todo

### T1. Install Playwright

```bash
cd frontend
npm install --save-dev @playwright/test
npx playwright install chromium
```

Add to `package.json` scripts:
```json
"test:e2e": "playwright test",
"test:e2e:ui": "playwright test --ui",
"test:e2e:headed": "playwright test --headed"
```

---

### T2. Playwright Config

**File:** `frontend/playwright.config.ts`

```typescript
import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: false,
  retries: 0,
  reporter: 'list',
  use: {
    baseURL: 'http://localhost:5173',
    trace: 'on-first-retry',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
  // Do NOT start webServer automatically — run `vite dev` separately
  // For CI use: webServer: { command: 'npm run dev', port: 5173, reuseExistingServer: true }
})
```

---

### T3. API Mock Fixture

**File:** `frontend/tests/e2e/fixtures/mocks.ts`

Centralise Playwright `page.route()` mocks so tests don't repeat boilerplate.

```typescript
import type { Page } from '@playwright/test'

const mockUser = {
  id: 'user-001', username: 'testuser', email: 'test@example.com',
  is_active: true, mfa_totp_enabled: false, mfa_email_enabled: false,
  roles: [{ id: 'role-001', name: 'admin' }],
}

export async function mockAuthRoutes(page: Page) {
  await page.route('**/api/auth/login', (route) =>
    route.fulfill({ json: { access_token: 'e2e-access', refresh_token: 'e2e-refresh', token_type: 'bearer' } })
  )
  await page.route('**/api/auth/me', (route) =>
    route.fulfill({ json: mockUser })
  )
  await page.route('**/api/auth/logout', (route) =>
    route.fulfill({ json: {} })
  )
  await page.route('**/api/auth/refresh', (route) =>
    route.fulfill({ json: { access_token: 'e2e-new-access', refresh_token: 'e2e-new-refresh', token_type: 'bearer' } })
  )
  await page.route('**/api/sso/providers', (route) =>
    route.fulfill({ json: [] })
  )
}

export async function mockDashboardRoutes(page: Page) {
  await page.route('**/api/assets/servers', (route) =>
    route.fulfill({ json: { total: 2, items: [
      { id: 's1', hostname: 'web-01', ip_address: '10.0.0.1', os_type: 'linux', description: null, group_id: null, tags: [] },
      { id: 's2', hostname: 'db-01', ip_address: '10.0.0.2', os_type: 'linux', description: null, group_id: null, tags: [] },
    ] } })
  )
  await page.route('**/api/sessions', (route) =>
    route.fulfill({ json: { total: 1, items: [
      { id: 'sess1', user_id: 'user-001', server_id: 's1', protocol: 'ssh', status: 'active', started_at: '2026-03-31T10:00:00' },
    ] } })
  )
  await page.route('**/api/audit/access-logs', (route) =>
    route.fulfill({ json: { total: 5, items: [] } })
  )
}

export async function mockServersRoutes(page: Page) {
  await page.route('**/api/assets/servers', (route) =>
    route.fulfill({ json: { total: 1, items: [
      { id: 's1', hostname: 'web-01', ip_address: '10.0.0.1', os_type: 'linux', description: 'Web server', group_id: null, tags: [] },
    ] } })
  )
  await page.route('**/api/assets/groups', (route) =>
    route.fulfill({ json: { total: 0, items: [] } })
  )
}

export async function mockLogsRoutes(page: Page) {
  await page.route('**/api/audit/access-logs', (route) =>
    route.fulfill({ json: { total: 0, items: [] } })
  )
}

// Helper: inject localStorage tokens so the app treats browser as authenticated
export async function injectTokens(page: Page) {
  await page.addInitScript(() => {
    localStorage.setItem('access_token', 'e2e-access')
    localStorage.setItem('refresh_token', 'e2e-refresh')
  })
}
```

---

### T4. Login E2E Tests

**File:** `frontend/tests/e2e/login.spec.ts`

```typescript
import { test, expect } from '@playwright/test'
import { mockAuthRoutes } from './fixtures/mocks'

test.describe('Login page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await page.goto('/login')
  })

  test('renders username and password fields', async ({ page }) => {
    await expect(page.getByLabel('Username')).toBeVisible()
    await expect(page.getByLabel('Password')).toBeVisible()
  })

  test('shows Login button', async ({ page }) => {
    await expect(page.getByRole('button', { name: 'Login' })).toBeVisible()
  })

  test('successful login navigates to dashboard', async ({ page }) => {
    await page.getByLabel('Username').fill('testuser')
    await page.getByLabel('Password').fill('password123')
    await page.getByRole('button', { name: 'Login' }).click()
    await expect(page).toHaveURL(/dashboard/)
  })

  test('shows error message on failed login', async ({ page }) => {
    // Override to return 401
    await page.route('**/api/auth/login', (route) =>
      route.fulfill({ status: 401, json: { detail: 'Invalid credentials' } })
    )
    await page.getByLabel('Username').fill('bad')
    await page.getByLabel('Password').fill('bad')
    await page.getByRole('button', { name: 'Login' }).click()
    await expect(page.getByText(/invalid credentials/i)).toBeVisible()
  })
})
```

---

### T5. Dashboard E2E Tests

**File:** `frontend/tests/e2e/dashboard.spec.ts`

```typescript
import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockDashboardRoutes, injectTokens } from './fixtures/mocks'

test.describe('Dashboard page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockDashboardRoutes(page)
    await injectTokens(page)
    await page.goto('/dashboard')
  })

  test('renders without crashing', async ({ page }) => {
    await expect(page.locator('body')).toBeVisible()
  })

  test('shows sidebar navigation', async ({ page }) => {
    await expect(page.getByText('Dashboard')).toBeVisible()
    await expect(page.getByText('Servers')).toBeVisible()
  })

  test('shows SAC header title', async ({ page }) => {
    await expect(page.getByText(/Secure Access Controller/)).toBeVisible()
  })

  test('shows logged-in username in header', async ({ page }) => {
    await expect(page.getByText('testuser')).toBeVisible()
  })
})
```

---

### T6. Servers E2E Tests

**File:** `frontend/tests/e2e/servers.spec.ts`

```typescript
import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockServersRoutes, injectTokens } from './fixtures/mocks'

test.describe('Servers page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockServersRoutes(page)
    await injectTokens(page)
    await page.goto('/servers')
  })

  test('renders server list', async ({ page }) => {
    await expect(page.getByText('web-01')).toBeVisible()
    await expect(page.getByText('10.0.0.1')).toBeVisible()
  })

  test('shows Add Server button', async ({ page }) => {
    await expect(page.getByRole('button', { name: /add server/i })).toBeVisible()
  })

  test('opens add server modal on button click', async ({ page }) => {
    await page.getByRole('button', { name: /add server/i }).click()
    await expect(page.getByRole('dialog')).toBeVisible()
  })

  test('search input is visible', async ({ page }) => {
    await expect(page.getByPlaceholder(/search/i)).toBeVisible()
  })
})
```

---

### T7. Logs E2E Tests

**File:** `frontend/tests/e2e/logs.spec.ts`

```typescript
import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockLogsRoutes, injectTokens } from './fixtures/mocks'

test.describe('Logs page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockLogsRoutes(page)
    await injectTokens(page)
    await page.goto('/logs')
  })

  test('renders filter bar', async ({ page }) => {
    await expect(page.getByPlaceholder('User or Asset')).toBeVisible()
  })

  test('shows Export CSV button', async ({ page }) => {
    await expect(page.getByRole('button', { name: /export csv/i })).toBeVisible()
  })

  test('shows empty state in audit table', async ({ page }) => {
    await expect(page.getByText(/no data/i)).toBeVisible()
  })

  test('filter bar Reset button is visible', async ({ page }) => {
    await expect(page.getByRole('button', { name: 'Reset' })).toBeVisible()
  })
})
```

---

## Caveats & Dependencies

1. **No webServer auto-start**: The `playwright.config.ts` does NOT start the dev server. Tests require `npm run dev` (or `vite preview`) running on port 5173. For CI, uncomment the `webServer` block.

2. **React Router and direct URL navigation**: The app uses React Router's client-side routing. Direct `page.goto('/servers')` works only if vite dev server serves `index.html` for all routes. Vite dev server does this by default. For production build testing, configure `vite preview` with `--config` to handle SPA fallback.

3. **`page.route()` vs MSW**: These are Playwright-level mocks (not MSW). They intercept at the browser network layer. `page.route('**/api/...')` uses glob patterns — the `**` prefix matches any origin.

4. **`injectTokens` timing**: `addInitScript` runs before page load but after navigation starts. It must be called before `page.goto()`.

5. **AntD Form label matching**: AntD renders `<label>` elements associated with form items. `page.getByLabel('Username')` finds the input by its associated label text. If AntD wraps differently, use `page.getByPlaceholder('Username')` as fallback.

6. **Session redirect test**: Testing "session expired → redirect" requires intercepting a specific route to return 401 after the app is already loaded. Implement this as a separate test using `page.route()` override after initial load.

7. **Playwright browser install for CI**: Add to CI workflow: `npx playwright install --with-deps chromium`. The `@playwright/test` package does NOT auto-download browsers.

---

## scripts addition for package.json

```json
"test:e2e": "playwright test",
"test:e2e:ui": "playwright test --ui",
"test:e2e:headed": "playwright test --headed"
```

---

## File Summary

```
frontend/
├── package.json                                      ← Modify
├── playwright.config.ts                              ← Create
└── tests/
    └── e2e/
        ├── fixtures/
        │   └── mocks.ts                              ← Create
        ├── login.spec.ts                             ← Create
        ├── dashboard.spec.ts                         ← Create
        ├── servers.spec.ts                           ← Create
        └── logs.spec.ts                              ← Create
```

Total: 1 package.json modification, 1 config, 5 new test files (~25 test cases).
