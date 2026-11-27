import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '@/api/client'
import { cn, formatTimestamp } from '@/lib/utils'
import { GlassPanel } from '@/components/ui/GlassPanel'
import { EmptyState, ErrorState, Skeleton } from '@/components/ui/States'
import { VaulDrawer } from '@/components/ui/VaulDrawer'
import type { GlobalActivityEventOut } from '@/types/api'

export function ActivityPage() {
  const [actorFilter, setActorFilter] = useState<string>('')
  const [selectedEvent, setSelectedEvent] =
    useState<GlobalActivityEventOut | null>(null)

  const activityQuery = useQuery({
    queryKey: ['activity', actorFilter],
    queryFn: () =>
      api.listActivity({
        actor: actorFilter || undefined,
        limit: 100,
      }),
  })

  const events = activityQuery.data?.events ?? []

  return (
    <div className="mx-auto max-w-[1280px] space-y-5 p-4 md:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-[20px] font-semibold tracking-[-0.015em] text-[var(--foreground)]">
            Activity &amp; Audit Trail
          </h1>
          <p className="mt-0.5 text-sm text-[var(--muted-foreground)]">
            Chronological log of human interventions, agent runs, and system executions.
          </p>
        </div>

        <select
          value={actorFilter}
          onChange={(e) => setActorFilter(e.target.value)}
          aria-label="Filter by actor"
          className="h-9 rounded-xl border border-[var(--border)] bg-white px-3 text-xs"
        >
          <option value="">All actors</option>
          <option value="human">Human interventions</option>
          <option value="agent">Agent</option>
          <option value="system">System</option>
        </select>
      </div>

      <GlassPanel className="p-4">
        {activityQuery.isLoading ? (
          <div className="space-y-2">
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
          </div>
        ) : activityQuery.isError ? (
          <ErrorState
            message="Could not load audit trail."
            onRetry={() => void activityQuery.refetch()}
          />
        ) : events.length === 0 ? (
          <EmptyState
            title="No audit events"
            description="No audit events match the active filters. Clear filters or create a task to record events."
          />
        ) : (
          <div className="space-y-2">
            {events.map((ev) => (
              <div
                key={ev.id}
                onClick={() => setSelectedEvent(ev)}
                className={cn(
                  'flex cursor-pointer flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--border)] bg-white/80 px-3.5 py-2.5 hover:bg-white',
                  ev.actor === 'human' && 'border-l-[3px] border-l-[var(--human)]',
                  ev.actor === 'agent' && 'border-l-[3px] border-l-[var(--agent)]',
                )}
              >
                <div className="min-w-0 space-y-0.5">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-[var(--foreground)]">
                      {ev.type}
                    </span>
                    <span className="rounded bg-black/5 px-1.5 py-0.5 font-mono text-[10px] text-[var(--muted-strong)]">
                      {ev.actor}
                    </span>
                    <span className="text-xs text-[var(--muted-strong)]">
                      {ev.task_title}
                    </span>
                  </div>
                  <div className="font-mono text-[11px] text-[var(--muted-foreground)]">
                    seq {ev.seq} · rev {ev.revision} · {formatTimestamp(ev.created_at)}
                  </div>
                </div>
                <Link
                  to={`/workspace/${ev.task_id}`}
                  onClick={(e) => e.stopPropagation()}
                  className="rounded-lg border border-[var(--border)] bg-white px-2.5 py-1 text-xs font-medium text-[var(--agent)]"
                >
                  Open Task
                </Link>
              </div>
            ))}
          </div>
        )}
      </GlassPanel>

      <VaulDrawer
        open={selectedEvent !== null}
        onOpenChange={(o) => !o && setSelectedEvent(null)}
        title={selectedEvent ? selectedEvent.type : 'Event Payload'}
        description={
          selectedEvent
            ? `${selectedEvent.task_title} · seq ${selectedEvent.seq} · rev ${selectedEvent.revision}`
            : undefined
        }
      >
        {selectedEvent && (
          <pre className="overflow-x-auto rounded-xl border border-[var(--border)] bg-white/80 p-3 font-mono text-xs">
            {JSON.stringify(selectedEvent.payload, null, 2)}
          </pre>
        )}
      </VaulDrawer>
    </div>
  )
}
