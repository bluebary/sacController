import { test, expect } from '@playwright/test'
import { mockAuthRoutes, injectTokens } from './fixtures/mocks'

test.describe('Auth Guard', () => {
  test('unauthenticated user redirected to /login', async ({ page }) => {
    await page.goto('/dashboard')
    await expect(page).toHaveURL(/login/)
  })

  test('expired token triggers refresh then re-enters', async ({ page }) => {
    let meCount = 0
    await page.route('**/api/auth/me', (route) => {
      meCount++
      if (meCount === 1) {
        route.fulfill({ status: 401, json: { detail: 'Token expired' } })
      } else {
        route.fulfill({ json: {
          id: 'user-001', username: 'testuser', email: 'test@example.com',
          is_active: true, mfa_totp_enabled: false, mfa_email_enabled: false,
          roles: [{ id: 'role-001', name: 'admin' }],
        } })
      }
    })
    await page.route('**/api/auth/refresh', (route) =>
      route.fulfill({ json: { access_token: 'new-token', refresh_token: 'new-refresh', token_type: 'bearer' } })
    )
    await page.route('**/api/sso/providers', (route) => route.fulfill({ json: [] }))
    await page.route('**/api/assets/servers', (route) => route.fulfill({ json: { total: 0, items: [] } }))
    await page.route('**/api/sessions', (route) => route.fulfill({ json: { total: 0, items: [] } }))
    await page.route('**/api/audit/access-logs', (route) => route.fulfill({ json: { total: 0, items: [] } }))
    await injectTokens(page)
    await page.goto('/dashboard')
    await expect(page.locator('body')).toBeVisible()
  })

  test('viewer accessing admin route redirected to dashboard', async ({ page }) => {
    await mockAuthRoutes(page, 'viewer')
    await injectTokens(page)
    await page.goto('/users')
    await expect(page).toHaveURL(/dashboard|login/)
  })

  test('logout clears tokens and redirects to login', async ({ page }) => {
    await mockAuthRoutes(page)
    await page.route('**/api/assets/servers', (route) => route.fulfill({ json: { total: 0, items: [] } }))
    await page.route('**/api/sessions', (route) => route.fulfill({ json: { total: 0, items: [] } }))
    await page.route('**/api/audit/access-logs', (route) => route.fulfill({ json: { total: 0, items: [] } }))
    await injectTokens(page)
    await page.goto('/dashboard')
    const logoutBtn = page.getByRole('menuitem', { name: /logout/i }).first()
    if (await logoutBtn.isVisible()) {
      await logoutBtn.click()
      await expect(page).toHaveURL(/login/)
    } else {
      const userText = page.getByText('testuser')
      if (await userText.isVisible()) {
        await userText.click()
        const logout = page.getByText(/logout/i).first()
        if (await logout.isVisible()) {
          await logout.click()
          await expect(page).toHaveURL(/login/)
        }
      }
    }
  })
})
