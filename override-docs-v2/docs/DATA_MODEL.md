# Data Model

Database: Supabase Postgres. Schema lives in `backend/db/schema.sql`; seed data in `backend/db/seed.py`.

Related: [Architecture](ARCHITECTURE.md) · [Agent interaction model](AGENT_INTERACTION_MODEL.md)

## 1. Conventions

- Operational entities use readable **text primary keys** (`BLR`, `ORD-2001`). Task entities use `uuid`.
- Timestamps are `timestamptz`, default `now()`.
- Scenario dates are stored as dates computed at seed time from the seed day. This document calls the seed day **Day 0**.
- Money is `numeric(12,2)` in INR.
- Row Level Security is enabled on every table with no policies for `anon` or `authenticated`. Only the backend connects.
- All operational data is simulated.
- A reset loads exactly one scenario (S1 or S2, sections 7 and 8). Both use the same tables.

## 2. Relationships

```mermaid
erDiagram
  profiles ||--o{ tasks : creates
  warehouses ||--o{ inventory_records : holds
  products ||--o{ inventory_records : stocked_as
  customers ||--o{ customer_orders : places
  warehouses ||--o{ customer_orders : fulfils
  shipments ||--o{ customer_orders : supplies
  warehouses ||--o{ transfer_lanes : origin
  transfer_lanes ||--o{ stock_transfers : used_by
  vehicles ||--o{ stock_transfers : carries
  vehicles ||--o{ parcels : carries
  shipments ||--o{ parcels : includes
  products ||--o{ parcels : shipped_as
  customer_orders ||--o{ order_allocations : allocated_by
  tasks ||--o{ task_constraints : has
  tasks ||--o{ agent_runs : has
  agent_runs ||--o{ agent_activities : performs
  tasks ||--o{ agent_questions : has
  tasks ||--o{ plan_versions : has
  plan_versions ||--o{ approvals : selected_into
  approvals ||--o{ action_executions : authorises
  tasks ||--o{ task_events : logs
```

## 3. Identity

### `profiles`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid PK | Equals the Supabase Auth user id |
| `full_name` | text | |
| `role` | text | `operations_manager` or `viewer` |
| `created_at` | timestamptz | |

## 4. Operational tables

### `warehouses`

| Column | Type | Notes |
|---|---|---|
| `id` | text PK | `BLR`, `MYS`, `MAA` |
| `name` | text | |
| `city` | text | |
| `lat`, `lng` | double precision | |

### `products`

| Column | Type | Notes |
|---|---|---|
| `id` | text PK | `CU-450` |
| `name` | text | |
| `unit` | text | `unit` |

### `inventory_records`

| Column | Type | Notes |
|---|---|---|
| `warehouse_id` | text FK | PK part |
| `product_id` | text FK | PK part |
| `on_hand` | integer | `>= 0` |
| `reserved` | integer | `>= 0`, committed to existing orders |
| `blocked` | integer | `>= 0`, for example held for inspection |
| `last_verified_at` | timestamptz | Used for staleness flags |

Check: `reserved + blocked <= on_hand`. **Available is never stored.** It is always computed as `on_hand - reserved - blocked`. Incoming stock is derived from `shipments` and `stock_transfers` that are not yet received.

### `customers`

| Column | Type | Notes |
|---|---|---|
| `id` | text PK | `CUST-APEX` |
| `name` | text | |
| `priority` | integer | Default `1`. Higher is more important. All seeded customers are `1`: the contractual priority of Apex Motors is deliberately absent from the data. |
| `lat`, `lng` | double precision | |

### `customer_orders`

| Column | Type | Notes |
|---|---|---|
| `id` | text PK | `ORD-2001` |
| `customer_id` | text FK | |
| `product_id` | text FK | One product per order (MVP) |
| `quantity` | integer | `> 0` |
| `fulfilment_warehouse_id` | text FK | |
| `depends_on_shipment_id` | text FK null | Shipment whose stock this order was planned against |
| `due_date` | date | |
| `promised_date` | date | Updated when rescheduled |
| `status` | text | `pending`, `at_risk`, `allocated`, `delayed`, `fulfilled` |

### `shipments`

| Column | Type | Notes |
|---|---|---|
| `id` | text PK | `SHP-1001` |
| `product_id` | text FK | One product per shipment (MVP) |
| `quantity` | integer | |
| `origin_name` | text | |
| `origin_lat`, `origin_lng` | double precision | |
| `destination_warehouse_id` | text FK | |
| `status` | text | `in_transit`, `delayed`, `received` |
| `original_eta`, `current_eta` | date | |
| `delay_reason` | text null | |
| `position_lat`, `position_lng` | double precision null | Simulated position |

