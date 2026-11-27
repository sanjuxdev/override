# API Contracts

Base path: `/api/v1`. JSON over HTTPS. FastAPI's OpenAPI schema is the machine-readable source; the frontend types are synced from it.

Related: [Agent interaction model](AGENT_INTERACTION_MODEL.md) · [Data model](DATA_MODEL.md)

## 1. Conventions

- **Authentication.** Every endpoint except `GET /health` requires `Authorization: Bearer <Supabase access token>`.
- **Roles.** `viewer` may call `GET` endpoints. All mutating endpoints require `operations_manager`.
- **Optimistic concurrency.** Every request that changes a task includes `expected_revision`. A mismatch returns `409 revision_conflict`.
- **Ids.** Task entities are UUIDs. Operational entities and parcels use readable text IDs (`BLR`, `ORD-2001`, `PCL-4001`). Examples below shorten UUIDs (`"c1"`, `"t1"`) for readability.
- **Errors.**

```json
{ "error": { "code": "revision_conflict", "message": "Task was changed.", "details": { "current_revision": 3 } } }
```

| HTTP | `code` | When |
|---|---|---|
| 400 | `validation_error` | Body fails schema validation |
| 401 | `unauthenticated` | Missing or invalid token |
| 403 | `forbidden` | Role not permitted |
| 404 | `not_found` | Unknown resource |
| 409 | `revision_conflict` | `expected_revision` is stale |
| 409 | `invalid_transition` | Action not allowed in the task's status |
| 409 | `approval_not_pending` | Approval already decided or invalidated |
| 409 | `approval_payload_mismatch` | The actions derived from the stored option no longer hash to the approval's `payload_hash` |
| 409 | `parcel_exists` | A parcel with the requested `id` already exists |
| 422 | `option_not_selectable` | Option is non-compliant, rejected or not in the current plan |
| 422 | `execution_validation_failed` | Revalidation failed at execution time |
| 500 | `internal_error` | Unexpected failure |

## 2. Endpoint summary

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness |
| GET | `/me` | Current user and role |
| GET | `/settings` | Non-secret runtime configuration & simulated-data disclosure for Settings drawer |
| GET | `/operations/snapshot` | All simulated operational data for the map and tables |
| GET | `/inventory/availability?product_id=` | Deterministic availability per warehouse |
| GET | `/parcels?mode=&status=&q=` | List simulated parcels across all 4 transport modes with optional filters |
| GET | `/parcels/{parcel_id}` | Look up a single simulated parcel by ID |
| POST | `/parcels` | Create a new simulated parcel (`operations_manager` only) |
| POST | `/tasks` | Create a task and start the agent |
| GET | `/tasks` | List tasks (`list[TaskSummaryOut]`) |
| GET | `/tasks/{id}` | Full task state |
| GET | `/tasks/{id}/events` | SSE event stream with replay |
| GET | `/tasks/{id}/plans/{version}` | One plan version |
| POST | `/tasks/{id}/constraints` | Add a constraint (intervention) |
| PATCH | `/tasks/{id}/constraints/{cid}` | Change a constraint (intervention) |
| DELETE | `/tasks/{id}/constraints/{cid}` | Remove a constraint (intervention) |
| POST | `/tasks/{id}/constraints/parse` | Parse typed text into a draft. Read-only: no state change (collaborative mode) |
| POST | `/tasks/{id}/messages` | Chat message, interpreted and applied synchronously (baseline modes only) |
| POST | `/tasks/{id}/questions/{qid}/answer` | Answer an agent question (intervention) |
| POST | `/tasks/{id}/control` | Pause, resume, cancel, retry |
| POST | `/tasks/{id}/scenarios/evaluate` | What-if evaluation, no state change |
| POST | `/tasks/{id}/plans/{version}/select` | Select an option, create an approval request |
| POST | `/tasks/{id}/plans/{version}/reject` | Reject an option |
| GET | `/approvals?status=&task_id=` | Global approvals queue across tasks |
| POST | `/approvals/{id}/decision` | Approve or reject; approval triggers execution |
| GET | `/activity?task_id=&actor=&type=&limit=` | Global chronological audit trail of `task_events` |
| GET | `/tasks/{id}/metrics` | Evaluation metrics derived from events |
| GET | `/tasks/{id}/export` | Event log and metrics as one JSON document |
| POST | `/admin/reset-demo?scenario=S1\|S2` | Restore the chosen seeded scenario (default S1) and delete tasks |

