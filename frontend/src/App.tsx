import { useEffect } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ConfigProvider } from 'antd'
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

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, staleTime: 30_000 },
  },
})

function ProtectedRoute({ children, adminOnly = false }: { children: React.ReactNode; adminOnly?: boolean }) {
  const { isAuthenticated, user } = useAuthStore()
  if (!isAuthenticated) return <Navigate to="/login" replace />
  if (adminOnly && user && !user.roles.some((r) => r.name === 'admin')) {
    return <Navigate to="/dashboard" replace />
  }
  return <>{children}</>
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
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="servers" element={<ServersPage />} />
        <Route path="terminal" element={<TerminalPage />} />
        <Route path="rdp" element={<RemoteDesktopPage />} />
        <Route path="logs" element={<LogsPage />} />
        <Route path="files" element={<FileBrowserPage />} />
        <Route path="users" element={<ProtectedRoute adminOnly><UsersPage /></ProtectedRoute>} />
        <Route path="roles" element={<ProtectedRoute adminOnly><RolesPage /></ProtectedRoute>} />
        <Route path="recordings" element={<ProtectedRoute adminOnly><RecordingsPage /></ProtectedRoute>} />
        <Route path="sessions" element={<ProtectedRoute adminOnly><SessionMonitorPage /></ProtectedRoute>} />
        <Route path="command-filters" element={<ProtectedRoute adminOnly><CommandFiltersPage /></ProtectedRoute>} />
        <Route path="escalations" element={<ProtectedRoute adminOnly><EscalationsPage /></ProtectedRoute>} />
        <Route path="alerts" element={<ProtectedRoute adminOnly><AlertsPage /></ProtectedRoute>} />
        <Route path="approvals" element={<ApprovalsPage />} />
        <Route path="admin/sso" element={<ProtectedRoute adminOnly><SsoSettingsPage /></ProtectedRoute>} />
        <Route path="admin/vault" element={<ProtectedRoute adminOnly><VaultPage /></ProtectedRoute>} />
        <Route path="admin/reports" element={<ProtectedRoute adminOnly><ReportsPage /></ProtectedRoute>} />
        <Route path="admin/siem" element={<ProtectedRoute adminOnly><SiemSettingsPage /></ProtectedRoute>} />
      </Route>
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ConfigProvider theme={{ token: { colorPrimary: '#1677ff' } }}>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </ConfigProvider>
    </QueryClientProvider>
  )
}
