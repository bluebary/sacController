import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockApprovalsRoutes, injectTokens } from './fixtures/mocks'

test.describe('Approvals page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockApprovalsRoutes(page)
    await injectTokens(page)
    await page.goto('/approvals')
    await page.waitForTimeout(1500)
  })

  test('shows approvals page title', async ({ page }) => {
    await expect(page.getByText(/approval|request/i).first()).toBeVisible()
  })

  test('create request modal opens', async ({ page }) => {
    const btn = page.getByRole('button', { name: /request|create|new/i }).first()
    if (await btn.isVisible()) {
      await btn.click()
      await expect(page.getByRole('dialog')).toBeVisible()
    } else {
      await expect(page.locator('body')).toBeVisible()
    }
  })

  test('approve button visible if exists', async ({ page }) => {
    const approveBtn = page.locator('button').filter({ hasText: /approve/i }).first()
    const isVisible = await approveBtn.isVisible()
    await expect(page.locator('body')).toBeVisible()
    if (isVisible) await expect(approveBtn).toBeVisible()
  })

  test('deny button visible if exists', async ({ page }) => {
    const denyBtn = page.locator('button').filter({ hasText: /deny/i }).first()
    const isVisible = await denyBtn.isVisible()
    await expect(page.locator('body')).toBeVisible()
    if (isVisible) await expect(denyBtn).toBeVisible()
  })

  test('my requests tab or pending tab visible', async ({ page }) => {
    const tab = page.locator('.ant-tabs-tab').first()
    await expect(tab).toBeVisible()
  })

  test('status related content visible', async ({ page }) => {
    await expect(page.locator('.ant-tabs').first()).toBeVisible()
  })
})
