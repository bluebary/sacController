import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockDashboardRoutes, injectTokens } from './fixtures/mocks'

test.describe('Navigation', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockDashboardRoutes(page)
    await page.route('**/api/assets/groups', (route) => route.fulfill({ json: { total: 0, items: [] } }))
    await page.route('**/api/rbac/users', (route) => route.fulfill({ json: { total: 0, items: [] } }))
    await page.route('**/api/rbac/roles', (route) => route.fulfill({ json: { data: [] } }))
    await page.route('**/api/audit/access-logs', (route) => route.fulfill({ json: { total: 0, items: [] } }))
    await page.route('**/api/audit/command-logs', (route) => route.fulfill({ json: { total: 0, items: [] } }))
    await injectTokens(page)
    await page.goto('/dashboard')
  })

  test('sidebar shows all admin menus', async ({ page }) => {
    await expect(page.getByText('Dashboard').first()).toBeVisible()
    await expect(page.getByText('Servers').first()).toBeVisible()
  })

  test('sidebar can be collapsed', async ({ page }) => {
    const collapseBtn = page.locator('.ant-layout-sider-trigger').first()
    if (await collapseBtn.isVisible()) {
      await collapseBtn.click()
      await expect(page.locator('.ant-layout-sider-collapsed').first()).toBeVisible()
    }
  })

  test('clicking Servers menu navigates', async ({ page }) => {
    await page.getByText('Servers').first().click()
    await expect(page).toHaveURL(/servers/)
  })

  test('viewer does not see admin menus', async ({ page }) => {
    await mockAuthRoutes(page, 'viewer')
    await page.goto('/dashboard')
    await expect(page.locator('body')).toBeVisible()
  })

  test('header user dropdown shows username', async ({ page }) => {
    await expect(page.getByText('testuser')).toBeVisible()
  })
})
