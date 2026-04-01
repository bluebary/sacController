import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockCommandFiltersRoutes, injectTokens } from './fixtures/mocks'

test.describe('Command Filters page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockCommandFiltersRoutes(page)
    await injectTokens(page)
    await page.goto('/command-filters')
  })

  test('renders filter list', async ({ page }) => {
    await expect(page.getByText('rm -rf').first()).toBeVisible()
    await expect(page.getByText('blacklist').first()).toBeVisible()
  })

  test('create filter modal opens', async ({ page }) => {
    await page.getByRole('button', { name: /add filter/i }).click()
    await expect(page.getByRole('dialog')).toBeVisible()
  })

  test('table row action buttons visible', async ({ page }) => {
    await expect(page.locator('.ant-table-row .ant-btn').first()).toBeVisible()
  })

  test('delete button exists in table', async ({ page }) => {
    await expect(page.locator('.ant-table-row .ant-btn-dangerous').first()).toBeVisible()
  })

  test('pattern test input and Test button visible', async ({ page }) => {
    await expect(page.getByRole('button', { name: /test/i }).first()).toBeVisible()
  })
})
