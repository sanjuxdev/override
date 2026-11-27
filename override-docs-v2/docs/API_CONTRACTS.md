# API Contracts

Base path: `/api/v1`. JSON over HTTPS. FastAPI's OpenAPI schema is the machine-readable source once implemented; the frontend types are generated from it.

Related: [Agent interaction model](AGENT_INTERACTION_MODEL.md) · [Data model](DATA_MODEL.md)

## 1. Conventions

- **Authentication.** Every endpoint except `GET /health` requires `Authorization: Bearer <Supabase access token>`.
- **Roles.** `viewer` may call `GET` endpoints. All other endpoints require `operations_manager`.
- **Optimistic concurrency.** Every request that changes a task includes `expected_revision`. A mismatch returns `409 revision_conflict`.
- **Ids.** Task entities are UUIDs. Examples below shorten them (`"c1"`, `"t1"`) for readability.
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
| 422 | `option_not_selectable` | Option is non-compliant, rejected or not in the current plan |
| 422 | `execution_validation_failed` | Revalidation failed at execution time |
| 500 | `internal_error` | Unexpected failure |

## 2. Endpoint summary

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness |
| GET | `/me` | Current user and role |
| GET | `/operations/snapshot` | All simulated operational data for the map and tables |
| GET | `/inventory/availability?product_id=` | Deterministic availability per warehouse |
| POST | `/tasks` | Create a task and start the agent |
| GET | `/tasks` | List tasks |
| GET | `/tasks/{id}` | Full task state |
| GET | `/tasks/{id}/events` | SSE event stream with replay |
| GET | `/tasks/{id}/plans/{version}` | One plan version |
| POST | `/tasks/{id}/constraints` | Add a constraint (intervention) |
| PATCH | `/tasks/{id}/constraints/{cid}` | Change a constraint (intervention) |
| DELETE | `/tasks/{id}/constraints/{cid}` | Remove a constraint (intervention) |
| POST | `/tasks/{id}/constraints/parse` | Parse typed text into a draft. Read-only: no state change (collaborative mode) |
| POST | `/tasks/{id}/messages` | Chat message, interpreted and applied directly (baseline modes only) |
| POST | `/tasks/{id}/questions/{qid}/answer` | Answer an agent question (intervention) |
| POST | `/tasks/{id}/control` | Pause, resume, cancel, retry |
| POST | `/tasks/{id}/scenarios/evaluate` | What-if evaluation, no state change |
| POST | `/tasks/{id}/plans/{version}/select` | Select an option, create an approval request |
| POST | `/tasks/{id}/plans/{version}/reject` | Reject an option |
| POST | `/approvals/{id}/decision` | Approve or reject; approval triggers execution |
| GET | `/tasks/{id}/metrics` | Evaluation metrics derived from events |
| GET | `/tasks/{id}/export` | Event log and metrics as one JSON document |
| POST | `/admin/reset-demo?scenario=S1\|S2` | Restore the chosen seeded scenario (default S1) and delete tasks |

## 3. Operations

### `GET /operations/snapshot`

```json
{
  "simulated": true,
  "scenario": "S1",
  "day0": "2026-11-27",
  "warehouses": [{ "id": "BLR", "name": "Bengaluru DC", "city": "Bengaluru", "lat": 12.9716, "lng": 77.5946 }],
  "inventory": [{ "warehouse_id": "BLR", "product_id": "CU-450", "on_hand": 120, "reserved": 60, "blocked": 10, "available": 50, "incoming": 150, "stale": false }],
  "shipments": [{ "id": "SHP-1001", "product_id": "CU-450", "quantity": 150, "destination_warehouse_id": "BLR", "status": "delayed", "original_eta": "2026-11-28", "current_eta": "2026-12-02", "origin": { "name": "Pune supplier", "lat": 18.5204, "lng": 73.8567 }, "position": { "lat": 15.8, "lng": 75.1 } }],
  "orders": [{ "id": "ORD-2001", "customer_id": "CUST-APEX", "customer_name": "Apex Motors", "quantity": 100, "fulfilment_warehouse_id": "BLR", "due_date": "2026-11-29", "promised_date": "2026-11-29", "status": "at_risk" }],
  "lanes": [{ "id": "MYS-BLR", "from_warehouse_id": "MYS", "to_warehouse_id": "BLR", "cost_per_unit": 40, "transit_days": 1 }],
  "transfers": [],
  "vehicles": [{ "id": "VEH-07", "home_warehouse_id": "MYS", "status": "idle" }]
}
```

`available` and `incoming` are computed by the inventory service on each request.

### `GET /inventory/availability?product_id=CU-450`

Returns the `inventory` array above for one product plus `total_available`.

## 4. Tasks

### `POST /tasks`

```json
{ "title": "SHP-1001 delay", "goal": "Investigate the delay of SHP-1001 and recommend how to fulfil the affected orders.", "subject_shipment_id": "SHP-1001", "mode": "collaborative" }
```

