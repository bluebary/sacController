import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockTerminalRoutes, injectTokens } from './fixtures/mocks'

test.describe('Terminal page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockTerminalRoutes(page)
    await injectTokens(page)
    await page.goto('/terminal')
  })

  test('shows server list table', async ({ page }) => {
    await expect(page.getByText('web-01')).toBeVisible()
  })

  test('shows Terminal title', async ({ page }) => {
    await expect(page.getByText('Terminal').first()).toBeVisible()
  })

  test('select server button is visible', async ({ page }) => {
    await expect(page.getByRole('button', { name: /select/i }).first()).toBeVisible()
  })

  test('select server button is visible and enabled', async ({ page }) => {
    const selectBtn = page.getByRole('button', { name: /select/i }).first()
    await expect(selectBtn).toBeVisible()
    await expect(selectBtn).toBeEnabled()
  })
})
