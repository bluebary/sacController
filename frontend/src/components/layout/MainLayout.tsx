import { useState } from 'react'
import { Layout } from 'antd'
import { Outlet } from 'react-router'
import Sidebar from './Sidebar'
import Header from './Header'

const { Sider, Content } = Layout

export default function MainLayout() {
  const [collapsed, setCollapsed] = useState(false)

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider collapsible collapsed={collapsed} onCollapse={setCollapsed} theme="dark">
        <div style={{ height: 32, margin: 16, background: 'rgba(255,255,255,0.1)', borderRadius: 4 }} />
        <Sidebar />
      </Sider>
      <Layout>
        <Layout.Header style={{ padding: 0, background: '#001529' }}>
          <Header />
        </Layout.Header>
        <Content style={{ margin: 16 }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}
