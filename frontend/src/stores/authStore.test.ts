import { beforeEach, describe, expect, it } from 'vitest'
import { act, renderHook } from '@testing-library/react'
import { useAuthStore } from './authStore'

beforeEach(() => {
  localStorage.clear()
  useAuthStore.setState({ user: null, isAuthenticated: false })
})

describe('setTokens', () => {
  it('stores tokens in localStorage and sets isAuthenticated', () => {
    const { result } = renderHook(() => useAuthStore())
    act(() => result.current.setTokens('acc', 'ref'))
    expect(localStorage.getItem('access_token')).toBe('acc')
    expect(localStorage.getItem('refresh_token')).toBe('ref')
    expect(result.current.isAuthenticated).toBe(true)
  })
})

describe('loadUser', () => {
  it('sets user and isAuthenticated on success', async () => {
    localStorage.setItem('access_token', 'tok')
    const { result } = renderHook(() => useAuthStore())
    await act(() => result.current.loadUser())
    expect(result.current.user?.username).toBe('testuser')
    expect(result.current.isAuthenticated).toBe(true)
  })

  it('clears state on failure', async () => {
    const { server } = await import('../test/server')
    const { http, HttpResponse } = await import('msw')
    server.use(http.get('/api/auth/me', () => HttpResponse.json({}, { status: 401 })))
    const { result } = renderHook(() => useAuthStore())
    await act(() => result.current.loadUser())
    expect(result.current.user).toBeNull()
    expect(result.current.isAuthenticated).toBe(false)
  })
})

describe('logout', () => {
  it('clears localStorage and resets state', async () => {
    localStorage.setItem('access_token', 'tok')
    localStorage.setItem('refresh_token', 'ref')
    useAuthStore.setState({ isAuthenticated: true })
    const { result } = renderHook(() => useAuthStore())
    await act(() => result.current.logout())
    expect(localStorage.getItem('access_token')).toBeNull()
    expect(result.current.isAuthenticated).toBe(false)
  })
})
