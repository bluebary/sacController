import { message } from '../utils/message'
import { useEffect, useState } from 'react'
import { Button, Card, Divider, Form, Input, Space, Typography } from 'antd'
import { useNavigate, useSearchParams } from 'react-router'
import { login, verifyMfaTotp, verifyMfaEmail, sendEmailCode, type MfaSessionResponse } from '../api/auth'
import { listSSOProviders, ldapLogin, getOidcAuthUrl, oidcCallback, type SSOProvider } from '../api/sso'
import { useAuthStore } from '../stores/authStore'

type Step = 'credentials' | 'totp' | 'email' | 'ldap'

export default function LoginPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { setTokens, loadUser } = useAuthStore()
  const [step, setStep] = useState<Step>('credentials')
  const [mfaToken, setMfaToken] = useState('')
  const [loading, setLoading] = useState(false)
  const [ssoProviders, setSsoProviders] = useState<SSOProvider[]>([])
  const [selectedLdapProvider, setSelectedLdapProvider] = useState<string>('')

  useEffect(() => {
    listSSOProviders()
      .then((res) => setSsoProviders(res.data.filter((p) => p.is_active)))
      .catch(() => {})
  }, [])

  useEffect(() => {
    const code = searchParams.get('code')
    const providerId = sessionStorage.getItem('oidc_provider_id')
    const codeVerifier = sessionStorage.getItem('oidc_code_verifier')
    if (code && providerId && codeVerifier) {
      sessionStorage.removeItem('oidc_provider_id')
      sessionStorage.removeItem('oidc_code_verifier')
      setLoading(true)
      oidcCallback(providerId, code, codeVerifier)
        .then(async (res) => {
          setTokens(res.data.access_token, res.data.refresh_token)
          await loadUser()
          navigate('/dashboard')
        })
        .catch(() => message.error('OIDC login failed'))
        .finally(() => setLoading(false))
    }
  }, [searchParams, setTokens, loadUser, navigate])

  const handleLogin = async (values: { username: string; password: string }) => {
    setLoading(true)
    try {
      const res = await login(values.username, values.password)
      const data = res.data
      if ('mfa_required' in data && data.mfa_required) {
        const mfaData = data as MfaSessionResponse
        setMfaToken(mfaData.mfa_session_token)
        setStep(mfaData.mfa_type === 'totp' ? 'totp' : 'email')
        if (mfaData.mfa_type === 'email') {
          await sendEmailCode(mfaData.mfa_session_token)
          message.info('Verification code sent to your email')
        }
      } else {
        const tokens = data as { access_token: string; refresh_token: string }
        setTokens(tokens.access_token, tokens.refresh_token)
        await loadUser()
        navigate('/dashboard')
      }
    } catch {
      message.error('Invalid credentials')
    } finally {
      setLoading(false)
    }
  }

  const handleMfa = async (values: { code: string }) => {
    setLoading(true)
    try {
      const res = step === 'totp'
        ? await verifyMfaTotp(mfaToken, values.code)
        : await verifyMfaEmail(mfaToken, values.code)
      setTokens(res.data.access_token, res.data.refresh_token)
      await loadUser()
      navigate('/dashboard')
    } catch {
      message.error('Invalid verification code')
    } finally {
      setLoading(false)
    }
  }

  const handleLdapLogin = async (values: { username: string; password: string }) => {
    setLoading(true)
    try {
      const res = await ldapLogin(selectedLdapProvider, values.username, values.password)
      setTokens(res.data.access_token, res.data.refresh_token)
      await loadUser()
      navigate('/dashboard')
    } catch {
      message.error('LDAP login failed')
    } finally {
      setLoading(false)
    }
  }

  const handleOidcLogin = async (provider: SSOProvider) => {
    setLoading(true)
    try {
      const res = await getOidcAuthUrl(provider.id)
      sessionStorage.setItem('oidc_provider_id', provider.id)
      sessionStorage.setItem('oidc_code_verifier', res.data.code_verifier)
      window.location.href = res.data.authorization_url
    } catch {
      message.error('Failed to initiate OIDC login')
      setLoading(false)
    }
  }

  const ldapProviders = ssoProviders.filter((p) => p.provider_type === 'ldap')
  const oidcProviders = ssoProviders.filter((p) => p.provider_type === 'oidc' || p.provider_type === 'saml')

  return (
    <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh', background: '#f0f2f5' }}>
      <Card style={{ width: 400 }}>
        <Typography.Title level={3} style={{ textAlign: 'center' }}>SAC Login</Typography.Title>

        {step === 'credentials' && (
          <>
            <Form onFinish={handleLogin} layout="vertical">
              <Form.Item name="username" label="Username" rules={[{ required: true }]}>
                <Input autoFocus />
              </Form.Item>
              <Form.Item name="password" label="Password" rules={[{ required: true }]}>
                <Input.Password />
              </Form.Item>
              <Button type="primary" htmlType="submit" block loading={loading}>Login</Button>
            </Form>

            {(ldapProviders.length > 0 || oidcProviders.length > 0) && (
              <>
                <Divider>or</Divider>
                <Space direction="vertical" style={{ width: '100%' }}>
                  {ldapProviders.map((p) => (
                    <Button
                      key={p.id}
                      block
                      onClick={() => { setSelectedLdapProvider(p.id); setStep('ldap') }}
                    >
                      Login with {p.name} (LDAP)
                    </Button>
                  ))}
                  {oidcProviders.map((p) => (
                    <Button
                      key={p.id}
                      block
                      loading={loading}
                      onClick={() => handleOidcLogin(p)}
                    >
                      Login with {p.name} ({p.provider_type.toUpperCase()})
                    </Button>
                  ))}
                </Space>
              </>
            )}
          </>
        )}

        {(step === 'totp' || step === 'email') && (
          <Form onFinish={handleMfa} layout="vertical">
            <Typography.Text>
              {step === 'totp' ? 'Enter your authenticator code' : 'Enter the code sent to your email'}
            </Typography.Text>
            <Form.Item name="code" label="Verification Code" rules={[{ required: true }]} style={{ marginTop: 16 }}>
              <Input autoFocus maxLength={8} />
            </Form.Item>
            <Button type="primary" htmlType="submit" block loading={loading}>Verify</Button>
            <Button type="link" block onClick={() => setStep('credentials')} style={{ marginTop: 8 }}>
              Back to login
            </Button>
          </Form>
        )}

        {step === 'ldap' && (
          <Form onFinish={handleLdapLogin} layout="vertical">
            <Typography.Text type="secondary">LDAP Authentication</Typography.Text>
            <Form.Item name="username" label="Username" rules={[{ required: true }]} style={{ marginTop: 12 }}>
              <Input autoFocus />
            </Form.Item>
            <Form.Item name="password" label="Password" rules={[{ required: true }]}>
              <Input.Password />
            </Form.Item>
            <Button type="primary" htmlType="submit" block loading={loading}>Login with LDAP</Button>
            <Button type="link" block onClick={() => setStep('credentials')} style={{ marginTop: 8 }}>
              Back to login
            </Button>
          </Form>
        )}
      </Card>
    </div>
  )
}
