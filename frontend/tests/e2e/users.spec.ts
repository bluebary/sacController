import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockUsersRoutes, injectTokens } from './fixtures/mocks'

test.describe('Users page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockUsersRoutes(page)
    await injectTokens(page)
    await page.goto('/users')
  })

  test('renders user list', async ({ page }) => {
    await expect(page.getByText('testuser').first()).toBeVisible()
  })

  test('create user modal opens', async ({ page }) => {
    await page.getByRole('button', { name: /add user|create user/i }).click()
    await expect(page.getByRole('dialog')).toBeVisible()
  })

  test('delete user confirm', async ({ page }) => {
    let deleted = false
    await page.route('**/api/rbac/users/*', (route) => {
      if (route.request().method() === 'DELETE') {
        deleted = true
        route.fulfill({ status: 204, body: '' })
      } else {
        route.continue()
      }
    })
    const deleteBtn = page.locator('button').filter({ hasText: /delete/i }).first()
    if (await deleteBtn.isVisible()) {
      await deleteBtn.click()
      const ok = page.getByRole('button', { name: /ok|yes/i }).last()
      if (await ok.isVisible()) await ok.click()
      await expect(deleted).toBe(true)
    }
  })

  test('role assign button visible', async ({ page }) => {
    await expect(page.getByRole('button', { name: /roles/i }).first()).toBeVisible()
  })

  test('MFA TOTP badge shown', async ({ page }) => {
    await expect(page.getByText('TOTP')).toBeVisible()
  })

  test('MFA None badge shown', async ({ page }) => {
    await expect(page.getByText('None')).toBeVisible()
  })
})
