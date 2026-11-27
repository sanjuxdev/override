export type UserRole = 'operations_manager' | 'viewer'

export interface UserProfile {
  id: string
  email: string
  role: UserRole
  display_name?: string | null
}

export interface SettingsConfig {
  simulated_data: boolean
  agent_mode: 'llm' | 'scripted'
  allow_scripted_agent: boolean
  stale_inventory_hours: number
  llm_configured: boolean
}

export type TransportMode = 'road' | 'rail' | 'air' | 'sea'
export type ParcelStatus = 'in_transit' | 'delayed' | 'at_hub' | 'delivered'

export interface ParcelOut {
  id: string
  description: string | null
  product_id: string | null
  quantity: number | null
  transport_mode: TransportMode
  status: ParcelStatus
  origin_name: string | null
  origin_lat: number | null
  origin_lng: number | null
  destination_name: string | null
  destination_lat: number | null
  destination_lng: number | null
  current_location_name: string
  position_lat: number
  position_lng: number
  vehicle_id: string | null
  shipment_id: string | null
  eta: string | null
  simulated: boolean
  updated_at: string
}

export interface CreateParcelInput {
  id: string
  current_location_name: string
  position_lat: number
  position_lng: number
  transport_mode: TransportMode
  status?: ParcelStatus
  description?: string
  product_id?: string
  quantity?: number
  origin_name?: string
  origin_lat?: number
  origin_lng?: number
  destination_name?: string
  destination_lat?: number
  destination_lng?: number
  eta?: string
}

export interface WarehouseOut {
  id: string
  name: string
  city: string
  lat: number
  lng: number
}

export interface InventoryOut {
  warehouse_id: string
  product_id: string
  on_hand: number
  reserved: number
  blocked: number
  available: number
  incoming: number
  stale: boolean
  last_verified_at: string
}

export interface ShipmentOut {
  id: string
  product_id: string
  quantity: number
  destination_warehouse_id: string
  status: 'in_transit' | 'delayed' | 'arrived' | 'cancelled' | string
  original_eta: string
  current_eta: string
  delay_reason: string | null
  origin: {
    name: string
    lat: number
    lng: number
  }
  position: {
    name: string | null
    lat: number
    lng: number
  }
}

export interface OrderOut {
  id: string
  customer_id: string
  customer_name: string
  product_id: string
  quantity: number
  fulfilment_warehouse_id: string
  depends_on_shipment_id: string | null
  due_date: string
  promised_date: string
  status: 'on_time' | 'at_risk' | 'delayed' | 'fulfilled' | string
}

export interface LaneOut {
  id: string
  from_warehouse_id: string
  to_warehouse_id: string
  cost_per_unit: number
  transit_days: number
  distance_km: number
}

export interface TransferOut {
  id: string
  lane_id: string
  product_id: string
  quantity: number
  status: string
  eta?: string
}

export interface VehicleOut {
  id: string
  type: string
  capacity_units: number
  home_warehouse_id: string
  status: string
}

export interface OperationsSnapshot {
  simulated: boolean
  scenario: string
  day0: string
  warehouses: WarehouseOut[]
  inventory: InventoryOut[]
  shipments: ShipmentOut[]
  orders: OrderOut[]
  lanes: LaneOut[]
  transfers: TransferOut[]
  vehicles: VehicleOut[]
}

export type TaskMode = 'collaborative' | 'baseline' | 'baseline_info'

export type TaskStatus =
  | 'active'
  | 'awaiting_human'
  | 'awaiting_approval'
  | 'paused'
  | 'executing'
  | 'completed'
  | 'cancelled'
  | 'failed'

export type ConstraintType =
  | 'reserve_stock'
  | 'allow_transfer'
  | 'transport_budget'
  | 'exclude_warehouse'
  | 'customer_priority'

export interface ConstraintOut {
  id: string
  type: ConstraintType
  params: Record<string, unknown>
  status: 'active' | 'removed'
  source: 'human_direct' | 'human_message' | string
  source_text: string | null
  added_at_revision: number
}

export interface FindingOut {
  activity_id: string
  tool: string
  summary: string
  run_id: string
  result: Record<string, unknown>
  reused: boolean
}

export interface QuestionChoice {
  id: string
  label: string
  facts?: string[]
  adds_constraints?: Array<{ type: ConstraintType; params: Record<string, unknown> }>
}

export interface OpenQuestionOut {
  id: string
  kind?: string
  prompt: string
  choices: QuestionChoice[]
  allows_extra_budget?: boolean
  created_at?: string
}

export interface ProposedAction {
  type: string
  lane_id?: string
  product_id?: string
  quantity?: number
  cost?: number
  eta?: string
  vehicle_id?: string
  order_id?: string
  promised_date?: string
  sources?: Array<{ type: string; warehouse_id?: string; quantity: number }>
  source?: { type: string; shipment_id?: string }
  [key: string]: unknown
}

export interface ExpectedInventoryChange {
  warehouse_id: string
  available_before: number
  available_after: number
}

export interface PendingApprovalOut {
  id: string
  status: 'pending' | 'approved' | 'rejected' | 'invalidated'
  plan_version_id?: string
  plan_version?: number
  option_id: string
  task_revision: number
  payload_hash: string
  proposed_actions: ProposedAction[]
  expected_state_change?: {
    inventory?: ExpectedInventoryChange[]
  }
}

export interface PlanViolation {
  constraint_id: string
  type: string
  message: string
  shortfall?: number
}

