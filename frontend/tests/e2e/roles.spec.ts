import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockRolesRoutes, injectTokens } from './fixtures/mocks'

test.describe('Roles page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockRolesRoutes(page)
    await injectTokens(page)
    await page.goto('/roles')
  })

  test('renders role list', async ({ page }) => {
    await expect(page.getByRole('cell', { name: 'admin', exact: true }).first()).toBeVisible()
    await expect(page.getByRole('cell', { name: 'viewer', exact: true }).first()).toBeVisible()
  })

  test('create role modal opens', async ({ page }) => {
    await page.getByRole('button', { name: /add role/i }).click()
    await expect(page.getByRole('dialog')).toBeVisible()
  })

  test('delete role confirm visible', async ({ page }) => {
    const deleteBtn = page.locator('button[aria-label*="delete"], .ant-btn-dangerous').first()
    await expect(deleteBtn).toBeVisible()
  })

  test('permissions button visible', async ({ page }) => {
    await expect(page.getByRole('button', { name: /permissions/i }).first()).toBeVisible()
  })

  test('permissions modal opens', async ({ page }) => {
    await page.getByRole('button', { name: /permissions/i }).first().click()
    await expect(page.getByRole('dialog')).toBeVisible()
  })
})
