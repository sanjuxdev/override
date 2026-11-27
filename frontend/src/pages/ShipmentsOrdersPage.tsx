import { useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { MapPin, Split } from 'lucide-react'
import { api } from '@/api/client'
import { cn, formatNumber } from '@/lib/utils'
import { useUiStore } from '@/store/uiStore'
import { GlassPanel } from '@/components/ui/GlassPanel'
import { TransportModeBadge } from '@/components/ui/TransportModeBadge'
import { EmptyState, ErrorState, Skeleton } from '@/components/ui/States'

export function ShipmentsOrdersPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const highlightParcel = useUiStore((s) => s.highlightParcel)

  const isOrdersRoute = location.pathname.startsWith('/orders')
  const [tab, setTab] = useState<'shipments' | 'orders'>(
    isOrdersRoute ? 'orders' : 'shipments',
  )

  useEffect(() => {
    setTab(isOrdersRoute ? 'orders' : 'shipments')
  }, [isOrdersRoute])

  const snapshotQuery = useQuery({
    queryKey: ['snapshot'],
    queryFn: () => api.getSnapshot(),
  })

  const parcelsQuery = useQuery({
    queryKey: ['parcels'],
    queryFn: () => api.listParcels(),
    retry: false,
  })

  const tasksQuery = useQuery({
    queryKey: ['tasks'],
    queryFn: () => api.listTasks(),
  })

  const shipments = snapshotQuery.data?.shipments ?? []
  const orders = snapshotQuery.data?.orders ?? []
  const parcels = parcelsQuery.data?.parcels ?? []
  const tasks = tasksQuery.data ?? []

  const openShipmentTask = (shipmentId: string) => {
    const existing = tasks.find((t) => t.subject_shipment_id === shipmentId)
    if (existing) {
      navigate(`/workspace/${existing.id}`)
    } else {
      navigate('/workspace')
    }
  }

  return (
    <div className="mx-auto max-w-[1280px] space-y-5 p-4 md:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-[20px] font-semibold tracking-[-0.015em] text-[var(--foreground)]">
            Shipments &amp; Orders
          </h1>
          <p className="mt-0.5 text-sm text-[var(--muted-foreground)]">
            Inbound freight shipments, 4-mode simulated parcels, and customer order commitments.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="flex rounded-xl border border-[var(--border)] bg-white/80 p-1">
            <button
              type="button"
              onClick={() => setTab('shipments')}
              className={cn(
                'rounded-lg px-3 py-1.5 text-xs font-medium',
                tab === 'shipments'
                  ? 'bg-[var(--foreground)] text-white'
                  : 'text-[var(--muted-strong)]',
              )}
            >
              Shipments &amp; Parcels
            </button>
            <button
              type="button"
              onClick={() => setTab('orders')}
              className={cn(
                'rounded-lg px-3 py-1.5 text-xs font-medium',
                tab === 'orders'
                  ? 'bg-[var(--foreground)] text-white'
                  : 'text-[var(--muted-strong)]',
              )}
            >
              Customer Orders ({orders.length})
            </button>
          </div>
          <span className="rounded bg-[var(--warn-soft)] px-2.5 py-1 font-mono text-xs font-medium text-[var(--warn-ink)]">
            Simulated data
          </span>
        </div>
      </div>

      {snapshotQuery.isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-48 w-full" />
        </div>
      ) : snapshotQuery.isError ? (
        <ErrorState
          message="Could not load operational snapshot. Retry."
          onRetry={() => void snapshotQuery.refetch()}
        />
      ) : tab === 'shipments' ? (
        <div className="space-y-5">
          {/* Inbound Shipments */}
          <GlassPanel className="overflow-hidden">
            <div className="border-b border-[var(--border)] px-4 py-3 text-xs font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
              Inbound Shipments ({shipments.length})
            </div>
            {shipments.length === 0 ? (
              <div className="p-4">
                <EmptyState
                  title="No shipments"
                  description="No inbound shipments were returned in this scenario."
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-sm">
                  <thead>
                    <tr className="border-b border-[var(--border)] text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
                      <th className="px-4 py-3">Shipment</th>
                      <th className="px-4 py-3">Product</th>
                      <th className="px-4 py-3 text-right">Qty</th>
                      <th className="px-4 py-3">Destination</th>
                      <th className="px-4 py-3">ETA</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]">
                    {shipments.map((s) => (
                      <tr key={s.id} className="hover:bg-white/60">
                        <td className="px-4 py-3 font-mono text-xs font-semibold">{s.id}</td>
                        <td className="px-4 py-3 font-mono text-xs">{s.product_id}</td>
                        <td className="px-4 py-3 text-right font-mono tabular-nums">
                          {formatNumber(s.quantity)}
                        </td>
                        <td className="px-4 py-3 font-mono text-xs">
                          {s.destination_warehouse_id}
                        </td>
                        <td className="px-4 py-3 font-mono text-xs">{s.current_eta}</td>
                        <td className="px-4 py-3">
                          <span
                            className="rounded px-2 py-0.5 font-mono text-xs font-semibold"
                            style={{
                              backgroundColor:
                                s.status === 'delayed' ? 'var(--warn-soft)' : 'var(--ok-soft)',
                              color: s.status === 'delayed' ? 'var(--warn-ink)' : 'var(--ok)',
                            }}
                          >
                            {s.status}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-right">
                          <button
                            type="button"
                            onClick={() => openShipmentTask(s.id)}
                            className="pressable inline-flex h-8 items-center gap-1.5 rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs font-medium text-[var(--foreground)]"
                          >
                            <Split className="h-3.5 w-3.5" strokeWidth={1.75} />
                            <span>Workspace</span>
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </GlassPanel>

          {/* 4-Mode Parcel Directory */}
          <GlassPanel className="overflow-hidden">
            <div className="border-b border-[var(--border)] px-4 py-3 text-xs font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
              Simulated Parcels ({parcels.length})
            </div>
            {parcels.length === 0 ? (
              <div className="p-4">
                <EmptyState
                  title="No simulated parcels"
                  description="Add a parcel on the Logistics Control Map to track it here."
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-sm">
                  <thead>
                    <tr className="border-b border-[var(--border)] text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
                      <th className="px-4 py-3">Parcel ID</th>
                      <th className="px-4 py-3">Mode</th>
                      <th className="px-4 py-3">Location</th>
                      <th className="px-4 py-3">Route</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3 text-right">Map</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]">
                    {parcels.map((p) => (
                      <tr key={p.id} className="hover:bg-white/60">
                        <td className="px-4 py-3 font-mono text-xs font-semibold">{p.id}</td>
                        <td className="px-4 py-3">
                          <TransportModeBadge mode={p.transport_mode} />
                        </td>
                        <td className="px-4 py-3 text-xs text-[var(--foreground)]">
                          {p.current_location_name}
                        </td>
                        <td className="px-4 py-3 text-xs text-[var(--muted-strong)]">
                          {p.origin_name ?? '—'} -&gt; {p.destination_name ?? '—'}
                        </td>
                        <td className="px-4 py-3 font-mono text-xs">{p.status}</td>
                        <td className="px-4 py-3 text-right">
                          <button
                            type="button"
                            onClick={() => {
                              highlightParcel(p.id, {
                                lng: p.position_lng,
                                lat: p.position_lat,
                                zoom: 7.5,
                              })
                              navigate('/logistics/map')
                            }}
                            className="pressable inline-flex h-8 items-center gap-1 rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs font-medium text-[var(--agent)]"
                          >
                            <MapPin className="h-3.5 w-3.5" strokeWidth={1.75} />
                            <span>Locate on Map</span>
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </GlassPanel>
        </div>
      ) : (
        <GlassPanel className="overflow-hidden">
          {orders.length === 0 ? (
            <div className="p-4">
              <EmptyState
                title="No customer orders"
                description="No customer orders are present in this snapshot."
              />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-sm">
                <thead>
                  <tr className="border-b border-[var(--border)] text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
                    <th className="px-4 py-3">Order</th>
                    <th className="px-4 py-3">Customer</th>
                    <th className="px-4 py-3">Product</th>
                    <th className="px-4 py-3 text-right">Qty</th>
                    <th className="px-4 py-3">Warehouse</th>
                    <th className="px-4 py-3">Due / Promised</th>
                    <th className="px-4 py-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {orders.map((o) => (
                    <tr key={o.id} className="hover:bg-white/60">
                      <td className="px-4 py-3 font-mono text-xs font-semibold">{o.id}</td>
                      <td className="px-4 py-3 text-xs font-medium text-[var(--foreground)]">
                        {o.customer_name}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs">{o.product_id}</td>
                      <td className="px-4 py-3 text-right font-mono tabular-nums">
                        {formatNumber(o.quantity)}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs">
                        {o.fulfilment_warehouse_id}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-[var(--muted-strong)]">
                        {o.due_date} / {o.promised_date}
                      </td>
                      <td className="px-4 py-3">
                        <span
                          className="rounded px-2 py-0.5 font-mono text-xs font-semibold"
                          style={{
                            backgroundColor:
                              o.status === 'at_risk' || o.status === 'delayed'
                                ? 'var(--warn-soft)'
                                : 'var(--ok-soft)',
                            color:
                              o.status === 'at_risk' || o.status === 'delayed'
                                ? 'var(--warn-ink)'
                                : 'var(--ok)',
                          }}
                        >
                          {o.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </GlassPanel>
      )}
    </div>
  )
}
