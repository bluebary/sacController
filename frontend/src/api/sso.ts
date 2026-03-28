import client from './client'

export interface SSOProvider {
  id: string
  name: string
  provider_type: 'ldap' | 'saml' | 'oidc'
  is_active: boolean
  created_at: string
}

export interface SSOProviderCreate {
  name: string
  provider_type: 'ldap' | 'saml' | 'oidc'
  is_active: boolean
  config: Record<string, unknown>
}

export interface SSOProviderUpdate {
  name?: string
  is_active?: boolean
  config?: Record<string, unknown>
}

export const listSSOProviders = () =>
  client.get<SSOProvider[]>('/api/auth/sso/providers')

export const createSSOProvider = (data: SSOProviderCreate) =>
  client.post<SSOProvider>('/api/auth/sso/providers', data)

export const updateSSOProvider = (id: string, data: SSOProviderUpdate) =>
  client.patch<SSOProvider>(`/api/auth/sso/providers/${id}`, data)

export const deleteSSOProvider = (id: string) =>
  client.delete(`/api/auth/sso/providers/${id}`)

export const ldapLogin = (providerId: string, username: string, password: string) =>
  client.post<{ access_token: string; refresh_token: string }>(
    `/api/auth/sso/providers/${providerId}/login/ldap`,
    { username, password },
  )

export const getOidcAuthUrl = (providerId: string) =>
  client.get<{ authorization_url: string; state: string; code_verifier: string }>(
    `/api/auth/sso/providers/${providerId}/login/oidc`,
  )

export const oidcCallback = (providerId: string, code: string, codeVerifier: string) =>
  client.post<{ access_token: string; refresh_token: string }>(
    `/api/auth/sso/callback/oidc/${providerId}`,
    { code, code_verifier: codeVerifier },
  )
