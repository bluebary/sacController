import { describe, expect, it, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import Header from './Header'
import { useAuthStore } from '../../stores/authStore'

function setup() {
  useAuthStore.setState({
    user: { id: 'u1', username: 'bob', email: 'b@b.com',
      is_active: true, mfa_totp_enabled: false, mfa_email_enabled: false, roles: [] },
    isAuthenticated: true,
  })
  render(<MemoryRouter><Header /></MemoryRouter>)
}

beforeEach(() => {
  useAuthStore.setState({ user: null, isAuthenticated: false })
})

describe('Header', () => {
  it('displays username from auth store', () => {
    setup()
    expect(screen.getByText('bob')).toBeInTheDocument()
  })

  it('displays SAC title', () => {
    setup()
    expect(screen.getByText(/Secure Access Controller/)).toBeInTheDocument()
  })

  it('shows User avatar icon', () => {
    setup()
    const avatar = document.querySelector('.ant-avatar')
    expect(avatar).toBeInTheDocument()
  })
})
