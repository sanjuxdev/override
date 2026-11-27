import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft } from 'lucide-react'
import { api } from '@/api/client'
import { subscribeToTaskEvents } from '@/api/events'
import { cn } from '@/lib/utils'
import { useUiStore } from '@/store/uiStore'
import { ErrorState, Skeleton } from '@/components/ui/States'
import { TaskHeader } from '@/components/workspace/TaskHeader'
import { AgentStatusBar } from '@/components/workspace/AgentStatusBar'
import { InterventionController } from '@/components/workspace/InterventionController'
import { ConstraintEditor } from '@/components/workspace/ConstraintEditor'
import { SharedContextPanel } from '@/components/workspace/SharedContextPanel'
import { PlanComparison } from '@/components/workspace/PlanComparison'
import { CollaborationTimeline } from '@/components/workspace/CollaborationTimeline'
import { InstructionComposer } from '@/components/workspace/InstructionComposer'
import { ApprovalPanel } from '@/components/workspace/ApprovalPanel'
import type { TaskEventOut } from '@/types/api'

export function WorkspaceDetailPage() {
  const { taskId } = useParams<{ taskId: string }>()
  const queryClient = useQueryClient()
  const demoSession = useUiStore((s) => s.demoSession)

  const [events, setEvents] = useState<TaskEventOut[]>([])
  const [sseStatus, setSseStatus] = useState<
    'connecting' | 'open' | 'reconnecting' | 'closed'
  >('connecting')
  const [mobileTab, setMobileTab] = useState<
    'activity' | 'plan' | 'constraints' | 'map'
  >('activity')

  const taskQuery = useQuery({
    queryKey: ['task', taskId],
    queryFn: () => api.getTask(taskId!),
    enabled: Boolean(taskId),
  })

  const snapshotQuery = useQuery({
    queryKey: ['snapshot'],
    queryFn: () => api.getSnapshot(),
  })

  const parcelsQuery = useQuery({
    queryKey: ['parcels'],
    queryFn: () => api.listParcels(),
    retry: false,
  })

  const meQuery = useQuery({
    queryKey: ['me'],
    queryFn: () => api.me(),
    retry: false,
  })

  useEffect(() => {
    if (!taskId) return
    setEvents([])

    const unsubscribe = subscribeToTaskEvents({
      taskId,
      afterSeq: 0,
      onStatusChange: setSseStatus,
      onEvent: (ev) => {
        setEvents((prev) => {
          if (prev.some((e) => e.seq === ev.seq)) return prev
          return [...prev, ev].sort((a, b) => a.seq - b.seq)
        })

        // Per API_CONTRACTS.md section 6: refetch on non-activity/non-message events
        if (!ev.type.startsWith('activity.') && !ev.type.startsWith('message.')) {
          void queryClient.invalidateQueries({ queryKey: ['task', taskId] })
        }
        if (ev.type.startsWith('approval.')) {
          void queryClient.invalidateQueries({ queryKey: ['approvals'] })
        }
        if (ev.type === 'action.executed') {
          void queryClient.invalidateQueries({ queryKey: ['snapshot'] })
          void queryClient.invalidateQueries({ queryKey: ['parcels'] })
          void queryClient.invalidateQueries({ queryKey: ['approvals'] })
          void queryClient.invalidateQueries({ queryKey: ['activity'] })
        }
      },
    })

    return () => unsubscribe()
  }, [taskId, queryClient])

  if (taskQuery.isLoading) {
    return (
      <div className="space-y-4 p-4 md:p-6">
        <Skeleton className="h-16 w-full" />
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <Skeleton className="h-[520px] lg:col-span-3" />
          <Skeleton className="h-[520px] lg:col-span-5" />
          <Skeleton className="h-[520px] lg:col-span-4" />
        </div>
      </div>
    )
  }

  if (taskQuery.isError || !taskQuery.data) {
    return (
      <div className="p-6 space-y-4">
        <Link
          to="/workspace"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[var(--muted-strong)] hover:text-[var(--foreground)]"
        >
          <ArrowLeft className="h-3.5 w-3.5" strokeWidth={1.75} />
          <span>Back to tasks</span>
        </Link>
        <ErrorState
          message="Could not load workspace task. Retry."
          onRetry={() => void taskQuery.refetch()}
        />
      </div>
    )
  }

  const task = taskQuery.data
  const userRole = meQuery.data?.role ?? demoSession?.user.role ?? 'operations_manager'
  const isViewer = userRole === 'viewer'
  const isBaseline = task.mode === 'baseline' || task.mode === 'baseline_info'

  return (
    <div className="flex h-full flex-col gap-3 p-3 md:p-4 overflow-hidden">
      <div className="flex items-center justify-between gap-2">
        <Link
          to="/workspace"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[var(--muted-strong)] hover:text-[var(--foreground)]"
        >
          <ArrowLeft className="h-3.5 w-3.5" strokeWidth={1.75} />
          <span>All tasks</span>
        </Link>

        {/* Mobile Segmented Switcher */}
        <div className="flex items-center gap-1 rounded-xl border border-[var(--border)] bg-white/80 p-1 lg:hidden">
          {(['activity', 'plan', 'constraints', 'map'] as const).map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => setMobileTab(tab)}
              className={cn(
                'rounded-lg px-2.5 py-1 text-xs font-medium capitalize',
                mobileTab === tab
                  ? 'bg-[var(--foreground)] text-white'
                  : 'text-[var(--muted-strong)]',
              )}
            >
              {tab}
            </button>
          ))}
        </div>
      </div>

      {/* 1. TaskHeader */}
      <TaskHeader task={task} sseStatus={sseStatus} />

      {/* 11. ApprovalPanel banner & modal */}
      <ApprovalPanel task={task} isViewer={isViewer} />

      {/* 3-Column Workspace Grid (Desktop >= 1024px) */}
      <div className="grid min-h-0 flex-1 grid-cols-1 gap-3 lg:grid-cols-[280px_1fr_360px]">
        {/* Left Column: Constraints & InterventionController */}
        <div
          className={cn(
            'glass-panel min-h-0 flex-col gap-4 overflow-y-auto rounded-2xl p-4',
            mobileTab === 'constraints' ? 'flex' : 'hidden lg:flex',
          )}
        >
          {!isBaseline ? (
            <>
              <InterventionController task={task} readOnly={isViewer} />
              <ConstraintEditor
                task={task}
                snapshot={snapshotQuery.data}
                readOnly={isViewer}
              />
            </>
          ) : (
            <div className="text-xs text-[var(--muted-foreground)]">
              Constraints panel is disabled in {task.mode} mode.
            </div>
          )}
        </div>

        {/* Center Column: SharedContextPanel (top 52%) + PlanComparison (bottom 48%) */}
        <div
          className={cn(
            'min-h-0 flex-col gap-3 overflow-hidden',
            mobileTab === 'plan' || mobileTab === 'map' ? 'flex' : 'hidden lg:flex',
          )}
        >
          <div
            className={cn(
              'min-h-[240px] flex-1 overflow-hidden',
              mobileTab === 'plan' && 'hidden lg:block',
            )}
          >
            <SharedContextPanel
              snapshot={snapshotQuery.data}
              parcels={parcelsQuery.data?.parcels}
              isLoading={snapshotQuery.isLoading}
            />
          </div>
          <div
            className={cn(
              'min-h-[240px] flex-1 overflow-y-auto',
              mobileTab === 'map' && 'hidden lg:block',
            )}
          >
            <PlanComparison task={task} readOnly={isViewer} />
          </div>
        </div>

        {/* Right Column: AgentStatusBar + CollaborationTimeline + AgentActivityFeed + InstructionComposer */}
        <div
          className={cn(
            'glass-panel min-h-0 flex-col overflow-hidden rounded-2xl',
            mobileTab === 'activity' ? 'flex' : 'hidden lg:flex',
          )}
        >
          <div className="border-b border-[var(--border)] p-3">
            <AgentStatusBar task={task} />
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto p-3">
            <CollaborationTimeline task={task} events={events} readOnly={isViewer} />
          </div>
          <div className="border-t border-[var(--border)] bg-white/60 p-3">
            <InstructionComposer task={task} readOnly={isViewer} />
          </div>
        </div>
      </div>
    </div>
  )
}
