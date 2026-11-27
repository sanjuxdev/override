import { TaskStatusBadge } from '@/components/ui/StatusBadge'
import type { TaskDetailOut } from '@/types/api'

export function TaskHeader({
  task,
  sseStatus,
}: {
  task: TaskDetailOut
  sseStatus: 'connecting' | 'open' | 'reconnecting' | 'closed'
}) {
  return (
    <div className="glass-panel flex flex-wrap items-center justify-between gap-3 rounded-2xl px-4 py-3">
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="truncate text-[20px] font-semibold tracking-[-0.015em] text-[var(--foreground)]">
            {task.title}
          </h1>
          {task.subject_shipment_id && (
            <span className="rounded bg-black/5 px-2 py-0.5 font-mono text-xs font-medium text-[var(--muted-strong)]">
              {task.subject_shipment_id}
            </span>
          )}
          <TaskStatusBadge status={task.status} />
          <span className="rounded bg-black/5 px-2 py-0.5 font-mono text-xs text-[var(--muted-strong)]">
            rev {task.revision}
          </span>
        </div>
        <p className="mt-1 truncate text-xs text-[var(--muted-foreground)]" title={task.goal}>
          {task.goal}
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <span className="rounded bg-[var(--warn-soft)] px-2 py-0.5 font-mono text-[11px] font-medium text-[var(--warn-ink)]">
          Simulated data
        </span>
        {task.agent_mode === 'scripted' && (
          <span className="rounded bg-[var(--agent-soft)] px-2 py-0.5 font-mono text-[11px] font-medium text-[var(--agent)]">
            Scripted agent
          </span>
        )}
        <span
          className="inline-flex items-center gap-1.5 rounded-full border border-[var(--border)] bg-white/80 px-2.5 py-0.5 font-mono text-[11px] text-[var(--muted-strong)]"
          title="Live SSE event stream status"
        >
          <span
            className="h-1.5 w-1.5 rounded-full"
            style={{
              backgroundColor:
                sseStatus === 'open'
                  ? 'var(--ok)'
                  : sseStatus === 'reconnecting' || sseStatus === 'connecting'
                    ? 'var(--warn)'
                    : 'var(--muted-foreground)',
            }}
          />
          <span>{sseStatus === 'open' ? 'Live' : sseStatus}</span>
        </span>
      </div>
    </div>
  )
}
