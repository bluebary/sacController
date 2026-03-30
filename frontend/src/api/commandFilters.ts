import client from './client'

export interface CommandFilter {
  id: string
  pattern: string
  filter_type: 'whitelist' | 'blacklist'
  action: 'block' | 'warn'
  is_active: boolean
  created_at: string
}

export interface CommandFilterCreate {
  pattern: string
  filter_type: 'whitelist' | 'blacklist'
  action: 'block' | 'warn'
  is_active: boolean
}

export interface TestResult {
  command: string
  blocked: boolean
  matches: Array<{ id: string; pattern: string; filter_type: string; action: string }>
}

export const listCommandFilters = () =>
  client.get<CommandFilter[]>('/api/policies/command-filters')

export const createCommandFilter = (data: CommandFilterCreate) =>
  client.post<CommandFilter>('/api/policies/command-filters', data)

export const updateCommandFilter = (id: string, data: CommandFilterCreate) =>
  client.put<CommandFilter>(`/api/policies/command-filters/${id}`, data)

export const deleteCommandFilter = (id: string) =>
  client.delete(`/api/policies/command-filters/${id}`)

export const testCommandFilter = (command: string) =>
  client.post<TestResult>('/api/policies/command-filters/test', { command })
