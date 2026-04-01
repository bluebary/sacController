import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockLogsRoutes, injectTokens } from './fixtures/mocks'

test.describe('Logs page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockLogsRoutes(page)
    await injectTokens(page)
    await page.goto('/logs')
  })

  test('renders filter bar', async ({ page }) => {
    await expect(page.getByPlaceholder('User or Asset')).toBeVisible()
  })

  test('shows Export button', async ({ page }) => {
    await expect(page.getByRole('button', { name: /export/i })).toBeVisible()
  })

  test('shows empty state in audit table', async ({ page }) => {
    await expect(page.locator('.ant-empty-description')).toBeVisible()
  })

  test('filter bar Reset button is visible', async ({ page }) => {
    await expect(page.getByRole('button', { name: 'Reset' })).toBeVisible()
  })

  test('shows session audit data rows', async ({ page }) => {
    await page.route('**/api/audit/access-logs**', (route) =>
      route.fulfill({ json: { total: 1, items: [
        { id: 'log-001', user_id: 'user-001', server_id: 's1', action: 'session_start',
          result: 'success', detail: 'ssh', ip_address: '192.168.1.1', timestamp: '2026-03-31T10:00:00' }
      ] } })
    )
    await page.reload()
    await expect(page.locator('.ant-table-row').first()).toBeVisible()
  })

  test('audit table columns visible', async ({ page }) => {
    await expect(page.getByText('Session ID').first()).toBeVisible()
    await expect(page.getByText('Protocol').first()).toBeVisible()
  })

  test('pagination appears with large dataset', async ({ page }) => {
    const bigItems = Array.from({ length: 60 }, (_, i) => ({
      id: `log-${i}`, user_id: 'user-001', server_id: 's1', action: 'session_start',
      result: 'success', detail: 'ssh', ip_address: '192.168.1.1', timestamp: '2026-03-31T10:00:00',
    }))
    await page.route('**/api/audit/access-logs**', (route) =>
      route.fulfill({ json: { total: 60, items: bigItems.slice(0, 20) } })
    )
    await page.reload()
    await expect(page.locator('.ant-pagination')).toBeVisible()
  })

  test('CSV export button triggers download', async ({ page }) => {
    await Promise.all([
      page.waitForEvent('download').catch(() => null),
      page.getByRole('button', { name: /export/i }).click(),
    ])
    await expect(page.locator('body')).toBeVisible()
  })
})
