import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { HelpCircle } from 'lucide-react'
import { toast } from 'sonner'
import { api, ApiError } from '@/api/client'
import type { OpenQuestionOut } from '@/types/api'

export function AgentQuestionCard({
  taskId,
  revision,
  question,
  readOnly = false,
}: {
  taskId: string
  revision: number
  question: OpenQuestionOut
  readOnly?: boolean
}) {
  const queryClient = useQueryClient()
  const [selectedChoiceId, setSelectedChoiceId] = useState<string>(
    question.choices[0]?.id ?? '',
  )
  const [budget, setBudget] = useState<string>('')
  const [note, setNote] = useState<string>('')

  const answerMutation = useMutation({
    mutationFn: () =>
      api.answerQuestion(taskId, question.id, {
        expected_revision: revision,
        choice_id: selectedChoiceId,
        extra_constraints:
          budget.trim() && !Number.isNaN(Number(budget))
            ? [
                {
                  type: 'transport_budget',
                  params: { max_cost: Number(budget), currency: 'INR' },
                },
              ]
            : undefined,
        note: note.trim() || undefined,
      }),
    onSuccess: (res) => {
      toast.success(`Answer submitted (rev ${res.revision})`)
      void queryClient.invalidateQueries({ queryKey: ['task', taskId] })
    },
    onError: (err) => {
      if (err instanceof ApiError && err.code === 'revision_conflict') {
        toast.error('The task changed. Review and try again.')
        void queryClient.invalidateQueries({ queryKey: ['task', taskId] })
      } else {
        toast.error(err instanceof Error ? err.message : 'Failed to submit answer')
      }
    },
  })

  return (
    <div
      role="region"
      aria-live="assertive"
      className="rounded-xl border border-[var(--warn)]/45 bg-[var(--warn-soft)]/55 p-3.5 space-y-3"
    >
      <div className="flex items-start gap-2">
        <HelpCircle
          className="mt-0.5 h-4 w-4 shrink-0 text-[var(--warn-ink)]"
          strokeWidth={1.75}
        />
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-[0.05em] text-[var(--warn-ink)]">
            Agent question · decision needed
          </div>
          <p className="mt-1 text-sm font-medium text-[var(--foreground)]">
            {question.prompt}
          </p>
        </div>
      </div>

      <div className="space-y-1.5">
        {question.choices.map((choice) => (
          <label
            key={choice.id}
            className="flex cursor-pointer items-start gap-2.5 rounded-lg border border-[var(--border)] bg-white/90 p-2.5 text-xs hover:border-[var(--warn)]"
          >
            <input
              type="radio"
              name={`q-${question.id}`}
              checked={selectedChoiceId === choice.id}
              onChange={() => setSelectedChoiceId(choice.id)}
              disabled={readOnly}
              className="mt-0.5 accent-[var(--human-ink)]"
            />
            <div className="min-w-0 flex-1">
              <div className="font-medium text-[var(--foreground)]">{choice.label}</div>
              {choice.facts && choice.facts.length > 0 && (
                <div className="mt-1 space-y-0.5 font-mono text-[11px] text-[var(--muted-strong)]">
                  {choice.facts.map((f, i) => (
                    <div key={i}>{f}</div>
                  ))}
                </div>
              )}
            </div>
          </label>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        <input
          type="number"
          min={0}
          value={budget}
          onChange={(e) => setBudget(e.target.value)}
          disabled={readOnly}
          placeholder="Optional max budget (INR)"
          className="h-9 rounded-lg border border-[var(--border)] bg-white px-2.5 font-mono text-xs"
        />
        <input
          type="text"
          value={note}
          onChange={(e) => setNote(e.target.value)}
          disabled={readOnly}
          placeholder="Optional operator note"
          className="h-9 rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs"
        />
      </div>

      {!readOnly && (
        <div className="flex justify-end">
          <button
            type="button"
            disabled={!selectedChoiceId || answerMutation.isPending}
            onClick={() => answerMutation.mutate()}
            className="pressable h-9 rounded-lg bg-[var(--human-ink)] px-4 text-xs font-semibold text-white disabled:opacity-50"
          >
            {answerMutation.isPending ? 'Submitting...' : 'Answer'}
          </button>
        </div>
      )}
    </div>
  )
}
