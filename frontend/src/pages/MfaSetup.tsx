import { message } from '../utils/message'
import { useState } from 'react'
import { Button, Card, Form, Input, Steps, Typography } from 'antd'
import { useNavigate } from 'react-router'
import { setupTotp, verifyTotpSetup } from '../api/auth'

export default function MfaSetupPage() {
  const navigate = useNavigate()
  const [current, setCurrent] = useState(0)
  const [qrUrl, setQrUrl] = useState('')
  const [loading, setLoading] = useState(false)

  const handleStart = async () => {
    setLoading(true)
    try {
      const res = await setupTotp()
      setQrUrl(res.data.qr_code_url)
      setCurrent(1)
    } catch {
      message.error('Failed to generate QR code')
    } finally {
      setLoading(false)
    }
  }

  const handleVerify = async (values: { code: string }) => {
    setLoading(true)
    try {
      await verifyTotpSetup(values.code)
      message.success('TOTP enabled successfully')
      setCurrent(2)
      setTimeout(() => navigate('/dashboard'), 1500)
    } catch {
      message.error('Invalid code')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh', background: '#f0f2f5' }}>
      <Card style={{ width: 440 }}>
        <Typography.Title level={3} style={{ textAlign: 'center' }}>Setup Two-Factor Authentication</Typography.Title>
        <Steps current={current} items={[{ title: 'Start' }, { title: 'Scan QR' }, { title: 'Done' }]} style={{ marginBottom: 24 }} />
        {current === 0 && (
          <Button type="primary" block loading={loading} onClick={handleStart}>
            Generate QR Code
          </Button>
        )}
        {current === 1 && (
          <>
            <Typography.Paragraph style={{ textAlign: 'center' }}>
              Scan this QR code with your authenticator app
            </Typography.Paragraph>
            <div style={{ textAlign: 'center', marginBottom: 16 }}>
              <img src={qrUrl} alt="TOTP QR Code" style={{ maxWidth: 200 }} />
            </div>
            <Form onFinish={handleVerify} layout="vertical">
              <Form.Item name="code" label="Authenticator Code" rules={[{ required: true }]}>
                <Input autoFocus maxLength={6} />
              </Form.Item>
              <Button type="primary" htmlType="submit" block loading={loading}>Verify & Enable</Button>
            </Form>
          </>
        )}
        {current === 2 && (
          <Typography.Text type="success">MFA enabled! Redirecting...</Typography.Text>
        )}
      </Card>
    </div>
  )
}
