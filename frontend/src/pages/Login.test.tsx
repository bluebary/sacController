import { describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithProviders } from '../test/utils'
import Login from './Login'

vi.mock('react-router', async () => {
  const actual = await vi.importActual('react-router')
  return { ...actual, useNavigate: () => vi.fn() }
})

describe('Login page', () => {
  it('renders username and password fields', () => {
    renderWithProviders(<Login />)
    expect(screen.getByLabelText(/username/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument()
  })

  it('shows login button', () => {
    renderWithProviders(<Login />)
    expect(screen.getByRole('button', { name: /^login$/i })).toBeInTheDocument()
  })

  it('submits and stores tokens on success', async () => {
    renderWithProviders(<Login />)
    await userEvent.type(screen.getByLabelText(/username/i), 'testuser')
    await userEvent.type(screen.getByLabelText(/password/i), 'password123')
    await userEvent.click(screen.getByRole('button', { name: /^login$/i }))
    await waitFor(() => {
      expect(localStorage.getItem('access_token')).toBe('mock-access')
    })
  })
})
