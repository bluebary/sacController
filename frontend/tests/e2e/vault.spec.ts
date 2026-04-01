import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockVaultRoutes, injectTokens } from './fixtures/mocks'

test.describe('Vault page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockVaultRoutes(page)
    await injectTokens(page)
    await page.goto('/admin/vault')
  })

  test('shows masked secret list', async ({ page }) => {
    await expect(page.getByText('db-password')).toBeVisible()
  })

  test('create secret modal opens', async ({ page }) => {
    await page.getByRole('button', { name: /add secret/i }).click()
    await expect(page.getByRole('dialog')).toBeVisible()
  })

  test('delete secret button exists in table', async ({ page }) => {
    await expect(page.locator('.ant-table-row .ant-btn-dangerous').first()).toBeVisible()
  })

  test('rotate master key button visible', async ({ page }) => {
    await expect(page.getByRole('button', { name: /rotate master key/i })).toBeVisible()
  })

  test('rotation schedules tab visible', async ({ page }) => {
    await expect(page.getByRole('tab', { name: /rotation schedules/i })).toBeVisible()
  })
})
