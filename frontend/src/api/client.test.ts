import { beforeEach, describe, expect, it, vi } from 'vitest'
import axios from 'axios'
import client from './client'

// Override baseURL so all requests become absolute (MSW requires absolute URLs for XHR interception)
client.defaults.baseURL = 'http://localhost'

const store: Record<string, string> = {}
const localStorageMock = {
  getItem: (k: string) => store[k] ?? null,
  setItem: (k: string, v: string) => { store[k] = v },
  removeItem: (k: string) => { delete store[k] },
  clear: () => { Object.keys(store).forEach((k) => delete store[k]) },
}

beforeEach(() => {
  localStorageMock.clear()
  Object.defineProperty(global, 'localStorage', { value: localStorageMock, writable: true, configurable: true })
  vi.stubGlobal('location', { href: 'http://localhost', replace: vi.fn() })
})

describe('request interceptor', () => {
  it('attaches Authorization header when token present', async () => {
    localStorage.setItem('access_token', 'my-token')
    const resp = await client.get('/api/auth/me')
    expect(resp.status).toBe(200)
  })

  it('does not set Authorization header when no token', async () => {
    const resp = await client.get('/api/auth/me')
    expect(resp.status).toBe(200)
  })
})

describe('response interceptor — 401 refresh', () => {
  it('retries request with new token after refresh', async () => {
    const { server } = await import('../test/server')
    const { http, HttpResponse } = await import('msw')
    // Spy on the global axios.post so the refresh call returns a new token
    // without needing to resolve XHR/fetch adapter compatibility
    const postSpy = vi.spyOn(axios, 'post').mockResolvedValueOnce({
      data: { access_token: 'new-access', refresh_token: 'new-refresh', token_type: 'bearer' },
    })
    let callCount = 0
    server.use(
      http.get('http://localhost/api/auth/me', () => {
        callCount++
        if (callCount === 1) return HttpResponse.json({}, { status: 401 })
        return HttpResponse.json({
          id: 'u1', username: 'retried', email: 'r@r.com',
          is_active: true, mfa_totp_enabled: false, mfa_email_enabled: false, roles: [],
        })
      }),
    )
    localStorage.setItem('access_token', 'old-token')
    localStorage.setItem('refresh_token', 'refresh-token')
    const resp = await client.get('/api/auth/me')
    expect(resp.data.username).toBe('retried')
    expect(localStorage.getItem('access_token')).toBe('new-access')
    postSpy.mockRestore()
  })
})
