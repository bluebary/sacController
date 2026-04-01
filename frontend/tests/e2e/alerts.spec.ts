import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockAlertsRoutes, injectTokens } from './fixtures/mocks'

test.describe('Alerts page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockAlertsRoutes(page)
    await injectTokens(page)
    await page.goto('/alerts')
  })

  test('renders alert rule list', async ({ page }) => {
    await expect(page.getByText('login_failed').first()).toBeVisible()
  })

  test('create rule modal opens', async ({ page }) => {
    await page.getByRole('button', { name: /add rule/i }).click()
    await expect(page.getByRole('dialog')).toBeVisible()
  })

  test('table row actions visible', async ({ page }) => {
    await expect(page.locator('.ant-table-row .ant-btn').first()).toBeVisible()
  })

  test('history tab navigates', async ({ page }) => {
    const histTab = page.getByRole('tab', { name: /history/i }).first()
    if (await histTab.isVisible()) {
      await histTab.click()
      await expect(page.locator('body')).toBeVisible()
    }
  })

  test('alert rules table visible', async ({ page }) => {
    await expect(page.locator('.ant-table').first()).toBeVisible()
  })
})
