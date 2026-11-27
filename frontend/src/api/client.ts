import { getAccessToken } from '@/lib/supabase'
import type {
  ApiErrorEnvelope,
  ConstraintType,
  CreateParcelInput,
  GlobalActivityEventOut,
  GlobalApprovalOut,
  InterventionOut,
  InventoryOut,
  OperationsSnapshot,
  ParcelOut,
  ParseConstraintOut,
  PlanVersionOut,
  ScenarioEvaluateOut,
  SettingsConfig,
  TaskDetailOut,
  TaskMetricsOut,
  TaskMode,
  TaskSummaryOut,
  UserProfile,
} from '@/types/api'

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'

export class ApiError extends Error {
  status: number
  code: string
  details?: Record<string, unknown>

  constructor(
    status: number,
    code: string,
    message: string,
    details?: Record<string, unknown>,
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const token = await getAccessToken()
  const headers = new Headers(options.headers)

  if (!headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json')
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  })

  if (!res.ok) {
    let code = 'http_error'
    let message = `Request failed (${res.status})`
    let details: Record<string, unknown> | undefined
    try {
      const json = (await res.json()) as Partial<ApiErrorEnvelope> & {
        detail?: string
      }
      if (json.error) {
        code = json.error.code || code
        message = json.error.message || message
        details = json.error.details
      } else if (typeof json.detail === 'string') {
        message = json.detail
      }
    } catch {
      // ignore non-json error bodies
    }
    throw new ApiError(res.status, code, message, details)
  }

  if (res.status === 204) {
    return undefined as T
  }

  return (await res.json()) as T
}

