import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Pause, Play, RefreshCw, XOctagon } from 'lucide-react'
import { toast } from 'sonner'
import { api, ApiError } from '@/api/client'
import type { TaskDetailOut } from '@/types/api'

export function InterventionController({
  task,
  readOnly = false,
}: {
  task: TaskDetailOut
  readOnly?: boolean
}) {
  const queryClient = useQueryClient()

  const controlMutation = useMutation({
    mutationFn: (action: 'pause' | 'resume' | 'cancel' | 'retry') =>
      api.controlTask(task.id, {
        expected_revision: task.revision,
        action,
      }),
    onSuccess: (res, action) => {
      toast.success(`Task ${action} applied (rev ${res.revision})`)
      void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
    },
    onError: (err) => {
      if (err instanceof ApiError && err.code === 'revision_conflict') {
        toast.error('The task changed. Review and try again.')
        void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
      } else {
        toast.error(err instanceof Error ? err.message : 'Control action failed')
      }
    },
  })

  const isTerminal = task.status === 'completed' || task.status === 'cancelled'
  const canPause = task.status === 'active'
  const canResume = task.status === 'paused'
  const canRetry = task.status === 'failed'
  const canCancel =
    task.status === 'active' ||
    task.status === 'awaiting_human' ||
    task.status === 'awaiting_approval' ||
    task.status === 'paused'

  if (isTerminal) return null

  return (
    <div className="rounded-xl border border-[var(--border)] bg-white/75 p-3 space-y-2">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
          Run Control
        </span>
        <kbd className="rounded border border-[var(--border)] bg-white px-1.5 py-0.5 font-mono text-[10px] text-[var(--muted-foreground)]">
          ⌘I instruct
        </kbd>
      </div>
      <div className="flex flex-wrap gap-2">
        {canPause && (
          <button
            type="button"
            disabled={readOnly || controlMutation.isPending}
            onClick={() => controlMutation.mutate('pause')}
            className="pressable inline-flex h-8 items-center gap-1.5 rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs font-medium text-[var(--foreground)] disabled:opacity-50"
          >
            <Pause className="h-3.5 w-3.5" strokeWidth={1.75} />
            <span>Pause</span>
          </button>
        )}
        {canResume && (
          <button
            type="button"
            disabled={readOnly || controlMutation.isPending}
            onClick={() => controlMutation.mutate('resume')}
            className="pressable inline-flex h-8 items-center gap-1.5 rounded-lg bg-[var(--foreground)] px-2.5 text-xs font-medium text-white disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" strokeWidth={1.75} />
            <span>Resume</span>
          </button>
        )}
        {canRetry && (
          <button
            type="button"
            disabled={readOnly || controlMutation.isPending}
            onClick={() => controlMutation.mutate('retry')}
            className="pressable inline-flex h-8 items-center gap-1.5 rounded-lg bg-[var(--human-ink)] px-2.5 text-xs font-medium text-white disabled:opacity-50"
          >
            <RefreshCw className="h-3.5 w-3.5" strokeWidth={1.75} />
            <span>Retry</span>
          </button>
        )}
        {canCancel && (
          <button
            type="button"
            disabled={readOnly || controlMutation.isPending}
            onClick={() => controlMutation.mutate('cancel')}
            className="pressable inline-flex h-8 items-center gap-1.5 rounded-lg border border-[var(--danger)]/30 bg-[var(--danger-soft)] px-2.5 text-xs font-medium text-[var(--danger)] disabled:opacity-50"
          >
            <XOctagon className="h-3.5 w-3.5" strokeWidth={1.75} />
            <span>Cancel task</span>
          </button>
        )}
      </div>
    </div>
  )
}
