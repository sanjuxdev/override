import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  PauseCircle,
  ShieldAlert,
  XCircle,
} from 'lucide-react'
import { TASK_STATUS_META, cn } from '@/lib/utils'
import type { TaskStatus } from '@/types/api'

export function TaskStatusBadge({
  status,
  className,
}: {
  status: TaskStatus
  className?: string
}) {
  const meta = TASK_STATUS_META[status] ?? TASK_STATUS_META.active

  const Icon =
    status === 'active' || status === 'executing'
      ? Activity
      : status === 'awaiting_human'
        ? Clock
        : status === 'awaiting_approval'
          ? ShieldAlert
          : status === 'paused'
            ? PauseCircle
            : status === 'completed'
              ? CheckCircle2
              : status === 'cancelled'
                ? XCircle
                : AlertTriangle

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium whitespace-nowrap',
        className,
      )}
      style={{
        backgroundColor: meta.bg,
        color: meta.color,
      }}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" strokeWidth={1.75} />
      <span>{meta.label}</span>
    </span>
  )
}