## 3. Operations and Parcels

### `GET /operations/snapshot`

```json
{
  "simulated": true,
  "scenario": "S1",
  "day0": "2026-11-27",
  "warehouses": [{ "id": "BLR", "name": "Bengaluru DC", "city": "Bengaluru", "lat": 12.9716, "lng": 77.5946 }],
  "inventory": [{ "warehouse_id": "BLR", "product_id": "CU-450", "on_hand": 120, "reserved": 60, "blocked": 10, "available": 50, "incoming": 150, "stale": false, "last_verified_at": "2026-11-27T08:00:00Z" }],
  "shipments": [{ "id": "SHP-1001", "product_id": "CU-450", "quantity": 150, "destination_warehouse_id": "BLR", "status": "delayed", "original_eta": "2026-11-28", "current_eta": "2026-12-02", "delay_reason": "vehicle breakdown", "origin": { "name": "Pune supplier", "lat": 18.5204, "lng": 73.8567 }, "position": { "name": null, "lat": 15.8, "lng": 75.1 } }],
  "orders": [{ "id": "ORD-2001", "customer_id": "CUST-APEX", "customer_name": "Apex Motors", "product_id": "CU-450", "quantity": 100, "fulfilment_warehouse_id": "BLR", "depends_on_shipment_id": "SHP-1001", "due_date": "2026-11-29", "promised_date": "2026-11-29", "status": "at_risk" }],
  "lanes": [{ "id": "MYS-BLR", "from_warehouse_id": "MYS", "to_warehouse_id": "BLR", "cost_per_unit": 40, "transit_days": 1, "distance_km": 145 }],
  "transfers": [],
  "vehicles": [{ "id": "VEH-07", "type": "truck", "capacity_units": 200, "home_warehouse_id": "MYS", "status": "idle" }]
}
```

`available` and `incoming` are computed by the inventory service on each request.

### `GET /inventory/availability?product_id=CU-450`

Returns `{ "product_id": "CU-450", "inventory": [...], "total_available": 250 }` using the `InventoryOut` shape above.

### 3.1 Simulated Parcels (`/parcels`)

- **Canonical `transport_mode` enum:** `"road" | "rail" | "air" | "sea"`
  - Input normalization on `POST /parcels` and filter query `?mode=`: `"truck"` -> `"road"`, `"maritime"` -> `"sea"` (case-insensitive). Invalid values return `400 validation_error`.
- **Canonical `status` enum:** `"in_transit" | "delayed" | "at_hub" | "delivered"`
- **`ParcelOut` schema:**

```json
{
  "id": "PCL-4001",
  "description": "Copper Winding Sub-assembly",
  "product_id": "CU-450",
  "quantity": 40,
  "transport_mode": "road",
  "status": "in_transit",
  "origin_name": "Pune Hub",
  "origin_lat": 18.5204,
  "origin_lng": 73.8567,
  "destination_name": "Bengaluru DC",
  "destination_lat": 12.9716,
  "destination_lng": 77.5946,
  "current_location_name": "NH-48 near Chitradurga",
  "position_lat": 14.2251,
  "position_lng": 76.3980,
  "vehicle_id": "VEH-07",
  "shipment_id": "SHP-1001",
  "eta": "Day 3",
  "simulated": true,
  "updated_at": "2026-11-27T12:00:00Z"
}
```

#### `GET /parcels?mode=&status=&q=`

Lists simulated parcels matching optional `mode` (canonical or alias), `status`, and substring `q` (matches `id`, `description`, `current_location_name`, `origin_name`, `destination_name`). Returns `{ "simulated": true, "parcels": ParcelOut[] }`.

#### `GET /parcels/{parcel_id}`

Returns `ParcelOut` for an exact parcel ID, or `404 not_found` in the standard error envelope.

#### `POST /parcels` (`operations_manager` only)

Creates a simulated parcel record. Request body:

```json
{
  "id": "PCL-4099",
  "current_location_name": "Nagpur Rail Freight Terminal",
  "position_lat": 21.1458,
  "position_lng": 79.0882,
  "transport_mode": "rail",
  "status": "in_transit",
  "description": "Auxiliary Valve Kit",
  "product_id": "CU-450",
  "quantity": 25,
  "origin_name": "Pune Hub",
  "origin_lat": 18.5204,
  "origin_lng": 73.8567,
  "destination_name": "Bengaluru DC",
  "destination_lat": 12.9716,
  "destination_lng": 77.5946,
  "eta": "Day 2"
}
```

