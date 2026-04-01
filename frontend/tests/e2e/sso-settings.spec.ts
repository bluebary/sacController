import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockSsoRoutes, injectTokens } from './fixtures/mocks'

test.describe('SSO Settings page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockSsoRoutes(page)
    await injectTokens(page)
    await page.goto('/admin/sso')
  })

  test('shows SSO provider list', async ({ page }) => {
    await expect(page.getByText('Corp LDAP')).toBeVisible()
  })

  test('create provider modal opens', async ({ page }) => {
    await page.getByRole('button', { name: /add provider/i }).click()
    await expect(page.getByRole('dialog')).toBeVisible()
  })

  test('edit provider button visible', async ({ page }) => {
    await expect(page.locator('.ant-table-row .ant-btn').first()).toBeVisible()
  })

  test('delete provider button exists', async ({ page }) => {
    await expect(page.locator('.ant-table-row .ant-btn-dangerous').first()).toBeVisible()
  })

  test('provider type tag shown in list', async ({ page }) => {
    await expect(page.getByText('LDAP').first()).toBeVisible()
  })
})