### `vehicles`

| Column | Type | Notes |
|---|---|---|
| `id` | text PK | `VEH-07` |
| `type` | text | `truck` |
| `capacity_units` | integer | Informational in the MVP |
| `home_warehouse_id` | text FK | |
| `status` | text | `idle`, `assigned`, `in_transit` |

### `parcels`

| Column | Type | Notes |
|---|---|---|
| `id` | text PK | `PCL-4001` |
| `description` | text | Cargo description |
| `product_id` | text FK null | References `products(id)` |
| `quantity` | integer | `> 0` (default `1`) |
| `transport_mode` | text | CHECK IN (`'road'`, `'rail'`, `'air'`, `'sea'`); API accepts `truck`->`road`, `maritime`->`sea` |
| `status` | text | CHECK IN (`'in_transit'`, `'delayed'`, `'at_hub'`, `'delivered'`) |
| `origin_name` | text | |
| `origin_lat`, `origin_lng` | double precision | |
| `destination_name` | text | |
| `destination_lat`, `destination_lng` | double precision | |
| `current_location_name` | text | |
| `position_lat`, `position_lng` | double precision | Simulated current coordinates |
| `vehicle_id` | text FK null | References `vehicles(id)` |
| `shipment_id` | text FK null | References `shipments(id)` |
| `eta` | text | Display ETA (e.g., `Day 3`) |
| `updated_at` | timestamptz | |

### `transfer_lanes`

| Column | Type | Notes |
|---|---|---|
| `id` | text PK | `MYS-BLR` |
| `from_warehouse_id`, `to_warehouse_id` | text FK | Unique pair |
| `cost_per_unit` | numeric(12,2) | Linear cost model |
| `transit_days` | integer | Planning estimate |
| `distance_km` | integer | Informational |

### `stock_transfers`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid PK | |
| `lane_id` | text FK | |
| `product_id` | text FK | |
| `quantity` | integer | |
| `cost` | numeric(12,2) | |
| `vehicle_id` | text FK null | |
| `status` | text | `in_transit`, `received` |
| `eta` | date | |
| `approval_id` | uuid FK | The approval that authorised it |
| `created_at` | timestamptz | |

### `order_allocations`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid PK | |
| `order_id` | text FK | |
| `source_type` | text | `on_hand`, `transfer`, `shipment` |
| `source_ref` | text | Warehouse id, transfer id or shipment id |
| `quantity` | integer | |
| `approval_id` | uuid FK | |

## 5. Task tables

