import { test } from '@playwright/test';

test('print /api/auth/me response', async ({ request }) => {
  const loginRes = await request.post('http://localhost:5173/api/auth/login', {
    data: { username: 'admin', password: '123Qwe!@#' }
  });
  const loginJson = await loginRes.json();
  console.log('Login Response:', loginJson);

  const meRes = await request.get('http://localhost:5173/api/auth/me', {
    headers: {
      'Authorization': `Bearer ${loginJson.access_token}`
    }
  });
  const meJson = await meRes.json();
  console.log('User Profile:', JSON.stringify(meJson, null, 2));
});
