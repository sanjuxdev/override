import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Check, FileSearch, SlidersHorizontal, X } from 'lucide-react'
import { toast } from 'sonner'
import { api, ApiError } from '@/api/client'
import { formatINR, formatNumber } from '@/lib/utils'
import { EmptyState, Skeleton } from '@/components/ui/States'
import { Modal } from '@/components/ui/Modal'
import { PlanHistory } from './PlanHistory'
import { EvidenceViewer } from './EvidenceViewer'
import { WhatIfDrawer } from './WhatIfDrawer'
import type { PlanRelaxation, PlanVersionOut, TaskDetailOut } from '@/types/api'

export function PlanComparison({
  task,
  readOnly = false,
}: {
  task: TaskDetailOut
  readOnly?: boolean
}) {
  const queryClient = useQueryClient()
  const latestVersion = task.current_plan?.version ?? task.plan_versions[0]?.version ?? 0
  const [selectedVersion, setSelectedVersion] = useState<number | null>(null)

  const [evidenceOpen, setEvidenceOpen] = useState(false)
  const [whatIfOpen, setWhatIfOpen] = useState(false)
  const [prefillRelaxation, setPrefillRelaxation] = useState<PlanRelaxation | null>(null)
  const [rejectOptionId, setRejectOptionId] = useState<string | null>(null)
  const [rejectReason, setRejectReason] = useState('')

  const effectiveVersion =
    selectedVersion !== null &&
    selectedVersion > 0 &&
    task.plan_versions.some((v) => v.version === selectedVersion)
      ? selectedVersion
      : latestVersion

  const versionQuery = useQuery({
    queryKey: ['task', task.id, 'plan', effectiveVersion],
    queryFn: () => api.getPlanVersion(task.id, effectiveVersion),
    enabled:
      effectiveVersion > 0 &&
      effectiveVersion !== task.current_plan?.version,
  })

  const activePlan: PlanVersionOut | null =
    effectiveVersion === task.current_plan?.version
      ? task.current_plan
      : (versionQuery.data ?? task.current_plan)

  const selectMutation = useMutation({
    mutationFn: (optionId: string) =>
      api.selectPlanOption(task.id, activePlan!.version, {
        expected_revision: task.revision,
        option_id: optionId,
      }),
    onSuccess: () => {
      toast.success('Option selected — approval required')
      void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
      void queryClient.invalidateQueries({ queryKey: ['approvals'] })
    },
    onError: (err) => {
      if (err instanceof ApiError && err.code === 'revision_conflict') {
        toast.error('The task changed. Review and try again.')
        void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
      } else {
        toast.error(err instanceof Error ? err.message : 'Could not select option')
      }
    },
  })

  const rejectMutation = useMutation({
    mutationFn: ({ optionId, reason }: { optionId: string; reason: string }) =>
      api.rejectPlanOption(task.id, activePlan!.version, {
        expected_revision: task.revision,
        option_id: optionId,
        reason,
      }),
    onSuccess: (res) => {
      toast.success(`Option rejected · replanning (rev ${res.revision})`)
      setRejectOptionId(null)
      setRejectReason('')
      void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
    },
    onError: (err) => {
      toast.error(err instanceof Error ? err.message : 'Could not reject option')
    },
  })

  if (!activePlan) {
    const completedCount = task.findings.length
    return (
      <div className="glass-panel rounded-2xl p-4">
        <EmptyState
          title="No plan yet"
          description={`No plan yet. The agent has finished ${completedCount} of 4 investigation steps.`}
        />
      </div>
    )
  }

  const isSuperseded = activePlan.status === 'superseded'
  const isTerminal =
    task.status === 'completed' ||
    task.status === 'cancelled' ||
    task.status === 'executing'
  const actionsDisabled = readOnly || isSuperseded || isTerminal || task.status === 'awaiting_approval'

  const options = activePlan.result?.options ?? []

  return (
    <div className="glass-panel flex flex-col overflow-hidden rounded-2xl">
      <PlanHistory
        versions={task.plan_versions}
        selectedVersion={activePlan.version}
        onSelectVersion={(v) => setSelectedVersion(v === latestVersion ? null : v)}
        plan={activePlan}
      />

      {versionQuery.isLoading ? (
        <div className="p-4 space-y-2">
          <Skeleton className="h-8 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      ) : (
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {options.length === 0 ? (
            <EmptyState
              title="No options in this plan"
              description="Waiting for the agent to publish plan options."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-xs">
                <thead>
                  <tr className="border-b border-[var(--border)]">
                    <th className="py-2 pr-3 text-left text-[11px] font-semibold uppercase tracking-[0.05em] text-[var(--muted-foreground)]">
                      Metric
                    </th>
                    {options.map((opt) => (
                      <th key={opt.option_id} className="min-w-[160px] py-2 px-3 text-right">
                        <div className="font-semibold text-[var(--foreground)]">
                          Option {opt.option_id}
                        </div>
                        <div className="text-[11px] font-normal text-[var(--muted-foreground)]">
                          {opt.label}
                        </div>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  <tr>
                    <td className="py-2 pr-3 font-medium text-[var(--muted-strong)]">
                      Transfer quantity
                    </td>
                    {options.map((opt) => {
                      const qty = opt.transfers.reduce((acc, t) => acc + t.quantity, 0)
                      return (
                        <td
                          key={opt.option_id}
                          className="py-2 px-3 text-right font-mono tabular-nums font-semibold"
                        >
                          {formatNumber(qty)} units
                        </td>
                      )
                    })}
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-medium text-[var(--muted-strong)]">
                      Transfer cost
                    </td>
                    {options.map((opt) => (
                      <td
                        key={opt.option_id}
                        className="py-2 px-3 text-right font-mono tabular-nums font-semibold"
                      >
                        {formatINR(opt.metrics.total_cost)}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-medium text-[var(--muted-strong)]">
                      Orders on time
                    </td>
                    {options.map((opt) => (
                      <td
                        key={opt.option_id}
                        className="py-2 px-3 text-right font-mono tabular-nums"
                      >
                        <span className="font-semibold text-[var(--ok)]">
                          {opt.metrics.orders_on_time}
                        </span>{' '}
                        <span className="text-[var(--muted-foreground)]">
                          ({opt.metrics.orders_late} late · {opt.metrics.units_late} u)
                        </span>
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-medium text-[var(--muted-strong)]">
                      Compliance
                    </td>
                    {options.map((opt) => (
                      <td key={opt.option_id} className="py-2 px-3 text-right">
                        {opt.compliant ? (
                          <span className="inline-flex items-center gap-1 rounded bg-[var(--ok-soft)] px-2 py-0.5 text-[11px] font-semibold text-[var(--ok)]">
                            <Check className="h-3 w-3" strokeWidth={1.75} />
                            <span>Compliant</span>
                          </span>
                        ) : (
                          <div className="inline-flex flex-col items-end gap-1">
                            <span className="inline-flex items-center gap-1 rounded bg-[var(--danger-soft)] px-2 py-0.5 text-[11px] font-semibold text-[var(--danger)]">
                              <X className="h-3 w-3" strokeWidth={1.75} />
                              <span>Violation</span>
                            </span>
                            {opt.violations.map((v, idx) => (
                              <span key={idx} className="text-[11px] text-[var(--danger)]">
                                {v.message}
                              </span>
                            ))}
                          </div>
                        )}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-medium text-[var(--muted-strong)]">
                      Stock remaining
                    </td>
                    {options.map((opt) => (
                      <td
                        key={opt.option_id}
                        className="py-2 px-3 text-right font-mono tabular-nums text-[11px] text-[var(--muted-strong)]"
                      >
                        {Object.entries(opt.metrics.available_after)
                          .map(([wh, val]) => `${wh}: ${val}`)
                          .join(' · ')}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-3 font-medium text-[var(--muted-strong)]">
                      Actions
                    </td>
                    {options.map((opt) => (
                      <td key={opt.option_id} className="py-2.5 px-3 text-right">
                        <div className="inline-flex items-center justify-end gap-1.5">
                          <button
                            type="button"
                            onClick={() => setEvidenceOpen(true)}
                            className="pressable inline-flex h-8 items-center gap-1 rounded-lg border border-[var(--border)] bg-white px-2 text-[11px] font-medium text-[var(--muted-strong)]"
                          >
                            <FileSearch className="h-3 w-3" strokeWidth={1.75} />
                            <span>Evidence</span>
                          </button>
                          {!actionsDisabled && (
                            <>
                              <button
                                type="button"
                                onClick={() => setRejectOptionId(opt.option_id)}
                                className="pressable h-8 rounded-lg border border-[var(--border)] bg-white px-2.5 text-[11px] font-medium text-[var(--danger)]"
                              >
                                Reject
                              </button>
                              <button
                                type="button"
                                disabled={!opt.compliant || selectMutation.isPending}
                                onClick={() => selectMutation.mutate(opt.option_id)}
                                className="pressable h-8 rounded-lg bg-[var(--foreground)] px-3 text-[11px] font-semibold text-white disabled:opacity-40"
                              >
                                Select
                              </button>
                            </>
                          )}
                        </div>
                      </td>
                    ))}
                  </tr>
                </tbody>
              </table>
            </div>
          )}

          {/* Relaxations */}
          {activePlan.result?.relaxations?.length > 0 && (
            <div className="space-y-1.5 rounded-xl border border-[var(--border)] bg-white/75 p-3">
              <div className="text-[11px] font-semibold uppercase tracking-[0.05em] text-[var(--muted-foreground)]">
                Relaxations
              </div>
              {activePlan.result.relaxations.map((rel, i) => (
                <div
                  key={i}
                  className="flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--foreground)]"
                >
                  <span>{rel.effect}</span>
                  <button
                    type="button"
                    onClick={() => {
                      setPrefillRelaxation(rel)
                      setWhatIfOpen(true)
                    }}
                    className="pressable inline-flex h-7 items-center gap-1 rounded-lg border border-[var(--border)] bg-white px-2.5 text-[11px] font-medium text-[var(--agent)]"
                  >
                    <SlidersHorizontal className="h-3 w-3" strokeWidth={1.75} />
                    <span>Try this</span>
                  </button>
                </div>
              ))}
            </div>
          )}

          {/* Agent / Template Explanation */}
          {activePlan.explanation && (
            <div className="rounded-xl border border-[var(--border)] bg-white/75 p-3 space-y-1">
              <div className="text-[11px] font-semibold uppercase tracking-[0.05em] text-[var(--muted-foreground)]">
                {activePlan.explanation_source === 'template'
                  ? 'Template explanation'
                  : "Agent's explanation"}
              </div>
              <p className="text-xs leading-relaxed text-[var(--foreground)]">
                {activePlan.explanation}
              </p>
            </div>
          )}
        </div>
      )}

      <EvidenceViewer
        open={evidenceOpen}
        onOpenChange={setEvidenceOpen}
        findings={task.findings}
        evidenceIds={activePlan.result?.evidence_activity_ids ?? []}
      />

      <WhatIfDrawer
        open={whatIfOpen}
        onOpenChange={setWhatIfOpen}
        task={task}
        prefillRelaxation={prefillRelaxation}
      />

      {/* Reject Reason Modal */}
      <Modal
        open={rejectOptionId !== null}
        onClose={() => setRejectOptionId(null)}
        title={`Reject Option ${rejectOptionId ?? ''}`}
        description="Provide a reason so the agent can replan around your preference."
        maxWidthClass="max-w-md"
      >
        <div className="space-y-3">
          <textarea
            rows={3}
            value={rejectReason}
            onChange={(e) => setRejectReason(e.target.value)}
            placeholder="e.g. Too many late orders for Apex Motors."
            className="w-full rounded-xl border border-[var(--border)] bg-white p-3 text-sm"
          />
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setRejectOptionId(null)}
              className="pressable h-9 rounded-lg border border-[var(--border)] bg-white px-3 text-xs font-medium"
            >
              Cancel
            </button>
            <button
              type="button"
              disabled={!rejectReason.trim() || rejectMutation.isPending}
              onClick={() =>
                rejectOptionId &&
                rejectMutation.mutate({
                  optionId: rejectOptionId,
                  reason: rejectReason.trim(),
                })
              }
              className="pressable h-9 rounded-lg bg-[var(--danger)] px-3.5 text-xs font-semibold text-white disabled:opacity-50"
            >
              {rejectMutation.isPending ? 'Rejecting...' : 'Reject & replan'}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
