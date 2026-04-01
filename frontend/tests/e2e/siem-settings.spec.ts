import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockSiemRoutes, injectTokens } from './fixtures/mocks'

test.describe('SIEM Settings page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockSiemRoutes(page)
    await injectTokens(page)
    await page.goto('/admin/siem')
  })

  test('shows SIEM Integration title', async ({ page }) => {
    await expect(page.getByText(/SIEM Integration/i)).toBeVisible()
  })

  test('form fields visible', async ({ page }) => {
    await expect(page.locator('.ant-form-item').first()).toBeVisible()
  })

  test('save button visible', async ({ page }) => {
    await expect(page.getByRole('button', { name: /save/i })).toBeVisible()
  })
})