Required fields: `id`, `current_location_name`, `position_lat`, `position_lng`, `transport_mode` (`status` defaults to `"in_transit"`). Returns `201 ParcelOut`, `400 validation_error`, `403 forbidden`, or `409 parcel_exists`.

## 4. Tasks

### `POST /tasks`

```json
{ "title": "SHP-1001 delay", "goal": "Investigate the delay of SHP-1001 and recommend how to fulfil the affected orders.", "subject_shipment_id": "SHP-1001", "mode": "collaborative" }
```

`mode` is `collaborative`, `baseline` or `baseline_info`. `201` returns the full task state (`GET /tasks/{id}`) with `status: "active"` and `revision: 1`.

### `GET /tasks`

Returns `list[TaskSummaryOut]` ordered by `updated_at` descending:

```json
[
  {
    "id": "t1",
    "title": "SHP-1001 delay",
    "goal": "Investigate the delay of SHP-1001...",
    "subject_shipment_id": "SHP-1001",
    "mode": "collaborative",
    "status": "awaiting_human",
    "revision": 3,
    "created_at": "2026-11-27T10:00:00Z",
    "updated_at": "2026-11-27T10:05:12Z"
  }
]
```

### `GET /tasks/{id}`: task state

```json
{
  "id": "t1",
  "title": "SHP-1001 delay",
  "goal": "...",
  "subject_shipment_id": "SHP-1001",
  "mode": "collaborative",
  "status": "awaiting_human",
  "revision": 3,
  "agent_mode": null,
  "active_run": null,
  "constraints": [
    { "id": "c1", "type": "reserve_stock", "params": { "product_id": "CU-450", "customer_id": "CUST-APEX", "quantity": 100, "warehouse_id": "BLR" }, "status": "active", "source": "human_direct", "source_text": null, "added_at_revision": 2 }
  ],
  "findings": [
    { "activity_id": "a1", "tool": "get_shipment", "summary": "SHP-1001 delayed, new ETA Day 5", "run_id": "r1", "result": { "id": "SHP-1001", "status": "delayed" }, "reused": false }
  ],
  "current_plan": { "...": "plan version, see section 5" },
  "plan_versions": [{ "version": 1, "status": "superseded", "task_revision": 2 }, { "version": 2, "status": "current", "task_revision": 3 }],
  "open_question": null,
  "pending_approval": null,
  "last_event_seq": 41
}
```

Notes matching backend `collaboration.py`:
- When `active_run` is `null`, `agent_mode` is `null` (populated with `"llm"` or `"scripted"` while a run is active).
- `findings[].reused` is `true` while an active run exists (`active_run_id !== null`) and `finding.run_id !== active_run_id`; once idle, `findings[].reused` evaluates to `false` (historical reuse is recorded in `run.started.payload.reused_activity_ids`).
- When present, `pending_approval` contains `{ "id", "status", "plan_version_id", "option_id", "task_revision", "payload_hash", "proposed_actions" }`.

### `POST /tasks/{id}/constraints`

```json
{ "expected_revision": 1, "type": "reserve_stock", "params": { "product_id": "CU-450", "customer_id": "CUST-APEX", "quantity": 100, "warehouse_id": "BLR" } }
```

`200` (`InterventionOut`):

```json
{ "revision": 2, "constraint_id": "c1", "constraint_ids": null, "superseded_run_id": "r1", "new_run_id": "r2", "invalidated_approval_id": null }
```

Optional fields: `source` (`human_direct`, the default, or `human_message` when applying a confirmed draft) and `source_text` (`string | null`, optional in schema; pass the original typed text when `source === "human_message"`). In `baseline` and `baseline_info` tasks the constraint endpoints and `/constraints/parse` return `409 invalid_transition`.

`params` per type:

| Type | `params` |
|---|---|
| `reserve_stock` | `product_id`, `customer_id`, `quantity` (>0), `warehouse_id` |
| `allow_transfer` | `from_warehouse_id`, `to_warehouse_id` |
| `transport_budget` | `max_cost` (>=0), `currency` (`INR`) |
| `exclude_warehouse` | `warehouse_id` |
| `customer_priority` | `customer_id`, `priority` (1 to 5) |