export const api = {
  health: () => apiFetch<{ status: string }>('/health'),

  me: () => apiFetch<UserProfile>('/me'),

  settings: () => apiFetch<SettingsConfig>('/settings'),

  getSnapshot: () => apiFetch<OperationsSnapshot>('/operations/snapshot'),

  getInventoryAvailability: (productId = 'CU-450') =>
    apiFetch<{
      product_id: string
      inventory: InventoryOut[]
      total_available: number
    }>(`/inventory/availability?product_id=${encodeURIComponent(productId)}`),

  listParcels: (params?: { mode?: string; status?: string; q?: string }) => {
    const sp = new URLSearchParams()
    if (params?.mode) sp.set('mode', params.mode)
    if (params?.status) sp.set('status', params.status)
    if (params?.q) sp.set('q', params.q)
    const qs = sp.toString()
    return apiFetch<{ simulated: boolean; parcels: ParcelOut[] }>(
      `/parcels${qs ? `?${qs}` : ''}`,
    )
  },

  getParcel: (parcelId: string) =>
    apiFetch<ParcelOut>(`/parcels/${encodeURIComponent(parcelId)}`),

  createParcel: async (
    input: CreateParcelInput,
  ): Promise<{ parcel: ParcelOut; fallback: boolean }> => {
    try {
      const parcel = await apiFetch<ParcelOut>('/parcels', {
        method: 'POST',
        body: JSON.stringify(input),
      })
      return { parcel, fallback: false }
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        // Graceful fallback if /api/v1/parcels is not yet mounted on backend
        const parcel: ParcelOut = {
          id: input.id,
          description: input.description ?? null,
          product_id: input.product_id ?? 'CU-450',
          quantity: input.quantity ?? 25,
          transport_mode: input.transport_mode,
          status: input.status ?? 'in_transit',
          origin_name: input.origin_name ?? 'Pune Hub',
          origin_lat: input.origin_lat ?? 18.5204,
          origin_lng: input.origin_lng ?? 73.8567,
          destination_name: input.destination_name ?? 'Bengaluru DC',
          destination_lat: input.destination_lat ?? 12.9716,
          destination_lng: input.destination_lng ?? 77.5946,
          current_location_name: input.current_location_name,
          position_lat: input.position_lat,
          position_lng: input.position_lng,
          vehicle_id: null,
          shipment_id: null,
          eta: input.eta ?? 'Day 2',
          simulated: true,
          updated_at: new Date().toISOString(),
        }
        return { parcel, fallback: true }
      }
      throw err
    }
  },

  listTasks: () => apiFetch<TaskSummaryOut[]>('/tasks'),

  createTask: (body: {
    title: string
    goal: string
    subject_shipment_id?: string | null
    mode: TaskMode
  }) =>
    apiFetch<TaskDetailOut>('/tasks', {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  getTask: (taskId: string) =>
    apiFetch<TaskDetailOut>(`/tasks/${encodeURIComponent(taskId)}`),

  getPlanVersion: (taskId: string, version: number) =>
    apiFetch<PlanVersionOut>(
      `/tasks/${encodeURIComponent(taskId)}/plans/${version}`,
    ),

  addConstraint: (
    taskId: string,
    body: {
      expected_revision: number
      type: ConstraintType
      params: Record<string, unknown>
      source?: 'human_direct' | 'human_message'
      source_text?: string | null
    },
  ) =>
    apiFetch<InterventionOut>(
      `/tasks/${encodeURIComponent(taskId)}/constraints`,
      {
        method: 'POST',
        body: JSON.stringify(body),
      },
    ),

  updateConstraint: (
    taskId: string,
    constraintId: string,
    body: { expected_revision: number; params: Record<string, unknown> },
  ) =>
    apiFetch<InterventionOut>(
      `/tasks/${encodeURIComponent(taskId)}/constraints/${encodeURIComponent(constraintId)}`,
      {
        method: 'PATCH',
        body: JSON.stringify(body),
      },
    ),

  removeConstraint: (
    taskId: string,
    constraintId: string,
    expectedRevision: number,
  ) =>
    apiFetch<InterventionOut>(
      `/tasks/${encodeURIComponent(taskId)}/constraints/${encodeURIComponent(constraintId)}?expected_revision=${expectedRevision}`,
      {
        method: 'DELETE',
      },
    ),

  parseConstraint: (taskId: string, text: string) =>
    apiFetch<ParseConstraintOut>(
      `/tasks/${encodeURIComponent(taskId)}/constraints/parse`,
      {
        method: 'POST',
        body: JSON.stringify({ text }),
      },
    ),

  sendMessage: (
    taskId: string,
    body: { expected_revision: number; text: string },
  ) =>
    apiFetch<{
      revision: number
      interpretation: 'applied' | 'clarification_needed'
    }>(`/tasks/${encodeURIComponent(taskId)}/messages`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  answerQuestion: (
    taskId: string,
    questionId: string,
    body: {
      expected_revision: number
      choice_id: string
      extra_constraints?: Array<{
        type: ConstraintType
        params: Record<string, unknown>
      }>
      note?: string
    },
  ) =>
    apiFetch<InterventionOut>(
      `/tasks/${encodeURIComponent(taskId)}/questions/${encodeURIComponent(questionId)}/answer`,
      {
        method: 'POST',
        body: JSON.stringify(body),
      },
    ),

  controlTask: (
    taskId: string,
    body: {
      expected_revision: number
      action: 'pause' | 'resume' | 'cancel' | 'retry'
    },
  ) =>
    apiFetch<{ status: string; revision: number; new_run_id: string | null }>(
      `/tasks/${encodeURIComponent(taskId)}/control`,
      {
        method: 'POST',
        body: JSON.stringify(body),
      },
    ),

  evaluateScenario: (
    taskId: string,
    body: {
      add: Array<{ type: ConstraintType; params: Record<string, unknown> }>
      remove_constraint_ids: string[]
    },
  ) =>
    apiFetch<ScenarioEvaluateOut>(
      `/tasks/${encodeURIComponent(taskId)}/scenarios/evaluate`,
      {
        method: 'POST',
        body: JSON.stringify(body),
      },
    ),

  selectPlanOption: (
    taskId: string,
    version: number,
    body: { expected_revision: number; option_id: string },
  ) =>
    apiFetch<{
      approval: GlobalApprovalOut
      status: string
    }>(`/tasks/${encodeURIComponent(taskId)}/plans/${version}/select`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  rejectPlanOption: (
    taskId: string,
    version: number,
    body: { expected_revision: number; option_id: string; reason: string },
  ) =>
    apiFetch<{ revision: number; new_run_id: string | null }>(
      `/tasks/${encodeURIComponent(taskId)}/plans/${version}/reject`,
      {
        method: 'POST',
        body: JSON.stringify(body),
      },
    ),

  listApprovals: (params?: { status?: string; task_id?: string }) => {
    const sp = new URLSearchParams()
    if (params?.status) sp.set('status', params.status)
    if (params?.task_id) sp.set('task_id', params.task_id)
    const qs = sp.toString()
    return apiFetch<{ approvals: GlobalApprovalOut[] }>(
      `/approvals${qs ? `?${qs}` : ''}`,
    )
  },

  decideApproval: (
    approvalId: string,
    body: { decision: 'approve' | 'reject'; reason: string | null },
  ) =>
    apiFetch<{
      approval_id?: string
      status: string
      decided_by?: string
      decided_at?: string
      executions?: Array<{ id: string; action_type: string; status: string }>
      task_status?: string
      new_run_id?: string
    }>(`/approvals/${encodeURIComponent(approvalId)}/decision`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  listActivity: (params?: {
    task_id?: string
    actor?: string
    type?: string
    limit?: number
  }) => {
    const sp = new URLSearchParams()
    if (params?.task_id) sp.set('task_id', params.task_id)
    if (params?.actor) sp.set('actor', params.actor)
    if (params?.type) sp.set('type', params.type)
    if (params?.limit) sp.set('limit', String(params.limit))
    const qs = sp.toString()
    return apiFetch<{ events: GlobalActivityEventOut[] }>(
      `/activity${qs ? `?${qs}` : ''}`,
    )
  },

  getTaskMetrics: (taskId: string) =>
    apiFetch<TaskMetricsOut>(`/tasks/${encodeURIComponent(taskId)}/metrics`),

  exportTask: (taskId: string) =>
    apiFetch<Record<string, unknown>>(
      `/tasks/${encodeURIComponent(taskId)}/export`,
    ),

  resetDemo: (scenario: 'S1' | 'S2' = 'S1') =>
    apiFetch<{ reset: boolean; scenario: string; day0: string }>(
      `/admin/reset-demo?scenario=${scenario}`,
      { method: 'POST' },
    ),
}
