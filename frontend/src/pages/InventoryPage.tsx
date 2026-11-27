import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { AlertTriangle } from 'lucide-react'
import { api } from '@/api/client'
import { cn, formatNumber, formatRelativeTime } from '@/lib/utils'
import { WarehouseHub3D } from '@/3d'
import { GlassPanel } from '@/components/ui/GlassPanel'
import { EmptyState, ErrorState, Skeleton } from '@/components/ui/States'
import { VaulDrawer } from '@/components/ui/VaulDrawer'
import type { InventoryOut, WarehouseOut } from '@/types/api'

export function InventoryPage() {
  const [selectedWh, setSelectedWh] = useState<{
    warehouse: WarehouseOut
    inventory: InventoryOut[]
  } | null>(null)

  const snapshotQuery = useQuery({
    queryKey: ['snapshot'],
    queryFn: () => api.getSnapshot(),
  })

  const snapshot = snapshotQuery.data
  const warehouses = snapshot?.warehouses ?? []
  const inventory = snapshot?.inventory ?? []

  return (
    <div className="mx-auto max-w-[1280px] space-y-5 p-4 md:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-[20px] font-semibold tracking-[-0.015em] text-[var(--foreground)]">
            Inventory &amp; Warehouses
          </h1>
          <p className="mt-0.5 text-sm text-[var(--muted-foreground)]">
            Warehouse stock posture, reservation commitments, and verification freshness.
          </p>
        </div>
        <span className="rounded bg-[var(--warn-soft)] px-2.5 py-1 font-mono text-xs font-medium text-[var(--warn-ink)]">
          Simulated data
        </span>
      </div>

      {/* Warehouse Hub 3D Cards */}
      {!snapshotQuery.isLoading && warehouses.length > 0 && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          {warehouses.map((wh) => {
            const whInv = inventory.filter((i) => i.warehouse_id === wh.id)
            const totalAvail = whInv.reduce((acc, r) => acc + r.available, 0)
            const isShortage = totalAvail <= 50

            return (
              <GlassPanel
                key={wh.id}
                onClick={() => setSelectedWh({ warehouse: wh, inventory: whInv })}
                className="hover-lift pressable flex cursor-pointer items-center justify-between gap-3 p-4"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-semibold">{wh.id}</span>
                    {isShortage && (
                      <span className="rounded bg-[var(--danger-soft)] px-1.5 py-0.5 text-[10px] font-semibold text-[var(--danger)]">
                        Low stock
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-[var(--muted-strong)]">{wh.name}</div>
                  <div className="font-mono text-lg font-semibold tabular-nums">
                    {formatNumber(totalAvail)}{' '}
                    <span className="text-xs font-normal text-[var(--muted-foreground)]">
                      avail
                    </span>
                  </div>
                </div>
                <WarehouseHub3D
                  className="h-20 w-24 shrink-0"
                  statusColor={isShortage ? '#B42424' : '#0E7A45'}
                />
              </GlassPanel>
            )
          })}
        </div>
      )}

      {/* Dense Tabular Inventory Table */}
      <GlassPanel className="overflow-hidden">
        {snapshotQuery.isLoading ? (
          <div className="p-4 space-y-2">
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
          </div>
        ) : snapshotQuery.isError ? (
          <div className="p-4">
            <ErrorState
              message="Could not load operational snapshot. Retry."
              onRetry={() => void snapshotQuery.refetch()}
            />
          </div>
        ) : inventory.length === 0 ? (
          <div className="p-4">
            <EmptyState
              title="No inventory records"
              description="No warehouse stock records were returned in the operational snapshot."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[var(--border)] text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
                  <th className="px-4 py-3">Warehouse</th>
                  <th className="px-4 py-3">Product</th>
                  <th className="px-4 py-3 text-right">On hand</th>
                  <th className="px-4 py-3 text-right">Reserved</th>
                  <th className="px-4 py-3 text-right">Blocked</th>
                  <th className="px-4 py-3 text-right">Available</th>
                  <th className="px-4 py-3 text-right">Incoming</th>
                  <th className="px-4 py-3">Verification</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {inventory.map((row) => {
                  const wh = warehouses.find((w) => w.id === row.warehouse_id)
                  return (
                    <tr
                      key={`${row.warehouse_id}-${row.product_id}`}
                      onClick={() =>
                        wh &&
                        setSelectedWh({
                          warehouse: wh,
                          inventory: inventory.filter(
                            (i) => i.warehouse_id === wh.id,
                          ),
                        })
                      }
                      className="cursor-pointer hover:bg-white/60"
                    >
                      <td className="px-4 py-3">
                        <span className="font-mono text-xs font-semibold">
                          {row.warehouse_id}
                        </span>
                        {wh && (
                          <span className="ml-2 text-xs text-[var(--muted-foreground)]">
                            {wh.name}
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs">{row.product_id}</td>
                      <td className="px-4 py-3 text-right font-mono tabular-nums">
                        {formatNumber(row.on_hand)}
                      </td>
                      <td className="px-4 py-3 text-right font-mono tabular-nums text-[var(--muted-strong)]">
                        {formatNumber(row.reserved)}
                      </td>
                      <td className="px-4 py-3 text-right font-mono tabular-nums text-[var(--muted-strong)]">
                        {formatNumber(row.blocked)}
                      </td>
                      <td
                        className={cn(
                          'px-4 py-3 text-right font-mono tabular-nums font-semibold',
                          row.available <= 50 ? 'text-[var(--danger)]' : 'text-[var(--ok)]',
                        )}
                      >
                        {formatNumber(row.available)}
                      </td>
                      <td className="px-4 py-3 text-right font-mono tabular-nums text-[var(--muted-strong)]">
                        {formatNumber(row.incoming)}
                      </td>
                      <td className="px-4 py-3">
                        {row.stale ? (
                          <span className="inline-flex items-center gap-1 rounded bg-[var(--warn-soft)] px-2 py-0.5 text-xs font-medium text-[var(--warn-ink)]">
                            <AlertTriangle className="h-3.5 w-3.5" strokeWidth={1.75} />
                            <span>
                              Stale · last verified {formatRelativeTime(row.last_verified_at)}
                            </span>
                          </span>
                        ) : (
                          <span className="font-mono text-xs text-[var(--muted-foreground)]">
                            {formatRelativeTime(row.last_verified_at)}
                          </span>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </GlassPanel>

      <VaulDrawer
        open={selectedWh !== null}
        onOpenChange={(open) => !open && setSelectedWh(null)}
        title={
          selectedWh
            ? `${selectedWh.warehouse.id} — ${selectedWh.warehouse.name}`
            : 'Warehouse Detail'
        }
        description={selectedWh ? `${selectedWh.warehouse.city}` : undefined}
      >
        {selectedWh && (
          <div className="space-y-4">
            <div className="flex justify-center rounded-xl border border-[var(--border)] bg-white/70 py-3">
              <WarehouseHub3D className="h-24 w-28" />
            </div>
            <div className="rounded-xl border border-[var(--border)] bg-white/80 p-3 font-mono text-xs space-y-1">
              <div>
                Coordinates: {selectedWh.warehouse.lat.toFixed(4)},{' '}
                {selectedWh.warehouse.lng.toFixed(4)}
              </div>
              {selectedWh.inventory.map((item) => (
                <div key={item.product_id} className="pt-2 border-t border-[var(--border)]">
                  <div className="font-semibold">{item.product_id}</div>
                  <div>
                    On hand: {item.on_hand} · Reserved: {item.reserved} · Blocked:{' '}
                    {item.blocked} · Available: {item.available}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </VaulDrawer>
    </div>
  )
}