`mode` is `collaborative`, `baseline` or `baseline_info`. `201` returns the task state (below) with `status: "active"` and `revision: 1`.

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
  "agent_mode": "llm",
  "active_run": null,
  "constraints": [
    { "id": "c1", "type": "reserve_stock", "params": { "product_id": "CU-450", "customer_id": "CUST-APEX", "quantity": 100, "warehouse_id": "BLR" }, "status": "active", "source": "human_direct", "source_text": null, "added_at_revision": 2 }
  ],
  "findings": [
    { "activity_id": "a1", "tool": "get_shipment", "summary": "SHP-1001 delayed, new ETA Day 5", "run_id": "r1", "reused": true }
  ],
  "current_plan": { "...": "plan version, see section 5" },
  "plan_versions": [{ "version": 1, "status": "superseded", "task_revision": 2 }, { "version": 2, "status": "current", "task_revision": 3 }],
  "open_question": null,
  "pending_approval": null,
  "last_event_seq": 41
}
```

### `POST /tasks/{id}/constraints`

```json
{ "expected_revision": 1, "type": "reserve_stock", "params": { "product_id": "CU-450", "customer_id": "CUST-APEX", "quantity": 100, "warehouse_id": "BLR" } }
```

`200`:

```json
{ "revision": 2, "constraint_id": "c1", "superseded_run_id": "r1", "new_run_id": "r2", "invalidated_approval_id": null }
```

Optional fields: `source` (`human_direct`, the default, or `human_message` when applying a confirmed draft) and `source_text` (the original typed text, required with `human_message`). In `baseline` and `baseline_info` tasks the constraint endpoints and `/constraints/parse` return `409 invalid_transition`.

`params` per type:

| Type | `params` |
|---|---|
| `reserve_stock` | `product_id`, `customer_id`, `quantity` (>0), `warehouse_id` |
| `allow_transfer` | `from_warehouse_id`, `to_warehouse_id` |
| `transport_budget` | `max_cost` (>=0), `currency` (`INR`) |
| `exclude_warehouse` | `warehouse_id` |
| `customer_priority` | `customer_id`, `priority` (1 to 5) |

`PATCH` takes `{ "expected_revision", "params" }`. `DELETE` takes `expected_revision` as a query parameter. Both return the same response shape.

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

Baseline modes only. In `collaborative` tasks this returns `409 invalid_transition`; use the parse endpoint.

```json
{ "expected_revision": 2, "text": "Consider moving stock from Mysuru to Bengaluru but keep transport under 4800 rupees." }
```

`202`:

```json
{ "revision": 3, "interpretation": "pending" }
```

While a run is active this returns `409 invalid_transition`. When idle, the message is interpreted and applied directly. The outcome arrives as events: `constraint.added` (with `source_text`) followed by `run.started`, or `message.agent` asking a clarifying question with no state change.

### `POST /tasks/{id}/questions/{qid}/answer`

```json
{ "expected_revision": 2, "choice_id": "lane:MYS-BLR", "extra_constraints": [{ "type": "transport_budget", "params": { "max_cost": 4800, "currency": "INR" } }], "note": "Mysuru only." }
```

The choice's `adds_constraints` and any `extra_constraints` are applied together in one revision. Response as for adding a constraint, with `constraint_ids` as an array.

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
  "changes": { "constraints_added": ["c2", "c3"], "options_added": ["A", "B"], "options_removed": ["HOLD"], "orders": [{ "order_id": "ORD-2001", "before": "unfulfilled", "after": "on_time" }] },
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
| `task.created` | human | `title`, `goal`, `mode` |
| `task.status_changed` | system | `from`, `to`, `reason` |
| `run.started` | system | `run_id`, `kind`, `base_revision`, `agent_mode`, `reused_activity_ids` |
| `run.superseded` / `run.cancelled` / `run.completed` / `run.failed` | system | `run_id`, `reason` |
| `activity.started` | agent | `activity_id`, `tool`, `input`, `label` |
| `activity.completed` | agent | `activity_id`, `summary`, `result` |
| `activity.discarded` / `activity.failed` | system | `activity_id`, `reason` |
| `stale_result.discarded` | system | `run_id`, `attempted` |
| `message.human` | human | `text` (baseline modes) |
| `message.agent` | agent | `text` |
| `explanation.rejected` | system | `run_id`, `reason`, `offending_figures` |
| `constraint.added` / `constraint.updated` / `constraint.removed` | human | `constraint` (full object) |
| `question.asked` | agent | `question` (full object) |
| `question.answered` / `question.superseded` | human / system | `question_id`, `answer` |
| `plan.published` | agent | `version`, `has_compliant_option`, `option_ids` |
| `plan.option_selected` / `plan.option_rejected` | human | `version`, `option_id`, `reason` |
| `approval.requested` | system | `approval_id`, `version`, `option_id` |
| `approval.approved` / `approval.rejected` | human | `approval_id`, `reason` |
| `approval.invalidated` | system | `approval_id`, `reason` |
| `action.executed` / `action.failed` | system | `execution_id`, `action_type`, `summary` |

**Frontend handling:** append every event to the timeline. On any event except `activity.*` and `message.*`, refetch `GET /tasks/{id}`. On `action.executed`, also refetch `/operations/snapshot`.

## 7. Metrics and admin

### `GET /tasks/{id}/metrics`

Computed from `task_events`. Definitions are in the [evaluation plan](EVALUATION_PLAN.md#4-metrics).

```json
{ "task_id": "t1", "mode": "collaborative", "completed": true, "completion_seconds": 214, "human_inputs": 4, "rework_cycles": 0, "interventions_during_run": 1, "replanning_latency_ms": [2310, 1980], "final_plan_compliant": true, "invalid_action_attempts": 0, "stale_results_discarded": 1, "findings_reused": 3, "explanations_rejected": 0 }
```

The values above illustrate the shape only. They are not measurements.

### `POST /admin/reset-demo`

Cancels active runs, deletes all task rows, and restores operational tables to the chosen scenario (`S1` or `S2`, default `S1`; see the [data model](DATA_MODEL.md#7-seed-scenario)). Returns `{ "reset": true, "scenario": "S1", "day0": "..." }`.

### `GET /tasks/{id}/export`

Returns `{ "task": ..., "events": [...], "metrics": {...}, "agent_mode": ..., "model": ..., "step_min_duration_ms": ... }` for the evaluation record.
