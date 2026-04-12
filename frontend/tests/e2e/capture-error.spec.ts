import { test, expect } from '@playwright/test';

test('capture console errors', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', exception => {
    console.log(`Uncaught exception: "${exception}"`);
    errors.push(exception.toString());
  });
  
  page.on('requestfailed', request => {
    console.log(`Request failed: ${request.url()} - ${request.failure()?.errorText}`);
  });

  page.on('response', response => {
    if (response.status() >= 400) {
      console.log(`Response error: ${response.status()} ${response.url()}`);
    }
  });

  page.on('console', msg => {
    if (msg.type() === 'error') {
      console.log(`Console error: "${msg.text()}"`);
    }
  });

  await page.goto('http://localhost:5173/login');
  await page.fill('input[type="text"]', 'admin');
  await page.fill('input[type="password"]', '123Qwe!@#');
  await page.click('button[type="submit"]');

  // Wait for dashboard to load
  await page.waitForURL('**/dashboard');
  
  console.log('Navigating to Users page...');
  await page.click('text=Users');
  
  // Wait to see if error occurs
  await page.waitForTimeout(2000);
  
  // check if screen is blank (e.g. body has no specific content)
  const html = await page.content();
  console.log('HTML length:', html.length);
  const text = await page.innerText('body');
  console.log('Body Text:', text.slice(0, 100));
});
