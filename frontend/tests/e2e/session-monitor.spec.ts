import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockSessionMonitorRoutes, injectTokens } from './fixtures/mocks'

test.describe('Session Monitor page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockSessionMonitorRoutes(page)
    await page.route('**/ws/**', (route) => route.abort())
    await injectTokens(page)
    await page.goto('/sessions')
  })

  test('renders active session list', async ({ page }) => {
    await expect(page.getByText('sess-001')).toBeVisible()
  })

  test('session table is visible', async ({ page }) => {
    await expect(page.locator('.ant-table').first()).toBeVisible()
  })

  test('action buttons visible in table row', async ({ page }) => {
    await expect(page.locator('.ant-table-row .ant-btn').first()).toBeVisible()
  })

  test('empty state when no sessions', async ({ page }) => {
    await page.route('**/api/audit/sessions**', (route) =>
      route.fulfill({ json: { total: 0, items: [] } })
    )
    await page.route('**/ws/**', (route) => route.abort())
    await page.reload()
    await page.waitForTimeout(2000)
    await expect(page.locator('.ant-empty').first()).toBeVisible()
  })
})
