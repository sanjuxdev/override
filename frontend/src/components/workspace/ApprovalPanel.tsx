import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { AlertTriangle, ShieldAlert } from 'lucide-react'
import { toast } from 'sonner'
import { api, ApiError } from '@/api/client'
import { formatINR } from '@/lib/utils'
import { Modal } from '@/components/ui/Modal'
import type { PendingApprovalOut, ProposedAction, TaskDetailOut } from '@/types/api'

function describeAction(a: ProposedAction): string {
  if (a.type === 'create_stock_transfer') {
    return `Transfer ${a.quantity ?? 0} units on lane ${a.lane_id ?? ''} (${formatINR(Number(a.cost ?? 0))}, ETA ${a.eta ?? '—'})`
  }
  if (a.type === 'allocate_order') {
    return `Allocate ${a.quantity ?? 0} units to ${a.order_id ?? ''}`
  }
  if (a.type === 'reschedule_order') {
    return `Reschedule ${a.order_id ?? ''} to ${a.promised_date ?? ''}`
  }
  return `${a.type}: ${JSON.stringify(a)}`
}

export function ApprovalPanel({
  task,
  isViewer = false,
}: {
  task: TaskDetailOut
  isViewer?: boolean
}) {
  const queryClient = useQueryClient()
  const [modalOpen, setModalOpen] = useState(false)
  const [rejectMode, setRejectMode] = useState(false)
  const [rejectReason, setRejectReason] = useState('')
  const [invalidatedMessage, setInvalidatedMessage] = useState<string | null>(null)

  const approval: PendingApprovalOut | null = task.pending_approval

  const decisionMutation = useMutation({
    mutationFn: (body: { decision: 'approve' | 'reject'; reason: string | null }) =>
      api.decideApproval(approval!.id, body),
    onSuccess: (res, vars) => {
      if (vars.decision === 'approve') {
        toast.success(`Approved & executed (${res.executions?.length ?? 0} actions)`)
      } else {
        toast.info('Approval rejected — agent replanning')
      }
      setModalOpen(false)
      setRejectMode(false)
      setRejectReason('')
      void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
      void queryClient.invalidateQueries({ queryKey: ['approvals'] })
      void queryClient.invalidateQueries({ queryKey: ['snapshot'] })
    },
    onError: (err) => {
      if (
        err instanceof ApiError &&
        (err.code === 'approval_not_pending' ||
          err.code === 'approval_payload_mismatch')
      ) {
        setInvalidatedMessage(
          'This approval is no longer valid because the task changed',
        )
        void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
      } else {
        toast.error(err instanceof Error ? err.message : 'Decision failed')
      }
    },
  })

  if (!approval) return null

  return (
    <>
      <div
        role="region"
        aria-live="assertive"
        className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[var(--human)]/45 bg-[var(--human-soft)]/70 px-4 py-3"
      >
        <div className="flex items-center gap-2.5">
          <ShieldAlert className="h-5 w-5 text-[var(--human-ink)]" strokeWidth={1.75} />
          <div>
            <div className="text-xs font-semibold text-[var(--human-ink)]">
              Approval required for Option {approval.option_id}
            </div>
            <div className="font-mono text-[11px] text-[var(--muted-strong)]">
              {approval.proposed_actions.length} proposed actions · {approval.payload_hash.slice(0, 18)}…
            </div>
          </div>
        </div>
        <button
          type="button"
          onClick={() => {
            setInvalidatedMessage(null)
            setRejectMode(false)
            setModalOpen(true)
          }}
          className="pressable h-9 rounded-xl bg-[var(--human-ink)] px-3.5 text-xs font-semibold text-white"
        >
          Review &amp; decide
        </button>
      </div>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Approve these actions?"
        description="These actions change simulated operational records."
        disableBackdropDismiss={true}
      >
        {invalidatedMessage ? (
          <div className="space-y-4">
            <div className="flex items-center gap-2 rounded-xl border border-[var(--danger)]/35 bg-[var(--danger-soft)] p-3 text-sm font-medium text-[var(--danger)]">
              <AlertTriangle className="h-4 w-4 shrink-0" strokeWidth={1.75} />
              <span>{invalidatedMessage}</span>
            </div>
            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="pressable h-10 rounded-xl bg-[var(--foreground)] px-4 text-xs font-semibold text-white"
              >
                Close
              </button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {/* Proposed Actions */}
            <div className="space-y-1.5">
              <div className="text-xs font-semibold uppercase tracking-[0.05em] text-[var(--muted-foreground)]">
                Proposed actions
              </div>
              <ul className="space-y-1.5">
                {approval.proposed_actions.map((a, i) => (
                  <li
                    key={i}
                    className="rounded-lg border border-[var(--border)] bg-white/80 px-3 py-2 font-mono text-xs text-[var(--foreground)]"
                  >
                    {describeAction(a)}
                  </li>
                ))}
              </ul>
            </div>

            {/* Expected State Change */}
            {approval.expected_state_change?.inventory &&
              approval.expected_state_change.inventory.length > 0 && (
                <div className="space-y-1.5">
                  <div className="text-xs font-semibold uppercase tracking-[0.05em] text-[var(--muted-foreground)]">
                    Inventory before &amp; after
                  </div>
                  <div className="overflow-hidden rounded-xl border border-[var(--border)] bg-white/80">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="border-b border-[var(--border)] text-[var(--muted-foreground)]">
                          <th className="px-3 py-2 text-left">Warehouse</th>
                          <th className="px-3 py-2 text-right">Before</th>
                          <th className="px-3 py-2 text-right">After</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--border)] font-mono tabular-nums">
                        {approval.expected_state_change.inventory.map((inv) => (
                          <tr key={inv.warehouse_id}>
                            <td className="px-3 py-2 font-semibold">{inv.warehouse_id}</td>
                            <td className="px-3 py-2 text-right">{inv.available_before}</td>
                            <td className="px-3 py-2 text-right font-semibold text-[var(--ok)]">
                              {inv.available_after}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

            {/* Payload Hash */}
            <div className="flex items-center justify-between rounded-lg bg-black/5 px-3 py-2 text-xs">
              <span className="text-[var(--muted-strong)]">Verification hash</span>
              <span className="font-mono text-[11px] text-[var(--foreground)]">
                {approval.payload_hash}
              </span>
            </div>

            {rejectMode && (
              <div className="space-y-2">
                <label className="block text-xs font-medium text-[var(--foreground)]">
                  Rejection reason
                </label>
                <textarea
                  rows={2}
                  value={rejectReason}
                  onChange={(e) => setRejectReason(e.target.value)}
                  placeholder="State why these actions should not be executed..."
                  className="w-full rounded-xl border border-[var(--border)] bg-white p-2.5 text-xs"
                />
              </div>
            )}

            <div className="flex flex-wrap items-center justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="pressable h-10 rounded-xl border border-[var(--border)] bg-white px-4 text-xs font-medium text-[var(--muted-strong)]"
              >
                Back
              </button>
              {!isViewer && !rejectMode && (
                <>
                  <button
                    type="button"
                    onClick={() => setRejectMode(true)}
                    className="pressable h-10 rounded-xl border border-[var(--danger)]/35 bg-[var(--danger-soft)] px-4 text-xs font-semibold text-[var(--danger)]"
                  >
                    Reject
                  </button>
                  <button
                    type="button"
                    disabled={decisionMutation.isPending}
                    onClick={() =>
                      decisionMutation.mutate({ decision: 'approve', reason: null })
                    }
                    className="pressable h-10 rounded-xl bg-[var(--human-ink)] px-4 text-xs font-semibold text-white disabled:opacity-50"
                  >
                    {decisionMutation.isPending
                      ? 'Executing...'
                      : 'Approve and execute'}
                  </button>
                </>
              )}
              {!isViewer && rejectMode && (
                <button
                  type="button"
                  disabled={!rejectReason.trim() || decisionMutation.isPending}
                  onClick={() =>
                    decisionMutation.mutate({
                      decision: 'reject',
                      reason: rejectReason.trim(),
                    })
                  }
                  className="pressable h-10 rounded-xl bg-[var(--danger)] px-4 text-xs font-semibold text-white disabled:opacity-50"
                >
                  Confirm reject
                </button>
              )}
            </div>
          </div>
        )}
      </Modal>
    </>
  )
}
