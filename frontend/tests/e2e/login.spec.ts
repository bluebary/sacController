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
    // axios interceptor redirects back to /login on 401 without refresh token
    await expect(page).toHaveURL(/login/)
    await expect(page.getByRole('button', { name: 'Login' })).toBeVisible()
  })
})
