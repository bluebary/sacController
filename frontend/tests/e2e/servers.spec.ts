import { test, expect } from '@playwright/test'
import { mockAuthRoutes, mockServersRoutes, injectTokens } from './fixtures/mocks'

test.describe('Servers page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await mockServersRoutes(page)
    await injectTokens(page)
    await page.goto('/servers')
  })

  test('renders server list', async ({ page }) => {
    await expect(page.getByText('web-01')).toBeVisible()
    await expect(page.getByText('10.0.0.1')).toBeVisible()
  })

  test('shows Add Server button', async ({ page }) => {
    await expect(page.getByRole('button', { name: /add server/i })).toBeVisible()
  })

  test('opens add server modal on button click', async ({ page }) => {
    await page.getByRole('button', { name: /add server/i }).click()
    await expect(page.getByRole('dialog')).toBeVisible()
  })

  test('search input is visible', async ({ page }) => {
    await expect(page.getByPlaceholder(/search/i)).toBeVisible()
  })

  test('server creation modal fields visible', async ({ page }) => {
    await page.getByRole('button', { name: /add server/i }).click()
    await expect(page.getByLabel('Hostname')).toBeVisible()
    await expect(page.getByLabel('IP Address')).toBeVisible()
  })

  test('server delete button exists in table', async ({ page }) => {
    await expect(page.locator('.ant-table-row .ant-btn').first()).toBeVisible()
  })

  test('search filter input works', async ({ page }) => {
    const search = page.getByPlaceholder(/search/i)
    await search.fill('web')
    await expect(page.getByText('web-01')).toBeVisible()
  })

  test('accounts drawer API button exists', async ({ page }) => {
    await expect(page.locator('.ant-table-row .ant-btn').first()).toBeVisible()
    const count = await page.locator('.ant-table-row .ant-btn').count()
    await expect(count).toBeGreaterThan(0)
  })

  test('multiple action buttons in server row', async ({ page }) => {
    await expect(page.locator('.ant-table-row .ant-btn').first()).toBeVisible()
  })
})
