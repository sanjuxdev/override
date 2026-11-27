import { useState } from 'react'
import { AlertTriangle, ChevronDown, ChevronRight, MessageSquare } from 'lucide-react'
import { cn, formatTimestamp } from '@/lib/utils'
import { AgentActivityFeed } from './AgentActivityFeed'
import { AgentQuestionCard } from './AgentQuestionCard'
import type { TaskDetailOut, TaskEventOut } from '@/types/api'

export function CollaborationTimeline({
  task,
  events,
  readOnly = false,
}: {
  task: TaskDetailOut
  events: TaskEventOut[]
  readOnly?: boolean
}) {
  const [showStaleDetails, setShowStaleDetails] = useState(false)

  if (task.mode === 'baseline') {
    return (
      <div className="space-y-3">
        {task.active_run && (
          <div className="rounded-xl border border-[var(--border)] bg-white/80 p-3 text-sm text-[var(--muted-strong)]">
            Working...
          </div>
        )}
        {events
          .filter((e) => e.type === 'message.human' || e.type === 'message.agent')
          .map((ev) => (
            <div
              key={ev.seq}
              className={cn(
                'rounded-xl border border-[var(--border)] bg-white/85 p-3 text-sm',
                ev.type === 'message.human'
                  ? 'border-l-[3px] border-l-[var(--human)]'
                  : 'border-l-[3px] border-l-[var(--agent)]',
              )}
            >
              <div className="text-[11px] font-semibold uppercase tracking-[0.04em] text-[var(--muted-foreground)]">
                {ev.type === 'message.human' ? 'You' : 'Agent'} ·{' '}
                {formatTimestamp(ev.created_at)}
              </div>
              <p className="mt-1 text-[var(--foreground)]">
                {String(ev.payload?.text ?? '')}
              </p>
            </div>
          ))}
        {task.open_question && (
          <AgentQuestionCard
            key={task.open_question.id}
            taskId={task.id}
            revision={task.revision}
            question={task.open_question}
            readOnly={readOnly}
          />
        )}
      </div>
    )
  }

  const supersededRunIds = new Set<string>(
    events
      .filter((e) => e.type === 'run.superseded' && e.run_id)
      .map((e) => e.run_id as string),
  )

  const staleEvents = events.filter((e) => e.type === 'stale_result.discarded')

  // Group contiguous activity events by run_id while preserving chronological order
  const runGroups = new Map<string, TaskEventOut[]>()
  for (const ev of events) {
    if (
      ev.run_id &&
      (ev.type === 'activity.started' ||
        ev.type === 'activity.completed' ||
        ev.type === 'activity.discarded')
    ) {
      const list = runGroups.get(ev.run_id) ?? []
      list.push(ev)
      runGroups.set(ev.run_id, list)
    }
  }

  const renderedRunFeeds = new Set<string>()

  return (
    <div aria-live="polite" className="space-y-2.5">
      {events.map((ev) => {
        const p = ev.payload ?? {}

        if (ev.type === 'run.started') {
          const runId = ev.run_id ?? String(p.run_id ?? '')
          const isSuperseded = supersededRunIds.has(runId)
          const reusedIds = Array.isArray(p.reused_activity_ids)
            ? (p.reused_activity_ids as string[])
            : []
          const runActivities = runGroups.get(runId) ?? []
          renderedRunFeeds.add(runId)

          return (
            <div key={ev.seq} className="space-y-1.5 pt-1">
              <div
                className={cn(
                  'flex items-center justify-between gap-2 text-xs font-semibold text-[var(--muted-strong)]',
                  isSuperseded && 'line-through text-[var(--muted-foreground)]',
                )}
              >
                <span>
                  Run · {String(p.kind ?? 'investigate')} · rev {ev.revision}
                </span>
                {isSuperseded && (
                  <span className="rounded bg-black/5 px-1.5 py-0.5 font-mono text-[10px] no-underline">
                    Superseded
                  </span>
                )}
              </div>
              {reusedIds.length > 0 && (
                <div className="text-[11px] text-[var(--muted-foreground)]">
                  Reused {reusedIds.length} finding(s) from prior run
                </div>
              )}
              {runActivities.length > 0 && (
                <AgentActivityFeed
                  events={runActivities}
                  supersededRunIds={supersededRunIds}
                />
              )}
            </div>
          )
        }

        if (
          ev.type === 'activity.started' ||
          ev.type === 'activity.completed' ||
          ev.type === 'activity.discarded'
        ) {
          if (ev.run_id && renderedRunFeeds.has(ev.run_id)) {
            return null
          }
          return (
            <AgentActivityFeed
              key={ev.seq}
              events={[ev]}
              supersededRunIds={supersededRunIds}
            />
          )
        }

        if (
          ev.type === 'constraint.added' ||
          ev.type === 'constraint.updated' ||
          ev.type === 'constraint.removed'
        ) {
          const verb =
            ev.type === 'constraint.added'
              ? 'added'
              : ev.type === 'constraint.updated'
                ? 'updated'
                : 'removed'
          const cObj = p.constraint as { type?: string } | undefined
          return (
            <div
              key={ev.seq}
              className="rounded-xl border border-[var(--border)] border-l-[3px] border-l-[var(--human)] bg-white/90 px-3 py-2 text-xs"
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-[var(--human-ink)]">
                  You {verb}: {cObj?.type ?? 'constraint'}
                </span>
                <span className="font-mono text-[10px] text-[var(--muted-foreground)]">
                  {formatTimestamp(ev.created_at)}
                </span>
              </div>
            </div>
          )
        }

        if (ev.type === 'explanation.rejected') {
          return (
            <div
              key={ev.seq}
              className="flex items-start gap-2 rounded-lg border border-[var(--warn)]/35 bg-[var(--warn-soft)]/50 px-3 py-2 text-xs text-[var(--warn-ink)]"
            >
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" strokeWidth={1.75} />
              <span>
                Explanation replaced by template: it contained a figure not in the results
              </span>
            </div>
          )
        }

        if (ev.type === 'plan.published') {
          return (
            <div
              key={ev.seq}
              className="rounded-lg border border-[var(--agent)]/25 bg-[var(--agent-soft)]/60 px-3 py-2 text-xs font-medium text-[var(--agent)]"
            >
              Plan v{String(p.version ?? '?')} published
            </div>
          )
        }

        if (ev.type === 'message.agent' || ev.type === 'message.human') {
          return (
            <div
              key={ev.seq}
              className="flex items-start gap-2 rounded-lg border border-[var(--border)] bg-white/80 px-3 py-2 text-xs"
            >
              <MessageSquare className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--muted-strong)]" />
              <span>{String(p.text ?? '')}</span>
            </div>
          )
        }

        if (ev.type === 'action.executed') {
          return (
            <div
              key={ev.seq}
              className="rounded-lg border border-[var(--ok)]/30 bg-[var(--ok-soft)] px-3 py-2 text-xs font-medium text-[var(--ok)]"
            >
              Executed: {String(p.summary ?? p.action_type ?? 'Action')}
            </div>
          )
        }

        if (ev.type === 'stale_result.discarded') {
          return null
        }

        return null
      })}

      {task.open_question && (
        <AgentQuestionCard
          key={task.open_question.id}
          taskId={task.id}
          revision={task.revision}
          question={task.open_question}
          readOnly={readOnly}
        />
      )}

      {staleEvents.length > 0 && (
        <div className="pt-1">
          <button
            type="button"
            onClick={() => setShowStaleDetails((v) => !v)}
            className="flex items-center gap-1 text-[11px] font-medium text-[var(--muted-foreground)] hover:text-[var(--foreground)]"
          >
            {showStaleDetails ? (
              <ChevronDown className="h-3 w-3" />
            ) : (
              <ChevronRight className="h-3 w-3" />
            )}
            <span>Details ({staleEvents.length} stale result discarded)</span>
          </button>
          {showStaleDetails && (
            <div className="mt-1 space-y-1">
              {staleEvents.map((ev) => (
                <div
                  key={ev.seq}
                  className="rounded bg-black/5 px-2.5 py-1 font-mono text-[11px] text-[var(--muted-strong)]"
                >
                  Stale result discarded (run {ev.run_id}, base rev{' '}
                  {String(ev.payload?.attempted_base_revision ?? '?')})
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
