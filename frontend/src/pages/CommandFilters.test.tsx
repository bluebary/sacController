import { describe, expect, it } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { renderWithProviders } from '../test/utils'
import CommandFiltersPage from './CommandFilters'

describe('CommandFilters page', () => {
  it('renders without crashing', () => {
    renderWithProviders(<CommandFiltersPage />)
    expect(document.body).toBeInTheDocument()
  })

  it('shows Add Filter button', () => {
    renderWithProviders(<CommandFiltersPage />)
    expect(screen.getByRole('button', { name: /add filter/i })).toBeInTheDocument()
  })

  it('renders filter row from MSW data', async () => {
    renderWithProviders(<CommandFiltersPage />)
    await waitFor(() => {
      expect(screen.getByText('^rm -rf')).toBeInTheDocument()
    })
  })

  it('shows test command input', () => {
    renderWithProviders(<CommandFiltersPage />)
    expect(screen.getByPlaceholderText(/command to test/i)).toBeInTheDocument()
  })

  it('renders page title', () => {
    renderWithProviders(<CommandFiltersPage />)
    expect(screen.getByText('Command Filters')).toBeInTheDocument()
  })
})
