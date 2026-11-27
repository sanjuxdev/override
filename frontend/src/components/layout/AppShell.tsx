import type { ReactNode } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import {
  Activity,
  Boxes,
  CheckSquare,
  ChevronLeft,
  ChevronRight,
  LayoutDashboard,
  MapPin,
  Menu,
  Search,
  Settings,
  Split,
  Truck,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { useUiStore } from '@/store/uiStore'
import { VaulDrawer } from '@/components/ui/VaulDrawer'
import { CommandPalette } from './CommandPalette'
import { SettingsDrawer } from './SettingsDrawer'

const NAV_SECTIONS = [
  {
    title: 'WORKSPACE',
    items: [
      { label: 'Operations Overview', to: '/overview', Icon: LayoutDashboard },
      { label: 'Human-Agent Workspace', to: '/workspace', Icon: Split },
    ],
  },
  {
    title: 'OPERATIONS',
    items: [
      { label: 'Logistics Control Map', to: '/logistics/map', Icon: MapPin },
      { label: 'Inventory & Warehouses', to: '/inventory', Icon: Boxes },
      { label: 'Shipments & Orders', to: '/shipments', Icon: Truck },
    ],
  },
  {
    title: 'CONTROL & GOVERNANCE',
    items: [
      { label: 'Approvals & Decisions', to: '/approvals', Icon: CheckSquare },
      { label: 'Activity & Audit Trail', to: '/activity', Icon: Activity },
    ],
  },
] as const

export function AppShell({ children }: { children: ReactNode }) {
  const collapsed = useUiStore((s) => s.sidebarCollapsed)
  const toggleCollapsed = useUiStore((s) => s.toggleSidebarCollapsed)
  const mobileOpen = useUiStore((s) => s.mobileSidebarOpen)
  const setMobileOpen = useUiStore((s) => s.setMobileSidebarOpen)
  const setSettingsOpen = useUiStore((s) => s.setSettingsDrawerOpen)
  const setCommandPaletteOpen = useUiStore((s) => s.setCommandPaletteOpen)
  const location = useLocation()

  const isShipmentsActive =
    location.pathname.startsWith('/shipments') ||
    location.pathname.startsWith('/orders')

  const renderSidebarContent = (isCompact: boolean, onNavigate?: () => void) => (
    <div className="flex h-full flex-col justify-between p-3">
      <div className="space-y-4">
        {/* Brand Header */}
        <div className="flex items-center justify-between px-2 pt-1">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[var(--foreground)] font-mono text-xs font-semibold text-white">
              OV
            </div>
            {!isCompact && (
              <div className="min-w-0">
                <div className="text-sm font-semibold tracking-tight text-[var(--foreground)]">
                  OVERRIDE
                </div>
                <div className="text-[11px] font-medium text-[var(--warn-ink)]">
                  Simulated data
                </div>
              </div>
            )}
          </div>
          {!onNavigate && (
            <button
              type="button"
              onClick={toggleCollapsed}
              aria-label={isCompact ? 'Expand sidebar' : 'Collapse sidebar'}
              className="pressable hidden lg:inline-flex h-7 w-7 items-center justify-center rounded-md border border-[var(--border)] bg-white/70 text-[var(--muted-strong)] hover:text-[var(--foreground)]"
            >
              {isCompact ? (
                <ChevronRight className="h-3.5 w-3.5" strokeWidth={1.75} />
              ) : (
                <ChevronLeft className="h-3.5 w-3.5" strokeWidth={1.75} />
              )}
            </button>
          )}
        </div>

        {/* Cmd+K Parcel Lookup Trigger */}
        <button
          type="button"
          onClick={() => setCommandPaletteOpen(true)}
          className={cn(
            'pressable flex w-full items-center justify-between rounded-lg border border-[var(--border)] bg-white/75 px-2.5 py-2 text-xs text-[var(--muted-foreground)] hover:border-[var(--glass-border-strong)] hover:text-[var(--foreground)]',
            isCompact && 'justify-center px-0',
          )}
          title="Search parcels & destinations (Cmd+K)"
        >
          <span className="flex items-center gap-2">
            <Search className="h-3.5 w-3.5 shrink-0" strokeWidth={1.75} />
            {!isCompact && <span>Lookup parcel...</span>}
          </span>
          {!isCompact && (
            <kbd className="rounded border border-[var(--border)] bg-white px-1.5 py-0.5 font-mono text-[10px]">
              ⌘K
            </kbd>
          )}
        </button>

        {/* Navigation Sections */}
        <nav aria-label="Main navigation" className="space-y-5">
          {NAV_SECTIONS.map((section) => (
            <div key={section.title} className="space-y-1">
              {!isCompact && (
                <div className="px-2 pb-1 text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
                  {section.title}
                </div>
              )}
              {section.items.map((item) => {
                const forceActive = item.to === '/shipments' && isShipmentsActive
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={onNavigate}
                    title={isCompact ? item.label : undefined}
                    className={({ isActive }) =>
                      cn(
                        'pressable flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors',
                        isCompact && 'justify-center px-0',
                        isActive || forceActive
                          ? 'bg-white text-[var(--foreground)] shadow-xs border border-[var(--glass-border)]'
                          : 'text-[var(--muted-strong)] hover:bg-white/60 hover:text-[var(--foreground)]',
                      )
                    }
                  >
                    <item.Icon className="h-[18px] w-[18px] shrink-0" strokeWidth={1.75} />
                    {!isCompact && <span className="truncate">{item.label}</span>}
                  </NavLink>
                )
              })}
            </div>
          ))}
        </nav>
      </div>

      {/* Bottom Settings Trigger */}
      <div className="border-t border-[var(--border)] pt-3">
        <button
          type="button"
          onClick={() => {
            onNavigate?.()
            setSettingsOpen(true)
          }}
          title="Settings"
          className={cn(
            'pressable flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium text-[var(--muted-strong)] hover:bg-white/60 hover:text-[var(--foreground)]',
            isCompact && 'justify-center px-0',
          )}
        >
          <Settings className="h-[18px] w-[18px] shrink-0" strokeWidth={1.75} />
          {!isCompact && <span>Settings</span>}
        </button>
      </div>
    </div>
  )

  return (
    <div className="flex h-screen w-full overflow-hidden">
      {/* Desktop Persistent Sidebar (240px or 72px collapsed) */}
      <aside
        className={cn(
          'glass-sidebar hidden md:flex shrink-0 flex-col transition-[width] duration-200',
          collapsed ? 'w-[72px]' : 'w-[240px]',
        )}
      >
        {renderSidebarContent(collapsed)}
      </aside>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        {/* Mobile Top Bar */}
        <header className="glass-sidebar flex h-12 shrink-0 items-center justify-between border-b border-[var(--glass-border)] px-3 md:hidden">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="pressable inline-flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--border)] bg-white/80"
            >
              <Menu className="h-4 w-4" strokeWidth={1.75} />
            </button>
            <span className="text-sm font-semibold">OVERRIDE</span>
            <span className="rounded bg-[var(--warn-soft)] px-1.5 py-0.5 font-mono text-[10px] font-medium text-[var(--warn-ink)]">
              Simulated data
            </span>
          </div>
          <button
            type="button"
            onClick={() => setCommandPaletteOpen(true)}
            aria-label="Search parcels"
            className="pressable inline-flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--border)] bg-white/80"
          >
            <Search className="h-4 w-4" strokeWidth={1.75} />
          </button>
        </header>

        <main className="min-h-0 flex-1 overflow-y-auto">{children}</main>
      </div>

      {/* Mobile Navigation Drawer */}
      <VaulDrawer
        open={mobileOpen}
        onOpenChange={setMobileOpen}
        title="OVERRIDE"
        description="Operations Control Platform"
        direction="left"
      >
        {renderSidebarContent(false, () => setMobileOpen(false))}
      </VaulDrawer>

      <CommandPalette />
      <SettingsDrawer />
    </div>
  )
}
