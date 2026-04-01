import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockRecordingsRoutes, injectTokens } from './fixtures/mocks'

test.describe('Recordings page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockRecordingsRoutes(page)
    await injectTokens(page)
    await page.goto('/recordings')
  })

  test('renders recording list', async ({ page }) => {
    await expect(page.getByText('sess-001')).toBeVisible()
  })

  test('search filter input visible', async ({ page }) => {
    await expect(page.getByPlaceholder(/session/i).first()).toBeVisible()
  })

  test('play button visible', async ({ page }) => {
    await expect(page.getByRole('button', { name: /play/i }).first()).toBeVisible()
  })

  test('SSH recording opens AsciiPlayer', async ({ page }) => {
    await page.getByRole('button', { name: /play/i }).first().click()
    await expect(page.getByRole('dialog')).toBeVisible()
  })

  test('playback modal content visible', async ({ page }) => {
    await page.getByRole('button', { name: /play/i }).first().click()
    await expect(page.locator('.ant-modal-content, .ant-modal').first()).toBeVisible()
  })
})
