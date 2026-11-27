import { Activity, Info } from 'lucide-react'
import { TaskStatusBadge } from '@/components/ui/StatusBadge'
import type { TaskDetailOut } from '@/types/api'

export function AgentStatusBar({ task }: { task: TaskDetailOut }) {
  const isBaseline = task.mode === 'baseline' || task.mode === 'baseline_info'

  return (
    <div className="space-y-2">
      {isBaseline && (
        <div className="flex items-center gap-2 rounded-xl border border-[var(--border)] bg-white/80 px-3 py-2 text-xs font-medium text-[var(--muted-strong)]">
          <Info className="h-4 w-4 shrink-0 text-[var(--agent)]" strokeWidth={1.75} />
          <span>
            {task.mode === 'baseline'
              ? 'Baseline: prompt-and-wait'
              : 'Baseline + information'}
          </span>
        </div>
      )}

      <div className="flex items-center justify-between gap-2 rounded-xl border border-[var(--border)] bg-white/75 px-3 py-2">
        <div className="flex items-center gap-2 min-w-0">
          <TaskStatusBadge status={task.status} />
          {task.active_run && (
            <span className="inline-flex items-center gap-1 truncate font-mono text-[11px] text-[var(--agent)]">
              <Activity className="h-3.5 w-3.5 shrink-0 animate-spin" strokeWidth={1.75} />
              <span>
                {task.active_run.kind} · base rev {task.active_run.base_revision}
              </span>
            </span>
          )}
        </div>
        <span className="font-mono text-[11px] text-[var(--muted-foreground)]">
          rev {task.revision}
        </span>
      </div>
    </div>
  )
}
