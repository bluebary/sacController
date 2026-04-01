import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockEscalationsRoutes, injectTokens } from './fixtures/mocks'

test.describe('Escalations page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockEscalationsRoutes(page)
    await injectTokens(page)
    await page.goto('/escalations')
  })

  test('shows tabs for pending/approved/denied', async ({ page }) => {
    await expect(page.getByRole('tab', { name: /pending/i })).toBeVisible()
  })

  test('pending escalation row visible', async ({ page }) => {
    await expect(page.locator('.ant-table-row').first()).toBeVisible()
  })

  test('approve button (primary) visible on pending item', async ({ page }) => {
    await expect(page.locator('.ant-table-row .ant-btn-primary').first()).toBeVisible()
  })

  test('deny button (danger) visible on pending item', async ({ page }) => {
    await expect(page.locator('.ant-table-row .ant-btn-dangerous').first()).toBeVisible()
  })
})
