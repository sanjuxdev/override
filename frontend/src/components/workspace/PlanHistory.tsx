import { useState } from 'react'
import { GitCompare } from 'lucide-react'
import { cn } from '@/lib/utils'
import type { PlanVersionOut, PlanVersionSummary } from '@/types/api'

export function PlanHistory({
  versions,
  selectedVersion,
  onSelectVersion,
  plan,
}: {
  versions: PlanVersionSummary[]
  selectedVersion: number
  onSelectVersion: (v: number) => void
  plan: PlanVersionOut | null
}) {
  const [showChanges, setShowChanges] = useState(false)

  if (versions.length === 0) return null

  const changes = plan?.changes

  return (
    <div className="space-y-2 border-b border-[var(--border)] px-4 py-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <span className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
            Plan
          </span>
          {versions.map((v) => (
            <button
              key={v.version}
              type="button"
              onClick={() => onSelectVersion(v.version)}
              className={cn(
                'pressable rounded-lg px-2 py-1 font-mono text-xs font-medium',
                selectedVersion === v.version
                  ? 'bg-[var(--foreground)] text-white'
                  : 'border border-[var(--border)] bg-white text-[var(--muted-strong)] hover:text-[var(--foreground)]',
              )}
            >
              v{v.version}
            </button>
          ))}
          {plan?.status === 'superseded' && (
            <span className="rounded bg-black/5 px-2 py-0.5 font-mono text-[11px] text-[var(--muted-strong)]">
              Superseded
            </span>
          )}
          {plan?.status === 'executed' && (
            <span className="rounded bg-[var(--ok-soft)] px-2 py-0.5 font-mono text-[11px] font-medium text-[var(--ok)]">
              Executed
            </span>
          )}
        </div>

        {changes && (
          <button
            type="button"
            onClick={() => setShowChanges((v) => !v)}
            className="pressable inline-flex h-7 items-center gap-1.5 rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs font-medium text-[var(--muted-strong)] hover:text-[var(--foreground)]"
          >
            <GitCompare className="h-3.5 w-3.5" strokeWidth={1.75} />
            <span>What changed</span>
          </button>
        )}
      </div>

      {showChanges && changes && (
        <div className="rounded-xl border border-[var(--border)] bg-white/85 p-3 text-xs space-y-1.5">
          {changes.constraints_added.length > 0 && (
            <div>
              <span className="font-semibold text-[var(--human-ink)]">Constraints added:</span>{' '}
              <span className="font-mono">{changes.constraints_added.join(', ')}</span>
            </div>
          )}
          {changes.constraints_removed.length > 0 && (
            <div>
              <span className="font-semibold text-[var(--muted-strong)]">
                Constraints removed:
              </span>{' '}
              <span className="font-mono">{changes.constraints_removed.join(', ')}</span>
            </div>
          )}
          {changes.options_added.length > 0 && (
            <div>
              <span className="font-semibold text-[var(--agent)]">Options added:</span>{' '}
              <span className="font-mono">{changes.options_added.join(', ')}</span>
            </div>
          )}
          {changes.orders.length > 0 && (
            <div className="space-y-1 pt-1">
              {changes.orders.map((o) => (
                <div key={o.order_id} className="flex items-center gap-2 font-mono text-[11px]">
                  <span className="font-semibold">{o.order_id}:</span>
                  <span className="text-[var(--muted-foreground)] line-through">{o.before}</span>
                  <span>-&gt;</span>
                  <span className="font-semibold text-[var(--ok)]">{o.after}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
