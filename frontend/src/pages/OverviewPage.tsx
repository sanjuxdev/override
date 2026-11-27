import { useRef } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import gsap from 'gsap'
import { useGSAP } from '@gsap/react'
import NumberFlow from '@number-flow/react'
import {
  AlertTriangle,
  ArrowRight,
  Boxes,
  CheckSquare,
  Split,
  Truck,
} from 'lucide-react'
import { api } from '@/api/client'
import { useUiStore } from '@/store/uiStore'
import { TRANSPORT_MODE_META, formatNumber } from '@/lib/utils'
import { Aircraft3D, Train3D, Truck3D, Vessel3D } from '@/3d'
import { GlassPanel } from '@/components/ui/GlassPanel'
import { TaskStatusBadge } from '@/components/ui/StatusBadge'
import { TransportModeBadge } from '@/components/ui/TransportModeBadge'
import { EmptyState, ErrorState, Skeleton } from '@/components/ui/States'

export function OverviewPage() {
  const containerRef = useRef<HTMLDivElement | null>(null)
  const reducedMotion = useUiStore((s) => s.reducedMotion)

  const snapshotQuery = useQuery({
    queryKey: ['snapshot'],
    queryFn: () => api.getSnapshot(),
  })

  const tasksQuery = useQuery({
    queryKey: ['tasks'],
    queryFn: () => api.listTasks(),
  })

  const parcelsQuery = useQuery({
    queryKey: ['parcels'],
    queryFn: () => api.listParcels(),
    retry: false,
  })

  const approvalsQuery = useQuery({
    queryKey: ['approvals', 'pending'],
    queryFn: () => api.listApprovals({ status: 'pending' }),
    retry: false,
  })

  useGSAP(
    () => {
      if (reducedMotion) return
      gsap.from('.overview-stagger', {
        opacity: 0,
        y: 12,
        duration: 0.4,
        stagger: 0.05,
        ease: 'power2.out',
        clearProps: 'transform,opacity',
      })
    },
    { scope: containerRef, dependencies: [reducedMotion] },
  )

  const snapshot = snapshotQuery.data
  const tasks = tasksQuery.data ?? []
  const parcels = parcelsQuery.data?.parcels ?? []
  const pendingApprovals = approvalsQuery.data?.approvals ?? []

  const delayedShipments = (snapshot?.shipments ?? []).filter(
    (s) => s.status === 'delayed',
  )
  const atRiskOrders = (snapshot?.orders ?? []).filter(
    (o) => o.status === 'at_risk' || o.status === 'delayed',
  )
  const lowInventory = (snapshot?.inventory ?? []).filter(
    (i) => i.available <= 50 || i.stale,
  )

  const modeCounts = {
    road: parcels.filter((p) => p.transport_mode === 'road').length,
    rail: parcels.filter((p) => p.transport_mode === 'rail').length,
    air: parcels.filter((p) => p.transport_mode === 'air').length,
    sea: parcels.filter((p) => p.transport_mode === 'sea').length,
  }

  return (
    <div ref={containerRef} className="mx-auto max-w-[1360px] space-y-6 p-4 md:p-6">
      {/* Header */}
      <div className="overview-stagger flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-[20px] font-semibold tracking-[-0.015em] text-[var(--foreground)]">
            Operations Overview
          </h1>
          <p className="mt-0.5 text-sm text-[var(--muted-foreground)]">
            Live operational posture, active disruptions, and human-agent collaboration tasks.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="rounded bg-[var(--warn-soft)] px-2.5 py-1 font-mono text-xs font-medium text-[var(--warn-ink)]">
            Simulated data
          </span>
          <Link
            to="/workspace"
            className="pressable inline-flex h-10 items-center gap-2 rounded-xl bg-[var(--foreground)] px-4 text-xs font-semibold text-white"
          >
            <Split className="h-4 w-4" strokeWidth={1.75} />
            <span>Open Workspace</span>
          </Link>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="overview-stagger grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <GlassPanel className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-[var(--muted-strong)]">
            <span>Active Disruptions</span>
            <AlertTriangle className="h-4 w-4 text-[var(--warn-ink)]" strokeWidth={1.75} />
          </div>
          <div className="mt-2 font-mono text-2xl font-semibold tracking-[-0.02em] tabular-nums">
            <NumberFlow value={delayedShipments.length} />
          </div>
          <div className="mt-1 text-xs text-[var(--muted-foreground)]">
            {atRiskOrders.length} customer orders at risk
          </div>
        </GlassPanel>

        <GlassPanel className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-[var(--muted-strong)]">
            <span>Agent Tasks</span>
            <Split className="h-4 w-4 text-[var(--agent)]" strokeWidth={1.75} />
          </div>
          <div className="mt-2 font-mono text-2xl font-semibold tracking-[-0.02em] tabular-nums">
            <NumberFlow value={tasks.length} />
          </div>
          <div className="mt-1 text-xs text-[var(--muted-foreground)]">
            {tasks.filter((t) => t.status === 'active').length} running ·{' '}
            {tasks.filter((t) => t.status === 'awaiting_human').length} awaiting decision
          </div>
        </GlassPanel>

        <GlassPanel className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-[var(--muted-strong)]">
            <span>Inventory Risks</span>
            <Boxes className="h-4 w-4 text-[var(--danger)]" strokeWidth={1.75} />
          </div>
          <div className="mt-2 font-mono text-2xl font-semibold tracking-[-0.02em] tabular-nums">
            <NumberFlow value={lowInventory.length} />
          </div>
          <div className="mt-1 text-xs text-[var(--muted-foreground)]">
            Low stock or stale verification
          </div>
        </GlassPanel>

        <GlassPanel className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-[var(--muted-strong)]">
            <span>Pending Approvals</span>
            <CheckSquare className="h-4 w-4 text-[var(--human-ink)]" strokeWidth={1.75} />
          </div>
          <div className="mt-2 font-mono text-2xl font-semibold tracking-[-0.02em] tabular-nums">
            <NumberFlow value={pendingApprovals.length} />
          </div>
          <div className="mt-1 text-xs text-[var(--muted-foreground)]">
            Awaiting operations_manager sign-off
          </div>
        </GlassPanel>
      </div>

      {/* 4-Mode 3D Transport Fleet Cards */}
      <div className="overview-stagger space-y-2.5">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
            Simulated Network by Transport Mode
          </h2>
          <Link
            to="/logistics/map"
            className="inline-flex items-center gap-1 text-xs font-medium text-[var(--agent)] hover:underline"
          >
            <span>Open Control Map</span>
            <ArrowRight className="h-3.5 w-3.5" strokeWidth={1.75} />
          </Link>
        </div>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { mode: 'road' as const, Scene: Truck3D, count: modeCounts.road },
            { mode: 'rail' as const, Scene: Train3D, count: modeCounts.rail },
            { mode: 'air' as const, Scene: Aircraft3D, count: modeCounts.air },
            { mode: 'sea' as const, Scene: Vessel3D, count: modeCounts.sea },
          ].map(({ mode, Scene, count }) => (
            <GlassPanel
              key={mode}
              className="hover-lift flex items-center justify-between gap-3 p-4"
            >
              <div className="space-y-2">
                <TransportModeBadge mode={mode} />
                <div className="font-mono text-2xl font-semibold tabular-nums text-[var(--foreground)]">
                  <NumberFlow value={count} />
                </div>
                <div className="text-xs text-[var(--muted-foreground)]">
                  {TRANSPORT_MODE_META[mode].shortLabel} parcels tracked
                </div>
              </div>
              <Scene className="h-20 w-24 shrink-0" />
            </GlassPanel>
          ))}
        </div>
      </div>

      {/* Active Tasks & Shipment Alerts */}
      <div className="overview-stagger grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Agent Task Cards */}
        <GlassPanel className="p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
              Human-Agent Tasks
            </h2>
            <Link to="/workspace" className="text-xs font-medium text-[var(--agent)] hover:underline">
              View all
            </Link>
          </div>
          {tasksQuery.isLoading ? (
            <div className="space-y-2">
              <Skeleton className="h-16 w-full" />
              <Skeleton className="h-16 w-full" />
            </div>
          ) : tasksQuery.isError ? (
            <ErrorState
              message="Could not load tasks."
              onRetry={() => void tasksQuery.refetch()}
            />
          ) : tasks.length === 0 ? (
            <EmptyState
              title="No active tasks"
              description="No tasks. Create one for a delayed shipment."
              action={
                <Link
                  to="/workspace"
                  className="inline-flex h-8 items-center rounded-lg bg-[var(--foreground)] px-3 text-xs font-medium text-white"
                >
                  Create task
                </Link>
              }
            />
          ) : (
            <div className="space-y-2.5">
              {tasks.slice(0, 5).map((t) => (
                <Link
                  key={t.id}
                  to={`/workspace/${t.id}`}
                  className="pressable flex items-center justify-between gap-3 rounded-xl border border-[var(--border)] bg-white/80 p-3 hover:border-[var(--glass-border-strong)]"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="truncate text-sm font-semibold text-[var(--foreground)]">
                        {t.title}
                      </span>
                      <span className="font-mono text-[11px] text-[var(--muted-foreground)]">
                        rev {t.revision}
                      </span>
                    </div>
                    <p className="mt-0.5 truncate text-xs text-[var(--muted-foreground)]">
                      {t.goal}
                    </p>
                  </div>
                  <TaskStatusBadge status={t.status} />
                </Link>
              ))}
            </div>
          )}
        </GlassPanel>

        {/* Shipment Alerts */}
        <GlassPanel className="p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
              Shipment Alerts &amp; Inventory Risks
            </h2>
            <Link to="/shipments" className="text-xs font-medium text-[var(--agent)] hover:underline">
              Shipments
            </Link>
          </div>
          {snapshotQuery.isLoading ? (
            <div className="space-y-2">
              <Skeleton className="h-16 w-full" />
              <Skeleton className="h-16 w-full" />
            </div>
          ) : snapshotQuery.isError ? (
            <ErrorState
              message="Could not load operational snapshot. Retry."
              onRetry={() => void snapshotQuery.refetch()}
            />
          ) : (
            <div className="space-y-2.5">
              {delayedShipments.map((shp) => (
                <div
                  key={shp.id}
                  className="flex items-center justify-between gap-3 rounded-xl border border-[var(--warn)]/35 bg-[var(--warn-soft)]/50 p-3"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <Truck className="h-4 w-4 text-[var(--warn-ink)]" strokeWidth={1.75} />
                      <span className="font-mono text-xs font-semibold text-[var(--foreground)]">
                        {shp.id}
                      </span>
                      <span className="rounded bg-[var(--warn-soft)] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[var(--warn-ink)]">
                        delayed
                      </span>
                    </div>
                    <div className="mt-1 text-xs text-[var(--muted-strong)]">
                      {formatNumber(shp.quantity)} units of {shp.product_id} to{' '}
                      {shp.destination_warehouse_id} · {shp.delay_reason ?? 'In transit delay'}
                    </div>
                  </div>
                  <Link
                    to="/workspace"
                    className="pressable shrink-0 rounded-lg border border-[var(--border)] bg-white px-2.5 py-1.5 text-xs font-medium text-[var(--foreground)]"
                  >
                    Investigate
                  </Link>
                </div>
              ))}

              {lowInventory.map((inv) => (
                <div
                  key={`${inv.warehouse_id}-${inv.product_id}`}
                  className="flex items-center justify-between gap-3 rounded-xl border border-[var(--border)] bg-white/80 p-3"
                >
                  <div>
                    <div className="flex items-center gap-2 font-mono text-xs font-semibold">
                      <span>{inv.warehouse_id}</span>
                      <span className="text-[var(--muted-foreground)]">{inv.product_id}</span>
                    </div>
                    <div className="mt-0.5 text-xs text-[var(--muted-strong)]">
                      Available: <span className="font-mono font-semibold">{inv.available}</span>
                      {inv.stale ? ' · Stale verification' : ''}
                    </div>
                  </div>
                  <Link
                    to="/inventory"
                    className="text-xs font-medium text-[var(--agent)] hover:underline"
                  >
                    Inspect
                  </Link>
                </div>
              ))}
            </div>
          )}
        </GlassPanel>
      </div>
    </div>
  )
}
