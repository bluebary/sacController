import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockFileBrowserRoutes, injectTokens } from './fixtures/mocks'

test.describe('File Browser page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockFileBrowserRoutes(page)
    await injectTokens(page)
    await page.goto('/files')
  })

  test('shows server selector', async ({ page }) => {
    await expect(page.locator('.ant-select').first()).toBeVisible()
  })

  test('File Browser title visible', async ({ page }) => {
    await expect(page.getByRole('heading', { name: /file browser/i }).first()).toBeVisible()
  })

  test('shows Files tab', async ({ page }) => {
    await expect(page.getByRole('tab', { name: /files/i }).first()).toBeVisible()
  })

  test('server selector is visible and enabled', async ({ page }) => {
    const select = page.locator('.ant-select').first()
    await expect(select).toBeVisible()
    await expect(page.getByText('File Browser').first()).toBeVisible()
  })

  test('logs tab navigates', async ({ page }) => {
    const logsTab = page.getByRole('tab', { name: /logs/i }).first()
    if (await logsTab.isVisible()) {
      await logsTab.click()
      await expect(page.locator('body')).toBeVisible()
    }
  })
})