export interface PlanOptionOut {
  option_id: string
  strategy: string
  label: string
  compliant: boolean
  violations: PlanViolation[]
  transfers: Array<{
    lane_id: string
    quantity: number
    cost: number
    arrival_day: number
  }>
  allocations: Array<{
    order_id: string
    quantity: number
    on_time: boolean
    sources: Array<{ type: string; warehouse_id?: string; lane_id?: string; quantity: number }>
  }>
  unfulfilled: Array<{
    order_id: string
    quantity: number
    resolution: string
    new_promise_day: number
    days_late: number
  }>
  metrics: {
    total_cost: number
    orders_on_time: number
    orders_late: number
    units_late: number
    available_after: Record<string, number>
  }
}

export interface PlanRelaxation {
  constraint_id: string
  type: string
  current_value: number
  required_value: number
  effect: string
}

export interface PlanResultOut {
  has_compliant_option: boolean
  demand: { orders: number; units: number }
  options: PlanOptionOut[]
  relaxations: PlanRelaxation[]
  facts: string[]
  assumptions: string[]
  evidence_activity_ids: string[]
}

export interface PlanChangesOut {
  constraints_added: string[]
  constraints_removed: string[]
  options_added: string[]
  options_removed: string[]
  orders: Array<{ order_id: string; before: string; after: string }>
}

export interface PlanVersionOut {
  version: number
  status: 'current' | 'superseded' | 'executed'
  task_revision: number
  constraint_ids: string[]
  explanation: string
  explanation_source: 'llm' | 'template'
  changes?: PlanChangesOut | null
  rejected_options: Array<{ option_id: string; reason?: string }>
  result: PlanResultOut
}

export interface PlanVersionSummary {
  version: number
  status: 'current' | 'superseded' | 'executed'
  task_revision: number
}

export interface ActiveRunOut {
  id: string
  kind: 'investigate' | 'replan'
  base_revision: number
  status: string
  started_at?: string
}

export interface TaskSummaryOut {
  id: string
  title: string
  goal: string
  subject_shipment_id: string | null
  mode: TaskMode
  status: TaskStatus
  revision: number
  created_at: string
  updated_at: string
}

export interface TaskDetailOut {
  id: string
  title: string
  goal: string
  subject_shipment_id: string | null
  mode: TaskMode
  status: TaskStatus
  revision: number
  agent_mode: 'llm' | 'scripted' | null
  active_run: ActiveRunOut | null
  constraints: ConstraintOut[]
  findings: FindingOut[]
  current_plan: PlanVersionOut | null
  plan_versions: PlanVersionSummary[]
  open_question: OpenQuestionOut | null
  pending_approval: PendingApprovalOut | null
  last_event_seq: number
}

export interface InterventionOut {
  revision: number
  constraint_id: string | null
  constraint_ids: string[] | null
  superseded_run_id: string | null
  new_run_id: string | null
  invalidated_approval_id: string | null
}

export interface ParseConstraintDraft {
  type: ConstraintType
  params: Record<string, unknown>
}

export interface ParseConstraintFeasibility {
  ok: boolean
  requested?: number
  available?: number
  warehouse_id?: string
  message?: string
}

export interface ParseConstraintOut {
  based_on_revision: number
  drafts: ParseConstraintDraft[]
  resolved_notes: string[]
  feasibility: ParseConstraintFeasibility[]
  ambiguities: string[]
}

export interface ScenarioEvaluateOut {
  based_on_revision: number
  result: PlanResultOut
}

export type TaskEventType =
  | 'task.created'
  | 'task.status_changed'
  | 'run.started'
  | 'run.superseded'
  | 'run.cancelled'
  | 'run.completed'
  | 'run.failed'
  | 'activity.started'
  | 'activity.completed'
  | 'activity.discarded'
  | 'activity.failed'
  | 'stale_result.discarded'
  | 'message.human'
  | 'message.agent'
  | 'explanation.rejected'
  | 'constraint.added'
  | 'constraint.removed'
  | 'constraint.updated'
  | 'question.asked'
  | 'question.answered'
  | 'question.superseded'
  | 'plan.published'
  | 'plan.option_selected'
  | 'plan.option_rejected'
  | 'approval.requested'
  | 'approval.approved'
  | 'approval.rejected'
  | 'approval.invalidated'
  | 'action.executed'
  | 'action.failed'

export interface TaskEventOut {
  seq: number
  task_id: string
  type: TaskEventType
  actor: 'human' | 'agent' | 'system'
  actor_id: string | null
  revision: number
  run_id: string | null
  payload: Record<string, unknown>
  created_at: string
}

export interface GlobalApprovalOut {
  id: string
  task_id: string
  task_title: string
  task_revision: number
  plan_version_id?: string
  plan_version: number
  option_id: string
  proposed_actions: ProposedAction[]
  expected_state_change?: {
    inventory?: ExpectedInventoryChange[]
  }
  payload_hash: string
  status: 'pending' | 'approved' | 'rejected' | 'invalidated'
  requested_by?: string | null
  decided_by?: string | null
  decision_reason?: string | null
  created_at: string
  decided_at?: string | null
}

export interface GlobalActivityEventOut {
  id: string
  task_id: string
  task_title: string
  seq: number
  type: TaskEventType
  actor: 'human' | 'agent' | 'system'
  actor_id: string | null
  revision: number
  run_id: string | null
  payload: Record<string, unknown>
  created_at: string
}

export interface TaskMetricsOut {
  task_id: string
  mode: TaskMode
  completed: boolean
  completion_seconds: number | null
  human_inputs: number
  rework_cycles: number
  interventions_during_run: number
  replanning_latency_ms: number[]
  final_plan_compliant: boolean | null
  invalid_action_attempts: number
  stale_results_discarded: number
  findings_reused: number
  explanations_rejected: number
}

export interface ApiErrorEnvelope {
  error: {
    code: string
    message: string
    details?: Record<string, unknown>
  }
}
