import type { ReactNode } from 'react'
import { AlertCircle, Inbox, RefreshCw } from 'lucide-react'
import { cn } from '@/lib/utils'

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn('skeleton-block rounded-lg', className)} aria-hidden="true" />
}

export function EmptyState({
  title,
  description,
  action,
  className,
}: {
  title: string
  description: string
  action?: ReactNode
  className?: string
}) {
  return (
    <div
      className={cn(
        'flex flex-col items-start gap-2 rounded-xl border border-[var(--border)] bg-white/50 p-4 text-left',
        className,
      )}
    >
      <div className="flex items-center gap-2 text-sm font-medium text-[var(--foreground)]">
        <Inbox className="h-4 w-4 text-[var(--muted-foreground)]" strokeWidth={1.75} />
        <span>{title}</span>
      </div>
      <p className="text-sm leading-relaxed text-[var(--muted-foreground)]">{description}</p>
      {action && <div className="pt-1">{action}</div>}
    </div>
  )
}

export function ErrorState({
  message,
  onRetry,
  className,
}: {
  message: string
  onRetry?: () => void
  className?: string
}) {
  return (
    <div
      role="alert"
      className={cn(
        'flex flex-col items-start gap-2 rounded-xl border border-[var(--danger)]/25 bg-[var(--danger-soft)] p-4 text-left',
        className,
      )}
    >
      <div className="flex items-center gap-2 text-sm font-semibold text-[var(--danger)]">
        <AlertCircle className="h-4 w-4 shrink-0" strokeWidth={1.75} />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="pressable inline-flex h-8 items-center gap-1.5 rounded-lg border border-[var(--danger)]/30 bg-white px-3 text-xs font-medium text-[var(--danger)] hover:bg-white/90"
        >
          <RefreshCw className="h-3.5 w-3.5" strokeWidth={1.75} />
          <span>Retry</span>
        </button>
      )}
    </div>
  )
}
