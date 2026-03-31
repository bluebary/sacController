import { describe, expect, it } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { renderWithProviders } from '../test/utils'
import UsersPage from './Users'

describe('Users page', () => {
  it('renders without crashing', () => {
    renderWithProviders(<UsersPage />)
    expect(document.body).toBeInTheDocument()
  })

  it('shows Add User button', () => {
    renderWithProviders(<UsersPage />)
    expect(screen.getByRole('button', { name: /add user/i })).toBeInTheDocument()
  })

  it('renders user row from MSW data', async () => {
    renderWithProviders(<UsersPage />)
    await waitFor(() => {
      expect(screen.getByText('alice')).toBeInTheDocument()
    })
  })

  it('shows role badge', async () => {
    renderWithProviders(<UsersPage />)
    await waitFor(() => {
      expect(screen.getByText('admin')).toBeInTheDocument()
    })
  })

  it('renders page title', () => {
    renderWithProviders(<UsersPage />)
    expect(screen.getByText('Users')).toBeInTheDocument()
  })
})
