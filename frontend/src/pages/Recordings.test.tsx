import { describe, expect, it } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { renderWithProviders } from '../test/utils'
import RecordingsPage from './Recordings'

describe('Recordings page', () => {
  it('renders without crashing', () => {
    renderWithProviders(<RecordingsPage />)
    expect(document.body).toBeInTheDocument()
  })

  it('renders page title', () => {
    renderWithProviders(<RecordingsPage />)
    expect(screen.getByText('Recordings')).toBeInTheDocument()
  })

  it('renders recording row from MSW data', async () => {
    renderWithProviders(<RecordingsPage />)
    await waitFor(() => {
      expect(screen.getByText('sess1')).toBeInTheDocument()
    })
  })

  it('renders play button for each row', async () => {
    renderWithProviders(<RecordingsPage />)
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /play/i })).toBeInTheDocument()
    })
  })
})
