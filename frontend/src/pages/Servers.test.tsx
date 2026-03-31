import { describe, expect, it } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { renderWithProviders } from '../test/utils'
import ServersPage from './Servers'

describe('Servers page', () => {
  it('renders without crashing', () => {
    renderWithProviders(<ServersPage />)
    expect(document.body).toBeInTheDocument()
  })

  it('shows Add Server button', () => {
    renderWithProviders(<ServersPage />)
    expect(screen.getByRole('button', { name: /add server/i })).toBeInTheDocument()
  })

  it('shows search input', () => {
    renderWithProviders(<ServersPage />)
    expect(screen.getByPlaceholderText(/search hostname or ip/i)).toBeInTheDocument()
  })

  it('renders table with empty state after load', async () => {
    renderWithProviders(<ServersPage />)
    await waitFor(() => {
      const emptyEls = screen.getAllByText(/no data/i)
      expect(emptyEls.length).toBeGreaterThan(0)
    })
  })

  it('renders page title', () => {
    renderWithProviders(<ServersPage />)
    expect(screen.getByText('Servers')).toBeInTheDocument()
  })
})
