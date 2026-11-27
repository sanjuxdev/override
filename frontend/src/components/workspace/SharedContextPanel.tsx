import { useState } from 'react'
import { AlertTriangle, Boxes, MapPin } from 'lucide-react'
import { cn, formatNumber, formatRelativeTime } from '@/lib/utils'
import { LogisticsMapCanvas } from '@/components/map/LogisticsMapCanvas'
import { Skeleton } from '@/components/ui/States'
import type { OperationsSnapshot, ParcelOut } from '@/types/api'

interface SharedContextPanelProps {
  snapshot?: OperationsSnapshot
  parcels?: ParcelOut[]
  isLoading?: boolean
}

export function SharedContextPanel({
  snapshot,
  parcels = [],
  isLoading = false,
}: SharedContextPanelProps) {
  const [tab, setTab] = useState<'map' | 'inventory'>('map')

  return (
    <div className="glass-panel flex h-full flex-col overflow-hidden rounded-2xl">
      <div className="flex items-center justify-between border-b border-[var(--border)] px-4 py-2.5">
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setTab('map')}
            className={cn(
              'pressable inline-flex h-8 items-center gap-1.5 rounded-lg px-2.5 text-xs font-medium',
              tab === 'map'
                ? 'bg-white text-[var(--foreground)] shadow-xs border border-[var(--border)]'
                : 'text-[var(--muted-strong)] hover:text-[var(--foreground)]',
            )}
          >
            <MapPin className="h-3.5 w-3.5" strokeWidth={1.75} />
            <span>Situation Map</span>
          </button>
          <button
            type="button"
            onClick={() => setTab('inventory')}
            className={cn(
              'pressable inline-flex h-8 items-center gap-1.5 rounded-lg px-2.5 text-xs font-medium',
              tab === 'inventory'
                ? 'bg-white text-[var(--foreground)] shadow-xs border border-[var(--border)]'
                : 'text-[var(--muted-strong)] hover:text-[var(--foreground)]',
            )}
          >
            <Boxes className="h-3.5 w-3.5" strokeWidth={1.75} />
            <span>Inventory</span>
          </button>
        </div>
        <span className="font-mono text-[11px] text-[var(--muted-foreground)]">
          {snapshot?.scenario ?? 'S1'} · {snapshot?.day0 ?? '2026-11-27'}
        </span>
      </div>

      <div className="min-h-0 flex-1 p-3">
        {isLoading ? (
          <Skeleton className="h-full w-full min-h-[220px]" />
        ) : tab === 'map' ? (
          <LogisticsMapCanvas
            snapshot={snapshot}
            parcels={parcels}
            compact
            className="min-h-[240px]"
          />
        ) : (
          <div className="h-full overflow-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[var(--border)] text-[11px] font-semibold uppercase tracking-[0.04em] text-[var(--muted-foreground)]">
                  <th className="py-2 pr-3">Warehouse</th>
                  <th className="py-2 px-2 text-right">On hand</th>
                  <th className="py-2 px-2 text-right">Reserved</th>
                  <th className="py-2 px-2 text-right">Blocked</th>
                  <th className="py-2 px-2 text-right">Available</th>
                  <th className="py-2 pl-2 text-right">Incoming</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {(snapshot?.inventory ?? []).map((row) => (
                  <tr key={`${row.warehouse_id}-${row.product_id}`}>
                    <td className="py-2.5 pr-3">
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-semibold text-[var(--foreground)]">
                          {row.warehouse_id}
                        </span>
                        <span className="font-mono text-[11px] text-[var(--muted-foreground)]">
                          {row.product_id}
                        </span>
                      </div>
                      {row.stale && (
                        <div className="mt-1 inline-flex items-center gap-1 rounded bg-[var(--warn-soft)] px-1.5 py-0.5 text-[10px] font-medium text-[var(--warn-ink)]">
                          <AlertTriangle className="h-3 w-3" strokeWidth={1.75} />
                          <span>Stale · verified {formatRelativeTime(row.last_verified_at)}</span>
                        </div>
                      )}
                    </td>
                    <td className="py-2.5 px-2 text-right font-mono tabular-nums">
                      {formatNumber(row.on_hand)}
                    </td>
                    <td className="py-2.5 px-2 text-right font-mono tabular-nums text-[var(--muted-strong)]">
                      {formatNumber(row.reserved)}
                    </td>
                    <td className="py-2.5 px-2 text-right font-mono tabular-nums text-[var(--muted-strong)]">
                      {formatNumber(row.blocked)}
                    </td>
                    <td
                      className={cn(
                        'py-2.5 px-2 text-right font-mono tabular-nums font-semibold',
                        row.available <= 50 ? 'text-[var(--danger)]' : 'text-[var(--ok)]',
                      )}
                    >
                      {formatNumber(row.available)}
                    </td>
                    <td className="py-2.5 pl-2 text-right font-mono tabular-nums text-[var(--muted-strong)]">
                      {formatNumber(row.incoming)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
