import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockReportsRoutes, injectTokens } from './fixtures/mocks'

test.describe('Reports page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockReportsRoutes(page)
    await injectTokens(page)
    await page.goto('/admin/reports')
  })

  test('shows report list', async ({ page }) => {
    await expect(page.locator('.ant-table').first()).toBeVisible()
  })

  test('generate report modal opens', async ({ page }) => {
    await page.getByRole('button', { name: /generate|create/i }).click()
    await expect(page.getByRole('dialog')).toBeVisible()
  })

  test('download button visible', async ({ page }) => {
    await expect(page.locator('button').filter({ hasText: /download/i }).first()).toBeVisible()
  })

  test('report type tag shown', async ({ page }) => {
    await expect(page.getByText('monthly')).toBeVisible()
  })
})
