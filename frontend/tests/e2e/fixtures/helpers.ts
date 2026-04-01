import type { Page } from '@playwright/test'
import { mockAuthRoutes, injectTokens } from './mocks'

export async function setupAuthenticatedPage(page: Page, role: 'admin' | 'viewer' = 'admin') {
  await mockAuthRoutes(page, role)
  await injectTokens(page)
}

export async function navigateAs(page: Page, path: string, role: 'admin' | 'viewer' = 'admin') {
  await mockAuthRoutes(page, role)
  await injectTokens(page)
  await page.goto(path)
}