`PATCH` takes `{ "expected_revision", "params" }`. `DELETE` takes `expected_revision` as a query parameter. Both return `InterventionOut`.

### `POST /tasks/{id}/constraints/parse`

Collaborative mode. Reads the task and the snapshot, **writes nothing**, supersedes nothing.

```json
{ "text": "Reserve 100 units for Apex Motors, they have a contract." }
```

`200`:

```json
{
  "based_on_revision": 1,
  "drafts": [
    { "type": "reserve_stock", "params": { "product_id": "CU-450", "customer_id": "CUST-APEX", "quantity": 100, "warehouse_id": "BLR" } }
  ],
  "resolved_notes": ["Customer matched: Apex Motors (CUST-APEX)", "Warehouse not stated; using BLR, the fulfilment warehouse of ORD-2001"],
  "feasibility": [{ "ok": false, "requested": 100, "available": 50, "warehouse_id": "BLR" }],
  "ambiguities": []
}
```

If the text cannot be resolved, `drafts` is empty and `ambiguities` lists the questions. Feasibility figures come from the inventory service, not from the model. To apply, the client sends the (possibly edited) drafts to `POST /tasks/{id}/constraints` with `source: "human_message"`, `source_text` and the current `expected_revision`. Nothing is applied by this call.

### `POST /tasks/{id}/messages`

Baseline modes only. In `collaborative` tasks this returns `409 invalid_transition`; use the parse endpoint. While a run is active this also returns `409 invalid_transition`.

```json
{ "expected_revision": 2, "text": "Consider moving stock from Mysuru to Bengaluru but keep transport under 4800 rupees." }
```

`202` (awaits draft parsing synchronously and returns the outcome):

```json
{ "revision": 3, "interpretation": "applied" }
```

or, if ambiguous / unparsed (with no revision change and a `message.agent` SSE event emitted):

```json
{ "revision": 2, "interpretation": "clarification_needed" }
```

When `"applied"`, `constraint.added` (with `source_text`) and `run.started` are persisted and emitted over SSE.

### `POST /tasks/{id}/questions/{qid}/answer`

```json
{ "expected_revision": 2, "choice_id": "lane:MYS-BLR", "extra_constraints": [{ "type": "transport_budget", "params": { "max_cost": 4800, "currency": "INR" } }], "note": "Mysuru only." }
```

The choice's `adds_constraints` and any `extra_constraints` are applied together in one revision. Returns `InterventionOut` with `constraint_ids` populated as a string array (and `constraint_id` as `null`).

### `POST /tasks/{id}/control`

```json
{ "expected_revision": 3, "action": "pause" }
```

`action`: `pause`, `resume`, `cancel`, `retry` (from `failed`). Returns `{ "status", "revision", "new_run_id" }`.

### `POST /tasks/{id}/scenarios/evaluate`

Runs the planner with temporary changes. Nothing is stored and no run is affected.

```json
{ "add": [{ "type": "transport_budget", "params": { "max_cost": 6000, "currency": "INR" } }], "remove_constraint_ids": ["c3"] }
```

`200` returns `{ "based_on_revision": 3, "result": <plan result> }`.

### `POST /tasks/{id}/plans/{version}/select`

```json
{ "expected_revision": 3, "option_id": "A" }
```

`201`:

```json
{
  "approval": {
    "id": "ap1", "status": "pending", "plan_version": 2, "option_id": "A", "task_revision": 3, "payload_hash": "sha256:7ab1…",
    "proposed_actions": [
      { "type": "create_stock_transfer", "lane_id": "MYS-BLR", "product_id": "CU-450", "quantity": 120, "cost": 4800, "eta": "2026-11-28", "vehicle_id": "VEH-07" },
      { "type": "allocate_order", "order_id": "ORD-2001", "quantity": 100, "sources": [{ "type": "on_hand", "warehouse_id": "BLR", "quantity": 50 }, { "type": "transfer", "quantity": 50 }] },
      { "type": "allocate_order", "order_id": "ORD-2002", "quantity": 50, "sources": [{ "type": "transfer", "quantity": 50 }] },
      { "type": "allocate_order", "order_id": "ORD-2004", "quantity": 20, "sources": [{ "type": "transfer", "quantity": 20 }] },
      { "type": "reschedule_order", "order_id": "ORD-2003", "promised_date": "2026-12-02", "source": { "type": "shipment", "shipment_id": "SHP-1001" } }
    ],
    "expected_state_change": { "inventory": [{ "warehouse_id": "MYS", "available_before": 160, "available_after": 40 }, { "warehouse_id": "BLR", "available_before": 50, "available_after": 0 }] }
  },
  "status": "awaiting_approval"
}
```

