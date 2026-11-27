import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CheckCircle2, ShieldAlert } from 'lucide-react'
import { toast } from 'sonner'
import { api, ApiError } from '@/api/client'
import { cn, formatRelativeTime } from '@/lib/utils'
import { useUiStore } from '@/store/uiStore'
import { GlassPanel } from '@/components/ui/GlassPanel'
import { EmptyState, ErrorState, Skeleton } from '@/components/ui/States'
import { VaulDrawer } from '@/components/ui/VaulDrawer'
import type { GlobalApprovalOut } from '@/types/api'

export function ApprovalsPage() {
  const queryClient = useQueryClient()
  const demoSession = useUiStore((s) => s.demoSession)
  const [statusFilter, setStatusFilter] = useState<'pending' | 'approved' | 'rejected'>(
    'pending',
  )
  const [selected, setSelected] = useState<GlobalApprovalOut | null>(null)
  const [rejectReason, setRejectReason] = useState('')

  const meQuery = useQuery({
    queryKey: ['me'],
    queryFn: () => api.me(),
    retry: false,
  })
  const userRole = meQuery.data?.role ?? demoSession?.user.role ?? 'operations_manager'
  const isViewer = userRole === 'viewer'

  const approvalsQuery = useQuery({
    queryKey: ['approvals', statusFilter],
    queryFn: () => api.listApprovals({ status: statusFilter }),
  })

  const decisionMutation = useMutation({
    mutationFn: ({
      id,
      decision,
      reason,
    }: {
      id: string
      decision: 'approve' | 'reject'
      reason: string | null
    }) => api.decideApproval(id, { decision, reason }),
    onSuccess: (_, vars) => {
      toast.success(
        vars.decision === 'approve'
          ? 'Approval executed'
          : 'Approval rejected — agent replanning',
      )
      setSelected(null)
      setRejectReason('')
      void queryClient.invalidateQueries({ queryKey: ['approvals'] })
      void queryClient.invalidateQueries({ queryKey: ['snapshot'] })
    },
    onError: (err) => {
      if (
        err instanceof ApiError &&
        (err.code === 'approval_not_pending' ||
          err.code === 'approval_payload_mismatch')
      ) {
        toast.error('This approval is no longer valid because the task changed.')
        setSelected(null)
        void queryClient.invalidateQueries({ queryKey: ['approvals'] })
      } else {
        toast.error(err instanceof Error ? err.message : 'Decision failed')
      }
    },
  })

  const approvals = approvalsQuery.data?.approvals ?? []

  return (
    <div className="mx-auto max-w-[1280px] space-y-5 p-4 md:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-[20px] font-semibold tracking-[-0.015em] text-[var(--foreground)]">
            Approvals &amp; Decisions
          </h1>
          <p className="mt-0.5 text-sm text-[var(--muted-foreground)]">
            Governance queue for plan executions, payload verification hashes, and audit sign-off.
          </p>
        </div>

        <div className="flex rounded-xl border border-[var(--border)] bg-white/80 p-1">
          {(['pending', 'approved', 'rejected'] as const).map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => setStatusFilter(tab)}
              className={cn(
                'rounded-lg px-3 py-1.5 text-xs font-medium capitalize',
                statusFilter === tab
                  ? 'bg-[var(--foreground)] text-white'
                  : 'text-[var(--muted-strong)]',
              )}
            >
              {tab}
            </button>
          ))}
        </div>
      </div>

      <GlassPanel className="overflow-hidden">
        {approvalsQuery.isLoading ? (
          <div className="p-4 space-y-2">
            <Skeleton className="h-14 w-full" />
            <Skeleton className="h-14 w-full" />
          </div>
        ) : approvalsQuery.isError ? (
          <div className="p-4">
            <ErrorState
              message="Could not load approvals queue."
              onRetry={() => void approvalsQuery.refetch()}
            />
          </div>
        ) : approvals.length === 0 ? (
          <div className="p-4">
            <EmptyState
              title={`No ${statusFilter} approvals`}
              description="No approvals match this filter. Select an option in a workspace task to create one."
            />
          </div>
        ) : (
          <div className="divide-y divide-[var(--border)]">
            {approvals.map((ap) => (
              <div
                key={ap.id}
                onClick={() => setSelected(ap)}
                className="flex cursor-pointer flex-wrap items-center justify-between gap-3 px-4 py-3.5 hover:bg-white/60"
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex items-center gap-2">
                    {ap.status === 'pending' ? (
                      <ShieldAlert
                        className="h-4 w-4 text-[var(--human-ink)]"
                        strokeWidth={1.75}
                      />
                    ) : (
                      <CheckCircle2
                        className="h-4 w-4 text-[var(--ok)]"
                        strokeWidth={1.75}
                      />
                    )}
                    <span className="font-semibold text-sm text-[var(--foreground)]">
                      {ap.task_title}
                    </span>
                    <span className="rounded bg-black/5 px-1.5 py-0.5 font-mono text-[11px]">
                      Option {ap.option_id} · v{ap.plan_version}
                    </span>
                  </div>
                  <div className="font-mono text-[11px] text-[var(--muted-foreground)]">
                    {ap.proposed_actions.length} actions · {ap.payload_hash.slice(0, 20)}… ·{' '}
                    {formatRelativeTime(ap.created_at)}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Link
                    to={`/workspace/${ap.task_id}`}
                    onClick={(e) => e.stopPropagation()}
                    className="rounded-lg border border-[var(--border)] bg-white px-2.5 py-1.5 text-xs font-medium text-[var(--foreground)]"
                  >
                    Open Task
                  </Link>
                  <button
                    type="button"
                    className="pressable rounded-lg bg-[var(--foreground)] px-3 py-1.5 text-xs font-medium text-white"
                  >
                    Inspect
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </GlassPanel>

      <VaulDrawer
        open={selected !== null}
        onOpenChange={(o) => !o && setSelected(null)}
        title={selected ? `Approval · ${selected.task_title}` : 'Approval Detail'}
        description={
          selected
            ? `Option ${selected.option_id} · Plan v${selected.plan_version} · rev ${selected.task_revision}`
            : undefined
        }
      >
        {selected && (
          <div className="space-y-4">
            <div className="rounded-lg bg-black/5 px-3 py-2 font-mono text-[11px] break-all">
              {selected.payload_hash}
            </div>

            <div className="space-y-2">
              <div className="text-xs font-semibold uppercase tracking-[0.05em] text-[var(--muted-foreground)]">
                Proposed Actions ({selected.proposed_actions.length})
              </div>
              <pre className="overflow-x-auto rounded-xl border border-[var(--border)] bg-white/80 p-3 font-mono text-[11px]">
                {JSON.stringify(selected.proposed_actions, null, 2)}
              </pre>
            </div>

            {selected.status === 'pending' && (
              <div className="space-y-3 border-t border-[var(--border)] pt-4">
                {isViewer ? (
                  <div className="rounded-xl border border-[var(--border)] bg-black/5 px-3 py-2 text-xs text-[var(--muted-strong)]">
                    Viewer role: approving or rejecting actions requires{' '}
                    <span className="font-mono">operations_manager</span> permission.
                  </div>
                ) : (
                  <>
                    <textarea
                      rows={2}
                      value={rejectReason}
                      onChange={(e) => setRejectReason(e.target.value)}
                      placeholder="Optional reason (required if rejecting)..."
                      className="w-full rounded-xl border border-[var(--border)] bg-white p-2.5 text-xs"
                    />
                    <div className="flex items-center justify-end gap-2">
                      <button
                        type="button"
                        disabled={!rejectReason.trim() || decisionMutation.isPending}
                        onClick={() =>
                          decisionMutation.mutate({
                            id: selected.id,
                            decision: 'reject',
                            reason: rejectReason.trim(),
                          })
                        }
                        className="pressable h-9 rounded-lg border border-[var(--danger)]/35 bg-[var(--danger-soft)] px-3 text-xs font-semibold text-[var(--danger)] disabled:opacity-45"
                      >
                        Reject
                      </button>
                      <button
                        type="button"
                        disabled={decisionMutation.isPending}
                        onClick={() =>
                          decisionMutation.mutate({
                            id: selected.id,
                            decision: 'approve',
                            reason: null,
                          })
                        }
                        className="pressable h-9 rounded-lg bg-[var(--human-ink)] px-4 text-xs font-semibold text-white disabled:opacity-50"
                      >
                        {decisionMutation.isPending ? 'Executing...' : 'Approve and execute'}
                      </button>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>
        )}
      </VaulDrawer>
    </div>
  )
}
