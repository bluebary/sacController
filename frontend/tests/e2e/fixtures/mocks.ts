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

export async function injectTokens(page: Page) {
  await page.addInitScript(() => {
    localStorage.setItem('access_token', 'e2e-access')
    localStorage.setItem('refresh_token', 'e2e-refresh')
  })
}
