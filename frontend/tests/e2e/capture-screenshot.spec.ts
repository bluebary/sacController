import { test, expect } from '@playwright/test';

test('take screenshot of Users page', async ({ page }) => {
  await page.goto('http://localhost:5173/login');
  await page.fill('input[type="text"]', 'admin');
  await page.fill('input[type="password"]', '123Qwe!@#');
  await page.click('button[type="submit"]');

  await page.waitForURL('**/dashboard');
  
  await page.click('text=Users');
  
  // Wait a bit
  await page.waitForTimeout(2000);
  
  // Take screenshot
  await page.screenshot({ path: 'users_page.png', fullPage: true });
});
