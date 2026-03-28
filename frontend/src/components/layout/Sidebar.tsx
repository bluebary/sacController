import {
  DashboardOutlined,
  DatabaseOutlined,
  UserOutlined,
  TeamOutlined,
  CodeOutlined,
  DesktopOutlined,
  FileTextOutlined,
  VideoCameraOutlined,
  MonitorOutlined,
  FilterOutlined,
  ArrowUpOutlined,
  FolderOpenOutlined,
  BellOutlined,
  CheckSquareOutlined,
  SafetyCertificateOutlined,
  LockOutlined,
  BarChartOutlined,
  ApiOutlined,
} from '@ant-design/icons'
import { Menu, type MenuProps } from 'antd'
import { useNavigate, useLocation } from 'react-router'

const items: MenuProps['items'] = [
  { key: '/dashboard', icon: <DashboardOutlined />, label: 'Dashboard' },
  { key: '/servers', icon: <DatabaseOutlined />, label: 'Servers' },
  { key: '/terminal', icon: <CodeOutlined />, label: 'Terminal' },
  { key: '/rdp', icon: <DesktopOutlined />, label: 'Remote Desktop' },
  { key: '/files', icon: <FolderOpenOutlined />, label: 'File Browser' },
  { key: '/logs', icon: <FileTextOutlined />, label: 'Logs' },
  { key: '/recordings', icon: <VideoCameraOutlined />, label: 'Recordings' },
  { key: '/sessions', icon: <MonitorOutlined />, label: 'Session Monitor' },
  { key: '/escalations', icon: <ArrowUpOutlined />, label: 'Escalations' },
  { key: '/approvals', icon: <CheckSquareOutlined />, label: 'Approvals' },
  {
    key: 'admin',
    label: 'Admin',
    type: 'group',
    children: [
      { key: '/users', icon: <UserOutlined />, label: 'Users' },
      { key: '/roles', icon: <TeamOutlined />, label: 'Roles' },
      { key: '/command-filters', icon: <FilterOutlined />, label: 'Command Filters' },
      { key: '/alerts', icon: <BellOutlined />, label: 'Alerts' },
      { key: '/admin/sso', icon: <SafetyCertificateOutlined />, label: 'SSO Settings' },
      { key: '/admin/vault', icon: <LockOutlined />, label: 'Password Vault' },
      { key: '/admin/reports', icon: <BarChartOutlined />, label: 'Reports' },
      { key: '/admin/siem', icon: <ApiOutlined />, label: 'SIEM' },
    ],
  },
]

export default function Sidebar() {
  const navigate = useNavigate()
  const location = useLocation()

  return (
    <Menu
      theme="dark"
      mode="inline"
      selectedKeys={[location.pathname]}
      items={items}
      onClick={({ key }) => navigate(key)}
      style={{ height: '100%', borderRight: 0 }}
    />
  )
}
