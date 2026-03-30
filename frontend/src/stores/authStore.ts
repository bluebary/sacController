import { create } from 'zustand'
import { getMe, logout as apiLogout, type UserOut } from '../api/auth'

interface AuthState {
  user: UserOut | null
  isAuthenticated: boolean
  setTokens: (accessToken: string, refreshToken: string) => void
  loadUser: () => Promise<void>
  logout: () => Promise<void>
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: !!localStorage.getItem('access_token'),

  setTokens: (accessToken, refreshToken) => {
    localStorage.setItem('access_token', accessToken)
    localStorage.setItem('refresh_token', refreshToken)
    set({ isAuthenticated: true })
  },

  loadUser: async () => {
    try {
      const res = await getMe()
      set({ user: res.data, isAuthenticated: true })
    } catch {
      localStorage.clear()
      set({ user: null, isAuthenticated: false })
    }
  },

  logout: async () => {
    const refreshToken = localStorage.getItem('refresh_token') ?? ''
    try {
      await apiLogout(refreshToken)
    } catch {
      // ignore
    }
    localStorage.clear()
    set({ user: null, isAuthenticated: false })
  },
}))
