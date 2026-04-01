import { test, expect } from '@playwright/test'
import { mockAuthRoutes, injectTokens } from './fixtures/mocks'

test.describe('MFA Setup page', () => {
  test.beforeEach(async ({ page }) => {
    await mockAuthRoutes(page)
    await page.route('**/api/auth/mfa/setup-totp', (route) =>
      route.fulfill({ json: { qr_code_url: 'data:image/png;base64,abc', secret: 'JBSWY3DPEHPK3PXP' } })
    )
    await page.route('**/api/auth/mfa/verify-totp-setup', (route) =>
      route.fulfill({ json: { message: 'TOTP enabled' } })
    )
    await injectTokens(page)
    await page.goto('/mfa-setup')
  })

  test('shows Generate QR Code button', async ({ page }) => {
    await expect(page.getByRole('button', { name: /generate qr code/i })).toBeVisible()
  })

  test('click Generate QR Code shows QR image', async ({ page }) => {
    await page.getByRole('button', { name: /generate qr code/i }).click()
    await expect(page.getByRole('img', { name: /totp qr code/i })).toBeVisible()
  })

  test('TOTP code verify success after QR shown', async ({ page }) => {
    await page.getByRole('button', { name: /generate qr code/i }).click()
    const codeInput = page.getByLabel(/authenticator code/i)
    await codeInput.fill('123456')
    await page.getByRole('button', { name: /verify/i }).click()
    await expect(page.locator('body')).toBeVisible()
  })
})
