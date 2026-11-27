import { useEffect, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { api } from '@/api/client'
import { formatINR } from '@/lib/utils'
import { VaulDrawer } from '@/components/ui/VaulDrawer'
import type { PlanRelaxation, ScenarioEvaluateOut, TaskDetailOut } from '@/types/api'

export function WhatIfDrawer({
  open,
  onOpenChange,
  task,
  prefillRelaxation,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  task: TaskDetailOut
  prefillRelaxation: PlanRelaxation | null
}) {
  const queryClient = useQueryClient()
  const [maxCost, setMaxCost] = useState<number>(6000)
  const [evaluation, setEvaluation] = useState<ScenarioEvaluateOut | null>(null)

  useEffect(() => {
    if (prefillRelaxation?.required_value != null) {
      setMaxCost(prefillRelaxation.required_value)
    }
    setEvaluation(null)
  }, [prefillRelaxation, open])

  const evalMutation = useMutation({
    mutationFn: () =>
      api.evaluateScenario(task.id, {
        add: [
          {
            type: 'transport_budget',
            params: { max_cost: Number(maxCost), currency: 'INR' },
          },
        ],
        remove_constraint_ids: prefillRelaxation
          ? [prefillRelaxation.constraint_id]
          : [],
      }),
    onSuccess: (res) => {
      setEvaluation(res)
    },
    onError: (err) => {
      toast.error(err instanceof Error ? err.message : 'What-if evaluation failed')
    },
  })

  const applyMutation = useMutation({
    mutationFn: async () => {
      let rev = task.revision
      if (prefillRelaxation?.constraint_id) {
        const rm = await api.removeConstraint(
          task.id,
          prefillRelaxation.constraint_id,
          rev,
        )
        rev = rm.revision
      }
      const add = await api.addConstraint(task.id, {
        expected_revision: rev,
        type: 'transport_budget',
        params: { max_cost: Number(maxCost), currency: 'INR' },
        source: 'human_direct',
      })
      return add
    },
    onSuccess: (res) => {
      toast.success(`Constraints updated (rev ${res.revision})`)
      onOpenChange(false)
      void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
    },
    onError: (err) => {
      toast.error(err instanceof Error ? err.message : 'Failed to apply constraints')
    },
  })

  return (
    <VaulDrawer
      open={open}
      onOpenChange={onOpenChange}
      title="What-if Scenario"
      description="Test constraint changes without interrupting the active run."
    >
      <div className="space-y-4">
        <div className="rounded bg-[var(--warn-soft)] px-2.5 py-1 text-xs font-medium text-[var(--warn-ink)] inline-block">
          What-if: not applied
        </div>

        <label className="block space-y-1.5">
          <span className="text-xs font-medium text-[var(--muted-strong)]">
            Test Transport Budget (INR)
          </span>
          <input
            type="number"
            min={0}
            value={maxCost}
            onChange={(e) => setMaxCost(Number(e.target.value))}
            className="h-10 w-full rounded-xl border border-[var(--border)] bg-white px-3 font-mono text-sm"
          />
        </label>

        <button
          type="button"
          disabled={evalMutation.isPending}
          onClick={() => evalMutation.mutate()}
          className="pressable h-10 w-full rounded-xl bg-[var(--foreground)] text-xs font-semibold text-white disabled:opacity-50"
        >
          {evalMutation.isPending ? 'Evaluating...' : 'Evaluate scenario'}
        </button>

        {evaluation && (
          <div className="space-y-3 border-t border-[var(--border)] pt-4">
            <div className="text-xs font-semibold uppercase tracking-[0.05em] text-[var(--muted-foreground)]">
              Simulated Options ({evaluation.result.options.length})
            </div>
            {evaluation.result.options.map((opt) => (
              <div
                key={opt.option_id}
                className="rounded-xl border border-[var(--border)] bg-white/85 p-3 space-y-1.5 text-xs"
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[var(--foreground)]">
                    Option {opt.option_id}: {opt.label}
                  </span>
                  <span
                    className="rounded px-1.5 py-0.5 font-mono text-[10px] font-semibold"
                    style={{
                      backgroundColor: opt.compliant ? 'var(--ok-soft)' : 'var(--danger-soft)',
                      color: opt.compliant ? 'var(--ok)' : 'var(--danger)',
                    }}
                  >
                    {opt.compliant ? 'Compliant' : 'Non-compliant'}
                  </span>
                </div>
                <div className="flex items-center gap-4 font-mono tabular-nums text-[var(--muted-strong)]">
                  <span>Cost: {formatINR(opt.metrics.total_cost)}</span>
                  <span>On time: {opt.metrics.orders_on_time}</span>
                  <span>Late: {opt.metrics.orders_late}</span>
                </div>
              </div>
            ))}

            <button
              type="button"
              disabled={applyMutation.isPending}
              onClick={() => applyMutation.mutate()}
              className="pressable h-10 w-full rounded-xl bg-[var(--human-ink)] text-xs font-semibold text-white disabled:opacity-50"
            >
              {applyMutation.isPending ? 'Applying...' : 'Apply as constraints'}
            </button>
          </div>
        )}
      </div>
    </VaulDrawer>
  )
}