### `POST /tasks/{id}/plans/{version}/reject`

```json
{ "expected_revision": 3, "option_id": "B", "reason": "Too many late orders." }
```

Returns `{ "revision": 4, "new_run_id": "r4" }`.

### `POST /approvals/{id}/decision`

```json
{ "decision": "approve", "reason": null }
```

`200` on approval:

```json
{ "approval_id": "ap1", "status": "approved", "decided_by": "u1", "decided_at": "2026-11-27T10:15:02Z", "executions": [{ "id": "x1", "action_type": "create_stock_transfer", "status": "executed" }], "task_status": "completed" }
```

`decision: "reject"` requires `reason` and returns `{ "status": "rejected", "new_run_id": "r5" }`. If the task revision has moved on, the response is `409 approval_not_pending`. Before executing, the server derives the actions again from the stored plan option and recomputes the hash; if it differs from `payload_hash`, the response is `409 approval_payload_mismatch` and the approval becomes `invalidated`. The server never executes a payload sent by the client.

## 5. Plan result

The planner's output. Stored unchanged in `plan_versions.result` and returned inside a plan version:

```json
{
  "version": 2, "status": "current", "task_revision": 3, "constraint_ids": ["c1", "c2", "c3"],
  "explanation": "Agent prose. May not be used as a source of figures.", "explanation_source": "llm",
  "changes": { "constraints_added": ["c2", "c3"], "constraints_removed": [], "options_added": ["A", "B"], "options_removed": ["HOLD"], "orders": [{ "order_id": "ORD-2001", "before": "unfulfilled", "after": "on_time" }] },
  "rejected_options": [],
  "result": {
    "has_compliant_option": true,
    "demand": { "orders": 4, "units": 200 },
    "options": [
      {
        "option_id": "A", "strategy": "max_coverage", "label": "Maximum coverage within budget",
        "compliant": true, "violations": [],
        "transfers": [{ "lane_id": "MYS-BLR", "quantity": 120, "cost": 4800, "arrival_day": 1 }],
        "allocations": [{ "order_id": "ORD-2001", "quantity": 100, "on_time": true, "sources": [{ "type": "on_hand", "warehouse_id": "BLR", "quantity": 50 }, { "type": "transfer", "lane_id": "MYS-BLR", "quantity": 50 }] }],
        "unfulfilled": [{ "order_id": "ORD-2003", "quantity": 30, "resolution": "wait_for_shipment", "new_promise_day": 5, "days_late": 2 }],
        "metrics": { "total_cost": 4800, "orders_on_time": 3, "orders_late": 1, "units_late": 30, "available_after": { "BLR": 0, "MYS": 40, "MAA": 40 } }
      }
    ],
    "relaxations": [{ "constraint_id": "c3", "type": "transport_budget", "current_value": 4800, "required_value": 6000, "effect": "All four orders on time with a 150-unit transfer." }],
    "facts": ["BLR available 50 (on hand 120, reserved 60, blocked 10)", "SHP-1001 current ETA Day 5"],
    "assumptions": ["Lane transit times are planning estimates.", "All operational data is simulated."],
    "evidence_activity_ids": ["a1", "a2", "a3", "a4"]
  }
}
```

A violation has the shape `{ "constraint_id", "type", "message", "shortfall" }`.

## 6. Task events

### `GET /tasks/{id}/events`

`Content-Type: text/event-stream`. Supports the `Last-Event-ID` header or `?after_seq=`. Replays stored events after that sequence, then streams new ones. A comment line (`: ping`) is sent every 15 seconds.

```
id: 17
event: run.superseded
data: {"seq":17,"task_id":"t1","type":"run.superseded","actor":"system","actor_id":null,"revision":2,"run_id":"r1","payload":{"reason":"constraint.added","by_event_seq":16},"created_at":"2026-11-27T10:02:11Z"}
```

