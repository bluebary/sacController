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

  test('shows Export button', async ({ page }) => {
    await expect(page.getByRole('button', { name: /export/i })).toBeVisible()
  })

  test('shows empty state in audit table', async ({ page }) => {
    await expect(page.locator('.ant-empty-description')).toBeVisible()
  })

  test('filter bar Reset button is visible', async ({ page }) => {
    await expect(page.getByRole('button', { name: 'Reset' })).toBeVisible()
  })
})
