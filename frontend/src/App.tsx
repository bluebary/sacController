import { useEffect } from 'react'
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { App as AntdApp, ConfigProvider, Result, Button } from 'antd'
import { setMessageInstance } from './utils/message'
import { useAuthStore } from './stores/authStore'
import MainLayout from './components/layout/MainLayout'
import LoginPage from './pages/Login'
import MfaSetupPage from './pages/MfaSetup'
import DashboardPage from './pages/Dashboard'
import ServersPage from './pages/Servers'
import UsersPage from './pages/Users'
import RolesPage from './pages/Roles'
import TerminalPage from './pages/Terminal'
import RemoteDesktopPage from './pages/RemoteDesktop'
import LogsPage from './pages/Logs'
import RecordingsPage from './pages/Recordings'
import SessionMonitorPage from './pages/SessionMonitor'
import CommandFiltersPage from './pages/CommandFilters'
import EscalationsPage from './pages/Escalations'
import FileBrowserPage from './pages/FileBrowser'
import AlertsPage from './pages/Alerts'
import ApprovalsPage from './pages/Approvals'
import SsoSettingsPage from './pages/admin/SsoSettings'
import VaultPage from './pages/admin/Vault'
import ReportsPage from './pages/admin/Reports'
import SiemSettingsPage from './pages/admin/SiemSettings'
import React from 'react'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, staleTime: 30_000 },
  },
})

// Simple minimal ErrorBoundary
class ErrorBoundary extends React.Component<{ children: React.ReactNode }, { error: Error | null }> {
  constructor(props: { children: React.ReactNode }) {
    super(props)
    this.state = { error: null }
  }
  static getDerivedStateFromError(error: Error) { return { error } }
  render() {
    if (this.state.error) {
      return (
        <Result
          status="error"
          title="Something went wrong"
          subTitle={this.state.error.message}
          extra={<Button type="primary" onClick={() => window.location.reload()}>Reload Page</Button>}
        />
      )
    }
    return this.props.children
  }
}

function GlobalErrorBoundaryRoute({ children }: { children: React.ReactNode }) {
  const location = useLocation();
  return (
    <ErrorBoundary key={location.pathname}>
      {children}
    </ErrorBoundary>
  )
}

function ProtectedRoute({ children, adminOnly = false }: { children: React.ReactNode; adminOnly?: boolean }) {
  const { isAuthenticated, user } = useAuthStore()
  if (!isAuthenticated) return <Navigate to="/login" replace />
  // Be super resilient to user roles structure
  if (adminOnly && user) {
    const roles = Array.isArray(user.roles) ? user.roles : []
    const isAdmin = roles.some((r: any) => typeof r === 'string' ? r === 'admin' : r?.name === 'admin' || r?.id === 'admin')
    if (!isAdmin) {
      return <Navigate to="/dashboard" replace />
    }
  }
  return <>{children}</>
}

function MessageInitializer() {
  const { message } = AntdApp.useApp()
  useEffect(() => { setMessageInstance(message) }, [message])
  return null
}

function AppRoutes() {
  const { loadUser, isAuthenticated } = useAuthStore()

  useEffect(() => {
    if (isAuthenticated) loadUser()
  }, [isAuthenticated, loadUser])

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/mfa-setup" element={<MfaSetupPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <MainLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<GlobalErrorBoundaryRoute><DashboardPage /></GlobalErrorBoundaryRoute>} />
        <Route path="servers" element={<GlobalErrorBoundaryRoute><ServersPage /></GlobalErrorBoundaryRoute>} />
        <Route path="terminal" element={<GlobalErrorBoundaryRoute><TerminalPage /></GlobalErrorBoundaryRoute>} />
        <Route path="rdp" element={<GlobalErrorBoundaryRoute><RemoteDesktopPage /></GlobalErrorBoundaryRoute>} />
        <Route path="logs" element={<GlobalErrorBoundaryRoute><LogsPage /></GlobalErrorBoundaryRoute>} />
        <Route path="files" element={<GlobalErrorBoundaryRoute><FileBrowserPage /></GlobalErrorBoundaryRoute>} />
        <Route path="users" element={<ProtectedRoute adminOnly><GlobalErrorBoundaryRoute><UsersPage /></GlobalErrorBoundaryRoute></ProtectedRoute>} />
        <Route path="roles" element={<ProtectedRoute adminOnly><GlobalErrorBoundaryRoute><RolesPage /></GlobalErrorBoundaryRoute></ProtectedRoute>} />
        <Route path="recordings" element={<ProtectedRoute adminOnly><GlobalErrorBoundaryRoute><RecordingsPage /></GlobalErrorBoundaryRoute></ProtectedRoute>} />
        <Route path="sessions" element={<ProtectedRoute adminOnly><GlobalErrorBoundaryRoute><SessionMonitorPage /></GlobalErrorBoundaryRoute></ProtectedRoute>} />
        <Route path="command-filters" element={<ProtectedRoute adminOnly><GlobalErrorBoundaryRoute><CommandFiltersPage /></GlobalErrorBoundaryRoute></ProtectedRoute>} />
        <Route path="escalations" element={<ProtectedRoute adminOnly><GlobalErrorBoundaryRoute><EscalationsPage /></GlobalErrorBoundaryRoute></ProtectedRoute>} />
        <Route path="alerts" element={<ProtectedRoute adminOnly><GlobalErrorBoundaryRoute><AlertsPage /></GlobalErrorBoundaryRoute></ProtectedRoute>} />
        <Route path="approvals" element={<GlobalErrorBoundaryRoute><ApprovalsPage /></GlobalErrorBoundaryRoute>} />
        <Route path="admin/sso" element={<ProtectedRoute adminOnly><GlobalErrorBoundaryRoute><SsoSettingsPage /></GlobalErrorBoundaryRoute></ProtectedRoute>} />
        <Route path="admin/vault" element={<ProtectedRoute adminOnly><GlobalErrorBoundaryRoute><VaultPage /></GlobalErrorBoundaryRoute></ProtectedRoute>} />
        <Route path="admin/reports" element={<ProtectedRoute adminOnly><GlobalErrorBoundaryRoute><ReportsPage /></GlobalErrorBoundaryRoute></ProtectedRoute>} />
        <Route path="admin/siem" element={<ProtectedRoute adminOnly><GlobalErrorBoundaryRoute><SiemSettingsPage /></GlobalErrorBoundaryRoute></ProtectedRoute>} />
      </Route>
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ConfigProvider theme={{ token: { colorPrimary: '#1677ff' } }}>
        <AntdApp>
          <MessageInitializer />
          <BrowserRouter>
            <AppRoutes />
          </BrowserRouter>
        </AntdApp>
      </ConfigProvider>
    </QueryClientProvider>
  )
}
