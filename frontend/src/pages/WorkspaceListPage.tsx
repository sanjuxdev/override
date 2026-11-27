import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Plus } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import { formatRelativeTime } from '@/lib/utils'
import { GlassPanel } from '@/components/ui/GlassPanel'
import { TaskStatusBadge } from '@/components/ui/StatusBadge'
import { EmptyState, ErrorState, Skeleton } from '@/components/ui/States'
import { VaulDrawer } from '@/components/ui/VaulDrawer'
import type { TaskMode } from '@/types/api'

export function WorkspaceListPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [drawerOpen, setDrawerOpen] = useState(false)

  const [title, setTitle] = useState('SHP-1001 delay')
  const [goal, setGoal] = useState(
    'Investigate the delay of SHP-1001 and recommend how to fulfil the affected orders.',
  )
  const [shipmentId, setShipmentId] = useState('SHP-1001')
  const [mode, setMode] = useState<TaskMode>('collaborative')

  const tasksQuery = useQuery({
    queryKey: ['tasks'],
    queryFn: () => api.listTasks(),
  })

  const createMutation = useMutation({
    mutationFn: () =>
      api.createTask({
        title: title.trim(),
        goal: goal.trim(),
        subject_shipment_id: shipmentId.trim() || null,
        mode,
      }),
    onSuccess: (task) => {
      toast.success('Task created — agent investigating')
      setDrawerOpen(false)
      void queryClient.invalidateQueries({ queryKey: ['tasks'] })
      navigate(`/workspace/${task.id}`)
    },
    onError: (err) => {
      toast.error(err instanceof Error ? err.message : 'Failed to create task')
    },
  })

  const tasks = tasksQuery.data ?? []

  return (
    <div className="mx-auto max-w-[1280px] space-y-5 p-4 md:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-[20px] font-semibold tracking-[-0.015em] text-[var(--foreground)]">
            Human-Agent Workspace
          </h1>
          <p className="mt-0.5 text-sm text-[var(--muted-foreground)]">
            Persistent operational tasks with live agent runs, constraints, and plan approvals.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setDrawerOpen(true)}
          className="pressable inline-flex h-10 items-center gap-2 rounded-xl bg-[var(--foreground)] px-4 text-xs font-semibold text-white"
        >
          <Plus className="h-4 w-4" strokeWidth={1.75} />
          <span>Create task</span>
        </button>
      </div>

      <GlassPanel className="overflow-hidden">
        {tasksQuery.isLoading ? (
          <div className="p-4 space-y-2">
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
          </div>
        ) : tasksQuery.isError ? (
          <div className="p-4">
            <ErrorState
              message="Could not load tasks."
              onRetry={() => void tasksQuery.refetch()}
            />
          </div>
        ) : tasks.length === 0 ? (
          <div className="p-4">
            <EmptyState
              title="No tasks"
              description="No tasks. Create one for a delayed shipment."
              action={
                <button
                  type="button"
                  onClick={() => setDrawerOpen(true)}
                  className="pressable h-9 rounded-lg bg-[var(--foreground)] px-3 text-xs font-medium text-white"
                >
                  Create task
                </button>
              }
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[var(--border)] text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
                  <th className="px-4 py-3">Task</th>
                  <th className="px-4 py-3">Shipment</th>
                  <th className="px-4 py-3">Mode</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Revision</th>
                  <th className="px-4 py-3 text-right">Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {tasks.map((t) => (
                  <tr key={t.id} className="hover:bg-white/60">
                    <td className="px-4 py-3">
                      <Link
                        to={`/workspace/${t.id}`}
                        className="font-semibold text-[var(--foreground)] hover:text-[var(--agent)]"
                      >
                        {t.title}
                      </Link>
                      <div className="max-w-md truncate text-xs text-[var(--muted-foreground)]">
                        {t.goal}
                      </div>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-[var(--muted-strong)]">
                      {t.subject_shipment_id ?? '—'}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-[var(--muted-strong)]">
                      {t.mode}
                    </td>
                    <td className="px-4 py-3">
                      <TaskStatusBadge status={t.status} />
                    </td>
                    <td className="px-4 py-3 text-right font-mono tabular-nums text-xs">
                      rev {t.revision}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-xs text-[var(--muted-foreground)]">
                      {formatRelativeTime(t.updated_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </GlassPanel>

      <VaulDrawer
        open={drawerOpen}
        onOpenChange={setDrawerOpen}
        title="Create Collaboration Task"
        description="Start a persistent task and launch the agent investigation."
      >
        <form
          onSubmit={(e) => {
            e.preventDefault()
            createMutation.mutate()
          }}
          className="space-y-4"
        >
          <label className="block space-y-1.5">
            <span className="text-xs font-medium text-[var(--muted-strong)]">Title</span>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="h-10 w-full rounded-xl border border-[var(--border)] bg-white px-3 text-sm"
            />
          </label>
          <label className="block space-y-1.5">
            <span className="text-xs font-medium text-[var(--muted-strong)]">Goal</span>
            <textarea
              rows={3}
              required
              value={goal}
              onChange={(e) => setGoal(e.target.value)}
              className="w-full rounded-xl border border-[var(--border)] bg-white p-3 text-sm"
            />
          </label>
          <label className="block space-y-1.5">
            <span className="text-xs font-medium text-[var(--muted-strong)]">
              Subject Shipment ID
            </span>
            <input
              type="text"
              value={shipmentId}
              onChange={(e) => setShipmentId(e.target.value)}
              className="h-10 w-full rounded-xl border border-[var(--border)] bg-white px-3 font-mono text-sm"
            />
          </label>
          <label className="block space-y-1.5">
            <span className="text-xs font-medium text-[var(--muted-strong)]">Mode</span>
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value as TaskMode)}
              className="h-10 w-full rounded-xl border border-[var(--border)] bg-white px-3 text-sm"
            >
              <option value="collaborative">collaborative (full steering)</option>
              <option value="baseline">baseline (prompt-and-wait)</option>
              <option value="baseline_info">baseline_info (read-only timeline)</option>
            </select>
          </label>
          <button
            type="submit"
            disabled={createMutation.isPending}
            className="pressable h-10 w-full rounded-xl bg-[var(--foreground)] text-xs font-semibold text-white disabled:opacity-50"
          >
            {createMutation.isPending ? 'Creating...' : 'Create & start agent'}
          </button>
        </form>
      </VaulDrawer>
    </div>
  )
}
