import { useEffect, useRef, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { AnimatePresence, motion } from 'motion/react'
import { AlertCircle, Send, X } from 'lucide-react'
import { toast } from 'sonner'
import { api, ApiError } from '@/api/client'
import { formatConstraintSummary } from '@/lib/utils'
import { useUiStore } from '@/store/uiStore'
import type { ParseConstraintOut, TaskDetailOut } from '@/types/api'

export function InstructionComposer({
  task,
  readOnly = false,
}: {
  task: TaskDetailOut
  readOnly?: boolean
}) {
  const inputRef = useRef<HTMLInputElement | null>(null)
  const queryClient = useQueryClient()
  const reducedMotion = useUiStore((s) => s.reducedMotion)

  const [text, setText] = useState('')
  const [draftResult, setDraftResult] = useState<ParseConstraintOut | null>(null)
  const [sourceText, setSourceText] = useState('')

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'i') {
        e.preventDefault()
        inputRef.current?.focus()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  const isTerminal =
    task.status === 'completed' ||
    task.status === 'cancelled' ||
    task.status === 'executing'
  const isBaseline = task.mode === 'baseline' || task.mode === 'baseline_info'
  const inputDisabled =
    readOnly || isTerminal || (isBaseline && Boolean(task.active_run))

  const parseMutation = useMutation({
    mutationFn: (msg: string) => api.parseConstraint(task.id, msg),
    onSuccess: (res, msg) => {
      setDraftResult(res)
      setSourceText(msg)
    },
    onError: (err) => {
      toast.error(err instanceof Error ? err.message : 'Could not parse instruction')
    },
  })

  const applyDraftMutation = useMutation({
    mutationFn: async () => {
      if (!draftResult || draftResult.drafts.length === 0) return
      let currentRev = task.revision
      for (const draft of draftResult.drafts) {
        const res = await api.addConstraint(task.id, {
          expected_revision: currentRev,
          type: draft.type,
          params: draft.params,
          source: 'human_message',
          source_text: sourceText,
        })
        currentRev = res.revision
      }
      return currentRev
    },
    onSuccess: (rev) => {
      toast.success(`Instruction applied (rev ${rev ?? task.revision})`)
      setDraftResult(null)
      setText('')
      setSourceText('')
      void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
    },
    onError: (err) => {
      if (err instanceof ApiError && err.code === 'revision_conflict') {
        toast.info('Task revision changed — re-parsing instruction against current state.')
        void parseMutation.mutateAsync(sourceText)
        void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
      } else {
        toast.error(err instanceof Error ? err.message : 'Could not apply constraint')
      }
    },
  })

  const baselineMessageMutation = useMutation({
    mutationFn: (msg: string) =>
      api.sendMessage(task.id, {
        expected_revision: task.revision,
        text: msg,
      }),
    onSuccess: (res) => {
      setText('')
      if (res.interpretation === 'clarification_needed') {
        toast.info('Agent asked for clarification in timeline.')
      } else {
        toast.success(`Message applied (rev ${res.revision})`)
      }
      void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
    },
    onError: (err) => {
      toast.error(err instanceof Error ? err.message : 'Failed to send message')
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = text.trim()
    if (!trimmed || inputDisabled) return

    if (isBaseline) {
      baselineMessageMutation.mutate(trimmed)
    } else {
      parseMutation.mutate(trimmed)
    }
  }

  return (
    <div className="relative space-y-2">
      {/* Floating Glass DraftPreviewCard */}
      <AnimatePresence>
        {draftResult && !isBaseline && (
          <motion.div
            initial={reducedMotion ? { opacity: 0 } : { opacity: 0, y: 8, scale: 0.97 }}
            animate={reducedMotion ? { opacity: 1 } : { opacity: 1, y: 0, scale: 1 }}
            exit={reducedMotion ? { opacity: 0 } : { opacity: 0, y: 6, scale: 0.97 }}
            transition={
              reducedMotion
                ? { duration: 0.12 }
                : { type: 'spring', bounce: 0, duration: 0.35 }
            }
            className="glass-elevated rounded-xl p-3.5 space-y-2.5"
          >
            <div className="flex items-start justify-between gap-2">
              <div className="text-xs font-semibold text-[var(--human-ink)]">
                {draftResult.drafts.length > 0
                  ? 'Draft constraint (not applied yet)'
                  : 'Clarification needed'}
              </div>
              <button
                type="button"
                aria-label="Discard draft"
                onClick={() => setDraftResult(null)}
                className="text-[var(--muted-foreground)] hover:text-[var(--foreground)]"
              >
                <X className="h-3.5 w-3.5" strokeWidth={1.75} />
              </button>
            </div>

            {draftResult.drafts.length > 0 ? (
              <div className="space-y-1.5">
                {draftResult.drafts.map((d, idx) => (
                  <div
                    key={idx}
                    className="rounded-lg border border-[var(--border)] border-l-[3px] border-l-[var(--human)] bg-white/90 px-2.5 py-2 text-xs font-medium text-[var(--foreground)]"
                  >
                    {formatConstraintSummary(d)}
                  </div>
                ))}
              </div>
            ) : (
              <div className="space-y-1">
                {draftResult.ambiguities.map((amb, idx) => (
                  <div
                    key={idx}
                    className="flex items-start gap-1.5 rounded-lg bg-[var(--warn-soft)] px-2.5 py-1.5 text-xs text-[var(--warn-ink)]"
                  >
                    <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                    <span>{amb}</span>
                  </div>
                ))}
              </div>
            )}

            {draftResult.resolved_notes.length > 0 && (
              <div className="space-y-0.5 text-[11px] text-[var(--muted-strong)]">
                {draftResult.resolved_notes.map((n, i) => (
                  <div key={i}>• {n}</div>
                ))}
              </div>
            )}

            {draftResult.feasibility.length > 0 && (
              <div className="space-y-1">
                {draftResult.feasibility.map((f, i) => (
                  <div
                    key={i}
                    className="rounded-md px-2 py-1 font-mono text-[11px]"
                    style={{
                      backgroundColor: f.ok ? 'var(--ok-soft)' : 'var(--warn-soft)',
                      color: f.ok ? 'var(--ok)' : 'var(--warn-ink)',
                    }}
                  >
                    {f.message ??
                      `${f.requested ?? 0} requested; ${f.available ?? 0} available at ${f.warehouse_id ?? ''}`}
                  </div>
                ))}
              </div>
            )}

            <div className="flex flex-wrap items-center justify-end gap-2 pt-1">
              <button
                type="button"
                onClick={() => {
                  setText(sourceText)
                  setDraftResult(null)
                  inputRef.current?.focus()
                }}
                className="pressable h-8 rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs font-medium text-[var(--muted-strong)]"
              >
                Edit
              </button>
              <button
                type="button"
                onClick={() => setDraftResult(null)}
                className="pressable h-8 rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs font-medium text-[var(--muted-strong)]"
              >
                Discard
              </button>
              {draftResult.drafts.length > 0 && (
                <button
                  type="button"
                  disabled={applyDraftMutation.isPending}
                  onClick={() => applyDraftMutation.mutate()}
                  className="pressable h-8 rounded-lg bg-[var(--human-ink)] px-3 text-xs font-semibold text-white disabled:opacity-50"
                >
                  {applyDraftMutation.isPending
                    ? 'Applying...'
                    : task.active_run
                      ? 'Interrupt and apply'
                      : 'Apply'}
                </button>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Single-line Input */}
      <form onSubmit={handleSubmit} className="flex items-center gap-2">
        <label htmlFor="instruct-agent-input" className="sr-only">
          Instruct the agent
        </label>
        <input
          id="instruct-agent-input"
          ref={inputRef}
          type="text"
          value={text}
          onChange={(e) => setText(e.target.value)}
          disabled={inputDisabled}
          placeholder={
            isBaseline && task.active_run
              ? 'Agent is working (input disabled in baseline)...'
              : 'Instruct the agent (Ctrl/Cmd + I)...'
          }
          className="h-10 min-w-0 flex-1 rounded-xl border border-[var(--glass-border-strong)] bg-white/90 px-3 text-sm text-[var(--foreground)] placeholder:text-[var(--muted-foreground)] focus:border-[var(--human-ink)] focus:outline-none disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={
            inputDisabled ||
            !text.trim() ||
            parseMutation.isPending ||
            baselineMessageMutation.isPending
          }
          className="pressable inline-flex h-10 shrink-0 items-center gap-1.5 rounded-xl bg-[var(--foreground)] px-3.5 text-xs font-semibold text-white disabled:opacity-45"
        >
          <Send className="h-3.5 w-3.5" strokeWidth={1.75} />
          <span>{parseMutation.isPending ? 'Parsing...' : 'Send'}</span>
        </button>
      </form>
    </div>
  )
}
