import type { Page } from '@playwright/test'
import {
  MOCK_USER, MOCK_VIEWER, MOCK_SERVERS, MOCK_ROLES, MOCK_USERS,
  MOCK_ACCESS_LOGS, MOCK_RECORDINGS, MOCK_ACTIVE_SESSIONS,
  MOCK_COMMAND_FILTERS, MOCK_ESCALATIONS, MOCK_ALERTS,
  MOCK_SSO_PROVIDERS, MOCK_VAULT_SECRETS, MOCK_ROTATION_SCHEDULES,
  MOCK_REPORTS, MOCK_APPROVALS, MOCK_ACCOUNTS,
} from './mock-data'

export async function mockAuthRoutes(page: Page, role: 'admin' | 'viewer' = 'admin') {
  const user = role === 'viewer' ? MOCK_VIEWER : MOCK_USER
  await page.route('**/api/auth/login', (route) =>
    route.fulfill({ json: { access_token: 'e2e-access', refresh_token: 'e2e-refresh', token_type: 'bearer' } })
  )
  await page.route('**/api/auth/me', (route) =>
    route.fulfill({ json: user })
  )
  await page.route('**/api/auth/logout', (route) =>
    route.fulfill({ json: {} })
  )
  await page.route('**/api/auth/refresh', (route) =>
    route.fulfill({ json: { access_token: 'e2e-new-access', refresh_token: 'e2e-new-refresh', token_type: 'bearer' } })
  )
  await page.route('**/api/auth/sso/providers', (route) =>
    route.fulfill({ json: [] })
  )
}

export async function mockDashboardRoutes(page: Page) {
  await page.route('**/api/assets/servers', (route) =>
    route.fulfill({ json: { total: 2, items: MOCK_SERVERS } })
  )
  await page.route('**/api/audit/sessions**', (route) =>
    route.fulfill({ json: { total: 1, items: MOCK_ACTIVE_SESSIONS } })
  )
  await page.route('**/api/audit/access-logs**', (route) =>
    route.fulfill({ json: { total: 1, items: MOCK_ACCESS_LOGS } })
  )
}

export async function mockServersRoutes(page: Page) {
  await page.route('**/api/assets/servers', (route) =>
    route.fulfill({ json: { total: 1, items: [MOCK_SERVERS[0]] } })
  )
  await page.route('**/api/assets/server-groups', (route) =>
    route.fulfill({ json: { total: 0, items: [] } })
  )
  await page.route('**/api/assets/servers/*/accounts', (route) =>
    route.fulfill({ json: { total: 1, items: MOCK_ACCOUNTS } })
  )
}

export async function mockLogsRoutes(page: Page) {
  await page.route('**/api/audit/access-logs**', (route) =>
    route.fulfill({ json: { total: 0, items: [] } })
  )
  await page.route('**/api/audit/command-logs**', (route) =>
    route.fulfill({ json: { total: 0, items: [] } })
  )
}

export async function mockUsersRoutes(page: Page) {
  await page.route('**/api/users', (route) =>
    route.fulfill({ json: { total: 2, items: MOCK_USERS } })
  )
  await page.route('**/api/rbac/roles', (route) =>
    route.fulfill({ json: MOCK_ROLES })
  )
}

export async function mockRolesRoutes(page: Page) {
  await page.route('**/api/rbac/roles', (route) =>
    route.fulfill({ json: MOCK_ROLES })
  )
}

export async function mockTerminalRoutes(page: Page) {
  await page.route('**/api/assets/servers', (route) =>
    route.fulfill({ json: { total: 2, items: MOCK_SERVERS } })
  )
  await page.route('**/api/assets/servers/*/accounts', (route) =>
    route.fulfill({ json: { total: 1, items: MOCK_ACCOUNTS } })
  )
  await page.route('**/api/proxy/session', (route) =>
    route.fulfill({ json: { session_id: 'sess-new-001', token: 'ws-token' } })
  )
}

export async function mockRecordingsRoutes(page: Page) {
  await page.route('**/api/audit/recordings*', (route) =>
    route.fulfill({ json: { total: 2, items: MOCK_RECORDINGS } })
  )
}

export async function mockSessionMonitorRoutes(page: Page) {
  await page.route('**/api/audit/sessions**', (route) =>
    route.fulfill({ json: { total: 1, items: MOCK_ACTIVE_SESSIONS } })
  )
}


export async function mockCommandFiltersRoutes(page: Page) {
  await page.route('**/api/policies/command-filters', (route) => {
    if (route.request().url().includes('/test')) {
      route.fulfill({ json: { blocked: false, matches: [] } })
    } else {
      route.fulfill({ json: MOCK_COMMAND_FILTERS })
    }
  })
}

export async function mockEscalationsRoutes(page: Page) {
  await page.route('**/api/escalations', (route) =>
    route.fulfill({ json: MOCK_ESCALATIONS })
  )
}

export async function mockFileBrowserRoutes(page: Page) {
  await page.route('**/api/sftp/*/ls**', (route) =>
    route.fulfill({ json: { items: [
      { name: 'etc', type: 'directory', size: 0, modified: '2026-03-31T10:00:00' },
      { name: 'readme.txt', type: 'file', size: 1024, modified: '2026-03-31T10:00:00' },
    ] } })
  )
  await page.route('**/api/sftp/*/logs*', (route) =>
    route.fulfill({ json: [] })
  )
  await page.route('**/api/assets/servers', (route) =>
    route.fulfill({ json: { total: 2, items: MOCK_SERVERS } })
  )
  await page.route('**/api/assets/servers/*/accounts', (route) =>
    route.fulfill({ json: { total: 1, items: MOCK_ACCOUNTS } })
  )
}

export async function mockAlertsRoutes(page: Page) {
  await page.route('**/api/alerts/rules', (route) =>
    route.fulfill({ json: MOCK_ALERTS })
  )
  await page.route('**/api/alerts/history*', (route) =>
    route.fulfill({ json: { total: 0, items: [] } })
  )
}

export async function mockSsoRoutes(page: Page) {
  await page.route('**/api/auth/sso/providers', (route) =>
    route.fulfill({ json: MOCK_SSO_PROVIDERS })
  )
}

export async function mockApprovalsRoutes(page: Page) {
  await page.route(
    (url) => /\/api\/approvals($|\?|\/)/.test(new URL(url).pathname),
    (route) => route.fulfill({ json: MOCK_APPROVALS })
  )
  await page.route('**/api/assets/servers', (route) =>
    route.fulfill({ json: { total: 2, items: MOCK_SERVERS } })
  )
}

export async function mockVaultRoutes(page: Page) {
  await page.route('**/api/vault/secrets', (route) =>
    route.fulfill({ json: MOCK_VAULT_SECRETS })
  )
  await page.route('**/api/vault/rotation-schedules', (route) =>
    route.fulfill({ json: MOCK_ROTATION_SCHEDULES })
  )
}

export async function mockReportsRoutes(page: Page) {
  await page.route('**/api/audit/reports', (route) =>
    route.fulfill({ json: MOCK_REPORTS })
  )
}

export async function mockSiemRoutes(page: Page) {
  await page.route('**/api/settings/siem', (route) =>
    route.fulfill({ json: { hosts: ['http://es:9200'], username: 'elastic', configured: true } })
  )
}

export async function injectTokens(page: Page) {
  await page.addInitScript(() => {
    localStorage.setItem('access_token', 'e2e-access')
    localStorage.setItem('refresh_token', 'e2e-refresh')
  })
}
