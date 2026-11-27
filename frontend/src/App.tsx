import { useEffect, useState, type ReactNode } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Toaster } from 'sonner'
import { getSession, supabase } from '@/lib/supabase'
import { useUiStore } from '@/store/uiStore'
import { AppShell } from '@/components/layout/AppShell'
import { SignInPage } from '@/pages/SignInPage'
import { OverviewPage } from '@/pages/OverviewPage'
import { WorkspaceListPage } from '@/pages/WorkspaceListPage'
import { WorkspaceDetailPage } from '@/pages/WorkspaceDetailPage'
import { LogisticsMapPage } from '@/pages/LogisticsMapPage'
import { InventoryPage } from '@/pages/InventoryPage'
import { ShipmentsOrdersPage } from '@/pages/ShipmentsOrdersPage'
import { ApprovalsPage } from '@/pages/ApprovalsPage'
import { ActivityPage } from '@/pages/ActivityPage'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
})

function AuthGuard({ children }: { children: ReactNode }) {
  const rawDemoSession = useUiStore((s) => s.demoSession)
  const demoSession =
    rawDemoSession?.accessToken && rawDemoSession.accessToken !== 'dev-demo-token'
      ? rawDemoSession
      : null
  const [checking, setChecking] = useState(!demoSession)
  const [hasSession, setHasSession] = useState(Boolean(demoSession))

  useEffect(() => {
    if (demoSession) {
      setHasSession(true)
      setChecking(false)
      return
    }
    let mounted = true
    void getSession().then((session) => {
      if (!mounted) return
      setHasSession(Boolean(session))
      setChecking(false)
    })

    const { data } = supabase.auth.onAuthStateChange((_event, session) => {
      if (!mounted) return
      setHasSession(Boolean(session) || Boolean(useUiStore.getState().demoSession))
    })

    return () => {
      mounted = false
      data.subscription.unsubscribe()
    }
  }, [demoSession])

  if (checking) {
    return (
      <div className="flex h-screen items-center justify-center p-6">
        <div className="skeleton-block h-12 w-64 rounded-xl" />
      </div>
    )
  }

  if (!hasSession) {
    return <Navigate to="/auth/signin" replace />
  }

  return <>{children}</>
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/auth/signin" element={<SignInPage />} />
          <Route path="/signin" element={<SignInPage />} />
          <Route
            path="/*"
            element={
              <AuthGuard>
                <AppShell>
                  <Routes>
                    <Route path="/" element={<Navigate to="/overview" replace />} />
                    <Route path="/overview" element={<OverviewPage />} />
                    <Route path="/workspace" element={<WorkspaceListPage />} />
                    <Route path="/workspace/:taskId" element={<WorkspaceDetailPage />} />
                    <Route path="/logistics/map" element={<LogisticsMapPage />} />
                    <Route path="/inventory" element={<InventoryPage />} />
                    <Route path="/shipments" element={<ShipmentsOrdersPage />} />
                    <Route path="/orders" element={<ShipmentsOrdersPage />} />
                    <Route path="/approvals" element={<ApprovalsPage />} />
                    <Route path="/activity" element={<ActivityPage />} />
                    <Route path="*" element={<Navigate to="/overview" replace />} />
                  </Routes>
                </AppShell>
              </AuthGuard>
            }
          />
        </Routes>
      </BrowserRouter>
      <Toaster position="bottom-right" />
    </QueryClientProvider>
  )
}

export default App
