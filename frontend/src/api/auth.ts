import client from './client'

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
}

export interface UserOut {
  id: string
  username: string
  email: string
  is_active: boolean
  mfa_totp_enabled: boolean
  mfa_email_enabled: boolean
  roles: Array<{ id: string; name: string }>
}

export interface MfaSessionResponse {
  mfa_required: boolean
  mfa_type: string
  mfa_session_token: string
}

export const login = (username: string, password: string) =>
  client.post<TokenResponse | MfaSessionResponse>('/api/auth/login', { username, password })

export const verifyMfaTotp = (sessionToken: string, code: string) =>
  client.post<TokenResponse>('/api/auth/mfa/verify-totp', {
    mfa_session_token: sessionToken,
    totp_code: code,
  })

export const verifyMfaEmail = (sessionToken: string, code: string) =>
  client.post<TokenResponse>('/api/auth/mfa/verify-email', {
    mfa_session_token: sessionToken,
    email_code: code,
  })

export const sendEmailCode = (sessionToken: string) =>
  client.post('/api/auth/mfa/send-email-code', { mfa_session_token: sessionToken })

export const getMe = () => client.get<UserOut>('/api/auth/me')

export const logout = (refreshToken: string) =>
  client.post('/api/auth/logout', { refresh_token: refreshToken })

export const setupTotp = () => client.post<{ qr_code_url: string; secret: string }>('/api/auth/mfa/setup-totp')

export const verifyTotpSetup = (code: string) =>
  client.post('/api/auth/mfa/verify-totp-setup', { totp_code: code })
