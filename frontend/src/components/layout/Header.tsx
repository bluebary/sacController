import { Avatar, Button, Dropdown, Space, Typography, type MenuProps } from 'antd'
import { UserOutlined, LogoutOutlined } from '@ant-design/icons'
import { useNavigate } from 'react-router'
import { useAuthStore } from '../../stores/authStore'

export default function Header() {
  const navigate = useNavigate()
  const { user, logout } = useAuthStore()

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const menuItems: MenuProps['items'] = [
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: 'Logout',
      onClick: handleLogout,
    },
  ]

  return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', height: '100%', paddingInline: 16 }}>
      <Typography.Title level={4} style={{ margin: 0, color: 'white' }}>
        SAC — Secure Access Controller
      </Typography.Title>
      <Dropdown menu={{ items: menuItems }} placement="bottomRight">
        <Space style={{ cursor: 'pointer', color: 'white' }}>
          <Avatar icon={<UserOutlined />} />
          <span>{user?.username ?? 'User'}</span>
        </Space>
      </Dropdown>
    </div>
  )
}
