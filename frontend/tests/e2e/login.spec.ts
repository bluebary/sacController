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

  test('stays on login page after failed login', async ({ page }) => {
    await page.route('**/api/auth/login', (route) =>
      route.fulfill({ status: 401, json: { detail: 'Invalid credentials' } })
    )
    await page.getByLabel('Username').fill('bad')
    await page.getByLabel('Password').fill('bad')
    await page.getByRole('button', { name: 'Login' }).click()
    await expect(page).toHaveURL(/login/)
    await expect(page.getByRole('button', { name: 'Login' })).toBeVisible()
  })

  test('MFA TOTP step shown when mfa_required', async ({ page }) => {
    await page.route('**/api/auth/login', (route) =>
      route.fulfill({ json: { mfa_required: true, mfa_type: 'totp', temp_token: 'tmp-tok' } })
    )
    await page.getByLabel('Username').fill('testuser')
    await page.getByLabel('Password').fill('password123')
    await page.getByRole('button', { name: 'Login' }).click()
    await expect(page.getByText(/totp|authenticator|code/i).first()).toBeVisible()
  })

  test('token expiry redirects to login', async ({ page }) => {
    await page.addInitScript(() => {
      localStorage.setItem('access_token', 'expired-token')
    })
    await page.route('**/api/auth/me', (route) =>
      route.fulfill({ status: 401, json: { detail: 'Token expired' } })
    )
    await page.route('**/api/auth/refresh', (route) =>
      route.fulfill({ status: 401, json: { detail: 'Refresh token expired' } })
    )
    await page.goto('/dashboard')
    await expect(page).toHaveURL(/login/)
  })

  test('SSO provider button shown when providers exist', async ({ page }) => {
    await page.route('**/api/auth/sso/providers', (route) =>
      route.fulfill({ json: [{ id: 'sso-1', name: 'Corp LDAP', provider_type: 'ldap', is_active: true }] })
    )
    await page.reload()
    await expect(page.getByText(/Corp LDAP|SSO|LDAP/i).first()).toBeVisible()
  })
})