### `tasks`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid PK | |
| `title` | text | |
| `goal` | text | The human's original request |
| `subject_shipment_id` | text FK | |
| `mode` | text | `collaborative`, `baseline` or `baseline_info` |
| `status` | text | See [task lifecycle](AGENT_INTERACTION_MODEL.md#2-task-lifecycle) |
| `revision` | integer | Starts at 1 |
| `active_run_id` | uuid null | |
| `investigation_complete` | boolean | True once all investigation findings exist |
| `created_by` | uuid FK profiles | |
| `created_at`, `updated_at` | timestamptz | |

### `task_constraints`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid PK | |
| `task_id` | uuid FK | |
| `type` | text | See [constraints](AGENT_INTERACTION_MODEL.md#6-constraints) |
| `params` | jsonb | Validated against the type's schema |
| `status` | text | `active` or `removed` |
| `source` | text | `human_direct`, `human_message` (a typed instruction the human confirmed as a draft), `question_answer` |
| `source_text` | text null | Original message when interpreted |
| `added_at_revision` | integer | |
| `removed_at_revision` | integer null | |
| `created_by` | uuid FK | |
| `created_at` | timestamptz | |

Rows are never deleted or overwritten. An update is stored as a removal plus a new row.

### `agent_runs`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid PK | |
| `task_id` | uuid FK | |
| `kind` | text | `investigate` or `replan` |
| `base_revision` | integer | |
| `status` | text | `running`, `completed`, `superseded`, `cancelled`, `failed` |
| `trigger` | jsonb | What started the run (event seq and type) |
| `agent_mode` | text | `llm` or `scripted` |
| `error` | text null | |
| `started_at`, `ended_at` | timestamptz | |

### `agent_activities`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid PK | |
| `run_id` | uuid FK | |
| `task_id` | uuid FK | Denormalised for queries |
| `tool` | text | Tool name |
| `input` | jsonb | |
| `result` | jsonb null | The finding |
| `summary` | text null | One line for the timeline |
| `status` | text | `running`, `completed`, `discarded`, `failed` |
| `started_at`, `ended_at` | timestamptz | |

### `agent_questions`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid PK | |
| `task_id` | uuid FK | |
| `run_id` | uuid FK | |
| `kind` | text | `no_compliant_option` (the field is kept for future kinds) |
| `prompt` | text | Agent wording |
| `choices` | jsonb | Backend-generated; each choice has `id`, `label`, `facts`, `adds_constraints` |
| `status` | text | `open`, `answered`, `superseded` |
| `answer` | jsonb null | |
| `answered_by` | uuid null | |
| `created_at`, `answered_at` | timestamptz | |

### `plan_versions`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid PK | |
| `task_id` | uuid FK | |
| `version` | integer | Unique per task |
| `task_revision` | integer | |
| `run_id` | uuid FK | |
| `constraint_ids` | jsonb | Active constraint id array (`NOT NULL DEFAULT '[]'::jsonb`) |
| `result` | jsonb | Planner output, unchanged ([shape](API_CONTRACTS.md#5-plan-result)) |
| `explanation` | text | Agent prose, or the template if the explanation guard rejected it |
| `explanation_source` | text | `llm` or `template` |
| `changes` | jsonb null | Diff against the previous version |
| `rejected_options` | jsonb | `[{option_id, reason, by, at}]` |
| `status` | text | `current` or `superseded` |
| `created_at` | timestamptz | |

Rows are immutable except `status` and `rejected_options`.

### `approvals`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid PK | |
| `task_id` | uuid FK | |
| `plan_version_id` | uuid FK | |
| `option_id` | text | |
| `task_revision` | integer | Must match the task at decision time |
| `proposed_actions` | jsonb | Derived deterministically from the option |
| `payload_hash` | text | SHA-256 of the canonical JSON of `proposed_actions`. Recomputed from the stored option at decision time and at execution. |
| `status` | text | `pending`, `approved`, `rejected`, `invalidated` |
| `requested_by` | uuid FK | Who selected the option |
| `decided_by` | uuid null | |
| `decision_reason` | text null | |
| `created_at`, `decided_at` | timestamptz | |

### `action_executions`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid PK | |
| `approval_id` | uuid FK | |
| `task_id` | uuid FK | |
| `action_type` | text | `create_stock_transfer`, `allocate_order`, `reschedule_order` |
| `payload` | jsonb | |
| `before_state`, `after_state` | jsonb | Affected rows before and after |
| `status` | text | `executed` or `failed` |
| `executed_at` | timestamptz | |

### `task_events`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid PK | |
| `task_id` | uuid FK | |
| `seq` | integer | Unique per task, assigned under the task row lock |
| `type` | text | See [event types](API_CONTRACTS.md#6-task-events) |
| `actor` | text | `human`, `agent`, `system` |
| `actor_id` | uuid null | Profile id for human events |
| `revision` | integer | Task revision at the time |
| `run_id` | uuid null | |
| `payload` | jsonb | |
| `created_at` | timestamptz | |

Append-only. No updates or deletes.

## 6. Indexes

- `task_events (task_id, seq)` unique.
- `plan_versions (task_id, version)` unique.
- `agent_activities (task_id, status)`.
- `task_constraints (task_id, status)`.
- Partial unique index on `approvals (task_id) where status = 'pending'`.
- `parcels (transport_mode, status)`.

## 7. Seed scenario

This section is scenario **S1** (Bengaluru), used for the demo and evaluation task 1. Scenario **S2** (Chennai, evaluation task 2) is in [section 8](#8-scenario-s2-chennai).

### Warehouses and inventory for `CU-450` (Compressor Unit CU-450)

| Warehouse | On hand | Reserved | Blocked | **Available** | Incoming |
|---|---|---|---|---|---|
| `BLR` Bengaluru (12.9716, 77.5946) | 120 | 60 | 10 | **50** | 150 (`SHP-1001`, delayed) |
| `MYS` Mysuru (12.2958, 76.6394) | 200 | 40 | 0 | **160** | 0 |
| `MAA` Chennai (13.0827, 80.2707) | 90 | 30 | 20 | **40** | 0 |

### Shipment

`SHP-1001`: 150 units of `CU-450`, Pune supplier (18.5204, 73.8567) to `BLR`. Original ETA Day 1, current ETA **Day 5**, status `delayed`, reason "vehicle breakdown" (simulated).

### Affected orders (all fulfilled from `BLR`, all depend on `SHP-1001`)

| Order | Customer | Quantity | Due |
|---|---|---|---|
| `ORD-2001` | Apex Motors (`CUST-APEX`) | 100 | Day 2 |
| `ORD-2002` | Kaveri Retail (`CUST-KAVERI`) | 50 | Day 2 |
| `ORD-2003` | Nandi Engineering (`CUST-NANDI`) | 30 | Day 3 |
| `ORD-2004` | Southline Traders (`CUST-SOUTHLINE`) | 20 | Day 3 |

Total demand 200. Planned supply was 50 available + 150 incoming. After the delay, the on-time shortage at `BLR` is **150 units**.

### Transfer lanes

| Lane | Cost per unit | Transit |
|---|---|---|
| `MYS-BLR` | ₹40 | 1 day |
| `MAA-BLR` | ₹90 | 2 days |

### Expected planner results (encode these as tests)

**No human constraints** (what the baseline returns first): no lanes are enabled, so only 50 units at `BLR` can be used. `ORD-2001` (100) does not fit; `ORD-2002` (50) is allocated. Apex Motors is left short. This shows why the human's context matters.

**Plan v1: reserve 100 units for Apex Motors at `BLR`.** The 50 available units are held for Apex. The reservation is unmet by 50. No order can be fulfilled on time. **No compliant option**, so the agent must ask.

**Plan v2: add `allow_transfer` MYS to BLR and `transport_budget` ₹4,800.** The budget allows at most 120 units (120 × ₹40).

| | Option A: maximum coverage | Option B: minimum cost |
|---|---|---|
| Transfer | 120 units, ₹4,800, arrives Day 1 | 50 units, ₹2,000, arrives Day 1 |
| `ORD-2001` Apex (100) | On time: 50 on hand + 50 transfer | On time: 50 on hand + 50 transfer |
| `ORD-2002` Kaveri (50) | On time: transfer | Delayed to Day 5 (3 days late) |
| `ORD-2003` Nandi (30) | Delayed to Day 5 (2 days late) | Delayed to Day 5 (2 days late) |
| `ORD-2004` Southline (20) | On time: transfer | Delayed to Day 5 (2 days late) |
| Orders on time | 3 of 4 | 1 of 4 |
| `MYS` available after | 40 | 110 |
| Compliant | Yes | Yes |

In Option A, after Apex takes 100 of the 170 units, 70 remain. `ORD-2002` (50) fits, `ORD-2003` (30) does not, `ORD-2004` (20) does.

**Relaxation reported with v2:** full on-time coverage needs 150 units transferred, costing ₹6,000, which is ₹1,200 over the budget.

### State after approving Option A

| Warehouse | On hand | Reserved | Blocked | Available |
|---|---|---|---|---|
| `BLR` | 120 | 110 | 10 | 0 |
| `MYS` | 80 | 40 | 0 | 40 |
| `MAA` | 90 | 30 | 20 | 40 |

One `stock_transfers` row (120 units, `in_transit`, ETA Day 1, vehicle `VEH-07`). Orders `ORD-2001`, `ORD-2002`, `ORD-2004` become `allocated`. `ORD-2003` becomes `delayed` with `promised_date` Day 5.

### Other seed rows

- Vehicles: `VEH-07` (truck, home `MYS`, idle), `VEH-03` (truck, home `BLR`, idle), `VEH-11` (truck, carrying `SHP-1001`, in transit).
- Simulated parcels (S1): seeded across all four canonical transport modes (`road`, `rail`, `air`, `sea`) — e.g. `PCL-4001` (`road`, Pune Hub -> Bengaluru DC, near Chitradurga), `PCL-4002` (`rail`, Secunderabad Rail Yard -> Bengaluru DC, near Anantapur), `PCL-4003` (`air`, Mumbai Air Cargo -> Bengaluru Kempegowda, in flight), `PCL-4004` (`sea`, Kochi Port -> Chennai Port, off Tuticorin coast) — so all four transport modes are immediately visible and searchable on `/logistics/map`.
- Profiles: `db/seed.py` explicitly preserves existing `profiles` rows and does not insert auth users; `operations_manager` / `viewer` profiles are provisioned via Supabase Auth setup or test fixtures.

## 8. Scenario S2 (Chennai)

Evaluation task 2. Same structure as S1 with different entities and numbers, so a participant's second task is not a repeat. **Status: seeded in `backend/db/seed.py` and verified by `pytest` (`tests/test_phase1_operations.py` and `tests/test_phase8_hardening_and_e2e.py`).** Also seeds S2 simulated parcels across all four transport modes (`road`, `rail`, `air`, `sea`).

### Warehouses and inventory for `PV-220` (Pump Valve PV-220)

| Warehouse | On hand | Reserved | Blocked | **Available** | Incoming |
|---|---|---|---|---|---|
| `MAA` Chennai | 100 | 40 | 10 | **50** | 130 (`SHP-1002`, delayed) |
| `BLR` Bengaluru | 180 | 50 | 0 | **130** | 0 |
| `MYS` Mysuru | 80 | 30 | 10 | **40** | 0 |

### Shipment

`SHP-1002`: 130 units of `PV-220`, Coimbatore supplier (11.0168, 76.9558) to `MAA`. Original ETA Day 1, current ETA **Day 5**, status `delayed`, reason "vehicle breakdown" (simulated).

### Affected orders (all fulfilled from `MAA`, all depend on `SHP-1002`)

| Order | Customer | Quantity | Due |
|---|---|---|---|
| `ORD-3001` | Marina Motors (`CUST-MARINA`) | 90 | Day 2 |
| `ORD-3002` | Adyar Retail (`CUST-ADYAR`) | 40 | Day 2 |
| `ORD-3003` | Ennore Engineering (`CUST-ENNORE`) | 30 | Day 3 |
| `ORD-3004` | Perungudi Traders (`CUST-PERUNGUDI`) | 20 | Day 3 |

Total demand 180. Planned supply was 50 available + 130 incoming. After the delay, the on-time shortage at `MAA` is **130 units**. All seeded customers have priority `1`.

### Transfer lanes

| Lane | Cost per unit | Transit |
|---|---|---|
| `BLR-MAA` | ₹60 | 1 day |
| `MYS-MAA` | ₹110 | 2 days |

### Vehicles

`VEH-21` (truck, home `BLR`, idle), `VEH-22` (truck, home `MYS`, idle), `VEH-23` (truck, carrying `SHP-1002`, in transit).

### Expected planner results (encode these as tests)

**No human constraints:** no lanes enabled, only 50 units at `MAA`. `ORD-3001` (90) does not fit; `ORD-3002` (40) is allocated; 10 units remain and fit nothing. Marina Motors is left short.

**Plan v1: reserve 90 units for Marina Motors at `MAA`.** The 50 available units are held for Marina. The reservation is unmet by 40. **No compliant option**, so the agent must ask. Question choices: `BLR-MAA` lane (130 available, ₹60 per unit, 1 day), `MYS-MAA` lane (40 available, ₹110 per unit, 2 days), wait for the shipment.

**Plan v2: add `allow_transfer` BLR to MAA and `transport_budget` ₹6,000.** The budget allows at most 100 units (100 × ₹60).

| | Option A: maximum coverage | Option B: minimum cost |
|---|---|---|
| Transfer | 100 units, ₹6,000, arrives Day 1 | 40 units, ₹2,400, arrives Day 1 |
| `ORD-3001` Marina (90) | On time: 50 on hand + 40 transfer | On time: 50 on hand + 40 transfer |
| `ORD-3002` Adyar (40) | On time: transfer | Delayed to Day 5 (3 days late) |
| `ORD-3003` Ennore (30) | Delayed to Day 5 (2 days late) | Delayed to Day 5 (2 days late) |
| `ORD-3004` Perungudi (20) | On time: transfer | Delayed to Day 5 (2 days late) |
| Orders on time | 3 of 4 | 1 of 4 |
| `BLR` available after | 30 | 90 |
| `MAA` available after | 0 | 0 |
| Compliant | Yes | Yes |

In Option A, after Marina takes 90 of the 150 units, 60 remain. `ORD-3002` (40) fits, `ORD-3003` (30) does not, `ORD-3004` (20) does.

**Relaxation reported with v2:** full on-time coverage needs 130 units transferred, costing ₹7,800, which is ₹1,800 over the budget. (`BLR` has exactly 130 available, so the source can supply it.)

### State after approving Option A

| Warehouse | On hand | Reserved | Blocked | Available |
|---|---|---|---|---|
| `MAA` | 100 | 90 | 10 | 0 |
| `BLR` | 80 | 50 | 0 | 30 |
| `MYS` | 80 | 30 | 10 | 40 |

One `stock_transfers` row (100 units, `in_transit`, ETA Day 1, vehicle `VEH-21`). Orders `ORD-3001`, `ORD-3002`, `ORD-3004` become `allocated`. `ORD-3003` becomes `delayed` with `promised_date` Day 5.

`MAA` reserved rises by the 50 on-hand units allocated to `ORD-3001`; the 40 + 40 + 20 transferred units arrive in transit and are not yet on hand, as in S1.
