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
    await expect(page.getByText('Dashboard').first()).toBeVisible()
    await expect(page.getByText('Servers').first()).toBeVisible()
  })

  test('shows SAC header title', async ({ page }) => {
    await expect(page.getByText(/Secure Access Controller/)).toBeVisible()
  })

  test('shows logged-in username in header', async ({ page }) => {
    await expect(page.getByText('testuser')).toBeVisible()
  })
})