| Type | Actor | Payload |
|---|---|---|
| `task.created` | `human` | `title`, `goal`, `mode` |
| `task.status_changed` | `system` (`human` on `pause` / `cancel`) | `from`, `to`, `reason` |
| `run.started` | `system` | `run_id`, `kind`, `base_revision`, `agent_mode`, `reused_activity_ids` |
| `run.superseded` / `run.cancelled` / `run.completed` / `run.failed` | `system` | `run_id`, `reason` (plus `error` on `run.failed`) |
| `activity.started` | `agent` | `activity_id`, `tool`, `input`, `label` |
| `activity.completed` | `agent` | `activity_id`, `summary`, `result` |
| `activity.discarded` / `activity.failed` | `system` | `activity_id`, `reason` |
| `stale_result.discarded` | `system` | `run_id`, `attempted_base_revision` |
| `message.human` | `human` | `text` (baseline modes) |
| `message.agent` | `agent` | `text` |
| `explanation.rejected` | `system` | `run_id`, `reason`, `offending_figures` |
| `constraint.added` / `constraint.removed` | `human` | `constraint` (full object) |
| `constraint.updated` | `human` | `constraint` (full object), `replaced_id` |
| `question.asked` | `agent` | `question` (full object) |
| `question.answered` / `question.superseded` | `human` / `system` | `question_id`, `answer` (or `by_event_seq` on superseded) |
| `plan.published` | `agent` | `version`, `has_compliant_option`, `option_ids` |
| `plan.option_selected` / `plan.option_rejected` | `human` | `version`, `option_id`, `reason` |
| `approval.requested` | `system` | `approval_id`, `version`, `option_id` |
| `approval.approved` / `approval.rejected` | `human` | `approval_id`, `reason` |
| `approval.invalidated` | `system` | `approval_id`, `reason` |
| `action.executed` | `system` | `execution_id`, `action_type`, `summary` |
| `action.failed` | `system` | `approval_id`, `reason` |

**Frontend handling:** append every event to the timeline. On any event except `activity.*` and `message.*`, refetch `GET /tasks/{id}`. On `approval.*`, also refetch `GET /approvals`. On `action.executed`, also refetch `GET /operations/snapshot`, `GET /inventory/availability`, `GET /parcels`, `GET /approvals`, and `GET /activity`. When viewing `/activity`, refetch `GET /activity` on task events.

## 7. Global Governance, Settings, Metrics, and Admin

### `GET /approvals?status=&task_id=`

Returns `{ "approvals": GlobalApprovalOut[] }` for `/approvals`. Each item includes `id`, `task_id`, `task_title`, `task_revision`, `plan_version_id`, `plan_version`, `option_id`, `proposed_actions`, `expected_state_change`, `payload_hash`, `status`, `requested_by`, `decided_by`, `decision_reason`, `created_at`, `decided_at`.

### `GET /activity?task_id=&actor=&type=&limit=`

Returns `{ "events": GlobalActivityEventOut[] }` ordered chronologically descending for `/activity`. Each item includes `id`, `task_id`, `task_title`, `seq`, `type`, `actor`, `actor_id`, `revision`, `run_id`, `payload`, `created_at`.

### `GET /settings`

Returns non-secret runtime metadata for the Settings supporting drawer:

```json
{
  "simulated_data": true,
  "agent_mode": "llm",
  "allow_scripted_agent": false,
  "stale_inventory_hours": 24,
  "llm_configured": true
}
```

### `GET /tasks/{id}/metrics`

Computed from `task_events`. Definitions are in the Evaluation Plan (`override/override-docs-v2/docs/EVALUATION_PLAN.md#4-metrics`).

```json
{ "task_id": "t1", "mode": "collaborative", "completed": true, "completion_seconds": 214, "human_inputs": 4, "rework_cycles": 0, "interventions_during_run": 1, "replanning_latency_ms": [2310, 1980], "final_plan_compliant": true, "invalid_action_attempts": 0, "stale_results_discarded": 1, "findings_reused": 3, "explanations_rejected": 0 }
```

The values above illustrate the shape only. They are not measurements.

### `POST /admin/reset-demo`

Cancels active runs, deletes all task rows, and restores operational tables (including `parcels`) to the chosen scenario (`S1` or `S2`, default `S1`; see the [data model](DATA_MODEL.md#7-seed-scenario)). Requires `operations_manager`. Returns `{ "reset": true, "scenario": "S1", "day0": "..." }`.

### `GET /tasks/{id}/export`

Returns `{ "task": ..., "events": [...], "metrics": {...}, "agent_mode": ..., "model": ..., "step_min_duration_ms": ... }` for the evaluation record.
