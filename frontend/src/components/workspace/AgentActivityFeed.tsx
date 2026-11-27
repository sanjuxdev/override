import { useState } from 'react'
import { Check, ChevronDown, ChevronRight, Loader2, X } from 'lucide-react'
import { cn, formatTimestamp } from '@/lib/utils'
import type { TaskEventOut } from '@/types/api'

export function AgentActivityFeed({
  events,
  supersededRunIds,
}: {
  events: TaskEventOut[]
  supersededRunIds: Set<string>
}) {
  const [expandedIds, setExpandedIds] = useState<Set<number>>(new Set())

  const toggleExpand = (seq: number) => {
    setExpandedIds((prev) => {
      const next = new Set(prev)
      if (next.has(seq)) next.delete(seq)
      else next.add(seq)
      return next
    })
  }

  return (
    <div className="space-y-1.5">
      {events.map((ev) => {
        const isSuperseded = ev.run_id ? supersededRunIds.has(ev.run_id) : false
        const payload = ev.payload ?? {}

        if (ev.type === 'activity.started') {
          const isCompletedLater = events.some(
            (other) =>
              other.type === 'activity.completed' &&
              other.payload?.activity_id === payload.activity_id,
          )
          const isDiscardedLater = events.some(
            (other) =>
              other.type === 'activity.discarded' &&
              other.payload?.activity_id === payload.activity_id,
          )
          if (isCompletedLater || isDiscardedLater) return null

          return (
            <div
              key={ev.seq}
              className={cn(
                'flex items-center gap-2 rounded-lg border border-[var(--border)] bg-white/80 px-2.5 py-2 text-xs',
                isSuperseded && 'opacity-60 line-through',
              )}
            >
              <Loader2
                className="h-3.5 w-3.5 shrink-0 animate-spin text-[var(--agent)]"
                strokeWidth={1.75}
              />
              <span className="min-w-0 flex-1 truncate text-[var(--foreground)]">
                {String(payload.label ?? payload.tool ?? 'Running step')}
              </span>
              <span className="font-mono text-[10px] text-[var(--muted-foreground)]">
                {formatTimestamp(ev.created_at)}
              </span>
            </div>
          )
        }

        if (ev.type === 'activity.completed') {
          const expanded = expandedIds.has(ev.seq)
          return (
            <div
              key={ev.seq}
              className={cn(
                'rounded-lg border border-[var(--border)] bg-white/80 px-2.5 py-2 text-xs',
                isSuperseded && 'opacity-65',
              )}
            >
              <button
                type="button"
                onClick={() => toggleExpand(ev.seq)}
                className="flex w-full items-start gap-2 text-left"
              >
                <Check
                  className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--ok)]"
                  strokeWidth={1.75}
                />
                <span className="min-w-0 flex-1 text-[var(--foreground)]">
                  {String(payload.summary ?? 'Step completed')}
                </span>
                {expanded ? (
                  <ChevronDown className="h-3.5 w-3.5 shrink-0 text-[var(--muted-foreground)]" />
                ) : (
                  <ChevronRight className="h-3.5 w-3.5 shrink-0 text-[var(--muted-foreground)]" />
                )}
              </button>
              {expanded && payload.result != null && (
                <pre className="mt-2 overflow-x-auto rounded bg-black/5 p-2 font-mono text-[11px] text-[var(--muted-strong)]">
                  {JSON.stringify(payload.result, null, 2)}
                </pre>
              )}
            </div>
          )
        }

        if (ev.type === 'activity.discarded') {
          return (
            <div
              key={ev.seq}
              className="flex items-center gap-2 rounded-lg border border-[var(--border)] bg-white/50 px-2.5 py-1.5 text-xs text-[var(--muted-foreground)] line-through"
            >
              <X className="h-3.5 w-3.5 shrink-0" strokeWidth={1.75} />
              <span>Discarded: superseded by your change</span>
            </div>
          )
        }

        return null
      })}
    </div>
  )
}
