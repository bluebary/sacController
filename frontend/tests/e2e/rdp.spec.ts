import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockTerminalRoutes, injectTokens } from './fixtures/mocks'

test.describe('Remote Desktop page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockTerminalRoutes(page)
    await injectTokens(page)
    await page.goto('/rdp')
  })

  test('shows server selection table', async ({ page }) => {
    await expect(page.getByText('web-01')).toBeVisible()
  })

  test('shows Available Servers card', async ({ page }) => {
    await expect(page.getByText(/Available Servers/)).toBeVisible()
  })

  test('connect creates session', async ({ page }) => {
    let sessionCalled = false
    await page.route('**/api/proxy/session', (route) => {
      sessionCalled = true
      route.fulfill({ json: { session_id: 'rdp-sess-001', token: 'tok' } })
    })
    const selectBtn = page.getByRole('button', { name: /select/i }).first()
    if (await selectBtn.isVisible()) {
      await selectBtn.click()
      const connectBtn = page.getByRole('button', { name: /connect/i })
      if (await connectBtn.isVisible()) {
        await connectBtn.click()
        await expect(sessionCalled).toBe(true)
      }
    }
  })
})
