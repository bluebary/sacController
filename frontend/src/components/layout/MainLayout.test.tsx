import { describe, expect, it, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import MainLayout from './MainLayout'
import { useAuthStore } from '../../stores/authStore'

function setup() {
  useAuthStore.setState({
    user: { id: 'u1', username: 'alice', email: 'a@a.com',
      is_active: true, mfa_totp_enabled: false, mfa_email_enabled: false, roles: [] },
    isAuthenticated: true,
  })
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/dashboard']}>
        <Routes>
          <Route path="/" element={<MainLayout />}>
            <Route path="dashboard" element={<div>Dashboard Content</div>} />
          </Route>
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>
  )
}

beforeEach(() => {
  useAuthStore.setState({ user: null, isAuthenticated: false })
})

describe('MainLayout', () => {
  it('renders sidebar menu item and outlet content', () => {
    setup()
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('Dashboard Content')).toBeInTheDocument()
  })

  it('renders SAC title in header', () => {
    setup()
    expect(screen.getByText(/SAC/)).toBeInTheDocument()
  })
})
