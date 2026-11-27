# Architecture

Related: [Agent interaction model](AGENT_INTERACTION_MODEL.md) · [Data model](DATA_MODEL.md) · [API contracts](API_CONTRACTS.md) · [Rules](RULES.md)

## 1. System overview

OVERRIDE is two deployable units and one managed database.

```mermaid
flowchart TB
  subgraph Browser
    UI[React 7-Destination Platform]
  end
  subgraph FastAPI["FastAPI process (single worker)"]
    ROUTES[API routes]
    COLLAB[Collaboration engine]
    BUS[Event bus]
    RUNNER[Agent runner]
    ORCH[Agent orchestrator]
    INTERP[Instruction interpreter]
    INV[Inventory service]
    PLAN[Planning service]
    EXEC[Execution service]
  end
  LLM[(OpenAI-compatible LLM)]
  DB[(Supabase Postgres)]
  AUTH[Supabase Auth]

  UI -- "REST + bearer token" --> ROUTES
  ROUTES -- "SSE" --> UI
  UI -- "sign in" --> AUTH
  ROUTES --> COLLAB
  COLLAB --> RUNNER
  COLLAB --> EXEC
  COLLAB --> BUS
  BUS --> ROUTES
  RUNNER --> ORCH
  ROUTES --> INTERP
  ORCH --> LLM
  INTERP --> LLM
  ORCH -- "tools" --> INV
  ORCH -- "tools" --> PLAN
  ORCH -- "run-guarded writes" --> COLLAB
  PLAN --> INV
  INV --> DB
  PLAN --> DB
  COLLAB --> DB
  EXEC --> DB
```

## 2. Component responsibilities

| Component | Module | Responsibility | Must not |
|---|---|---|---|
| **React 7-destination platform** | `frontend/src` | Render 7 destinations (`/overview`, `/workspace`, `/logistics/map`, `/inventory`, `/shipments` & `/orders`, `/approvals`, `/activity`) + Settings drawer, 4-mode simulated parcel map + lookup/add/highlight, 12 workspace components, 3D logistics assets (`@react-three/fiber` + isometric SVGs), and consume SSE; use `zustand` strictly for ephemeral UI/map highlight state | Compute inventory or plan figures; duplicate TanStack Query server state; write to Supabase tables; persist task state in `localStorage` |
| **API routes** | `backend/app/api` | Authentication, request validation, mapping HTTP to services (including `parcels`, global `/approvals`, `/activity`, `/settings`) | Contain business logic |
| **Collaboration engine** | `services/collaboration.py` | Owns task state: status transitions, `revision`, constraints, questions, plan versions, approvals, event log. The only writer of task tables. | Call the LLM |
| **Agent runner** | `services/runner.py` | Holds one asyncio task per active agent run; starts, cancels and supersedes runs | Persist anything itself |
| **Agent orchestrator** | `services/agent/orchestrator.py` | Runs the tool-calling loop; records activities; submits outputs through the collaboration engine | Write to operational tables; pass constraints to the planner |
| **Instruction interpreter** | `services/agent/interpreter.py` | Converts typed text into validated constraint drafts with resolved assumptions, or a list of ambiguities. Called by the parse endpoint. | Apply constraints, change task state or supersede a run |
| **Explanation guard** | `services/agent/explanation_check.py` | Rejects agent prose containing a figure that is not in the run's results; substitutes the template | Edit or correct figures |
| **Hashing** | `services/hashing.py` | One canonical-JSON SHA-256 function for approval payloads | Be duplicated elsewhere |
| **Inventory service** | `services/inventory.py` | Deterministic availability, shortage and affected-order calculations | Depend on the LLM |
| **Planning service** | `services/planning.py` | Deterministic option generation from current inventory and the task's active constraints read from the database | Accept constraints from the LLM |
| **Execution service** | `services/execution.py` | Revalidates and applies approved actions to simulated operational records in one transaction | Run without a valid approval |
| **Event bus** | `services/events.py` | In-process publish/subscribe of persisted task events to SSE connections | Be the source of truth (the database is) |

## 3. Key flows

### 3.1 Task creation and investigation

```mermaid
sequenceDiagram
  participant H as Human (UI)
  participant A as API
  participant C as Collaboration engine
  participant R as Runner
  participant O as Orchestrator
  participant T as Inventory / Planning
  H->>A: POST /tasks
  A->>C: create_task
  C->>R: start_run(task, base_revision=1)
  A-->>H: 201 task
  H->>A: GET /tasks/{id}/events (SSE)
  loop each tool call
    O->>C: activity.started
    O->>T: tool call
    T-->>O: structured result
    O->>C: activity.completed (guarded)
    C-->>H: SSE events
  end
  O->>C: publish plan or ask question (guarded)
  C-->>H: plan.published / question.asked
```

### 3.2 Human intervention during an active run

```mermaid
sequenceDiagram
  participant H as Human (UI)
  participant C as Collaboration engine
  participant DB as Postgres
  participant R as Runner
  participant O1 as Run 1 (in flight)
  participant O2 as Run 2
  H->>C: POST /tasks/{id}/constraints (expected_revision=1)
  C->>DB: BEGIN; lock task row
  C->>DB: insert constraint; revision=2; run 1 superseded; create run 2; append events
  C->>DB: COMMIT
  C->>R: cancel(run 1)
  R--xO1: CancelledError at next await
  C->>R: start_run(run 2, base_revision=2)
  C-->>H: 200 + SSE constraint.added, run.superseded, run.started
  Note over O1,DB: Any late write from run 1 fails the guard and is logged as stale_result.discarded
  O2->>DB: load task context (constraints, reusable findings)
  O2->>C: publish plan v(n+1)
```

The database commit happens **before** the asyncio cancellation. From the moment of the commit, run 1 can no longer write, whether or not its coroutine has stopped yet. Full rules: [Agent interaction model, section 5](AGENT_INTERACTION_MODEL.md#5-what-happens-when-the-human-interrupts).

### 3.3 Approval and execution

```mermaid
sequenceDiagram
  participant H as Human (UI)
  participant C as Collaboration engine
  participant E as Execution service
  participant DB as Postgres
  H->>C: select option A of plan v2
  C->>DB: create approval (pending, bound to plan version, revision and payload hash)
  H->>C: approve
  C->>E: execute(approval)
  E->>DB: BEGIN; lock inventory rows
  E->>E: revalidate stock, lane, budget, revision, payload hash
  E->>DB: apply actions; write action_executions
  E->>DB: COMMIT
  C-->>H: SSE action.executed, task.status_changed (completed)
```

## 4. AI orchestration

- **Two model uses, both server-side.** The *orchestrator* runs a tool-calling loop. The *interpreter* makes a single structured-output call to parse typed text into constraint drafts. Its output is shown to the human as a draft; it never reaches the task on its own.
- **Tools are read-only or compute-only.** The complete list is in the [interaction model](AGENT_INTERACTION_MODEL.md#3-agent-run-and-activity-lifecycle). There is no tool that writes operational data or approves anything.
- **Constraints never pass through the model on the way to the planner.** `generate_plan_options` takes no constraint arguments. The planning service loads active constraints for the task from the database.
- **The model writes prose only.** Plan figures shown in the UI are rendered from the planner's structured output. The model contributes the explanation text and the wording of questions. The explanation guard rejects any prose that contains a figure not present in the run's tool results and substitutes the template (must-have, numeric form).
- **Provider-agnostic OpenAI-compatible HTTP client.** The orchestrator and interpreter depend on the `LLMClient` protocol (`run_with_tools`, `structured_output`) implemented by `OpenAICompatibleLLMClient` over `httpx` in `services/agent/llm.py`, configured via `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, and `LLM_BASE_URL` in `config.py` (defaults: `openai` / `gpt-4o-mini`). No third-party agent framework (such as Pydantic AI) is used.
- **Scripted mode.** `AGENT_MODE=scripted` replaces the LLM with a fixed tool sequence and templated explanations. It uses the same runner, guards and events, so interruption behaves identically. It is for tests and the labelled demo fallback only: it starts only when `ALLOW_SCRIPTED_AGENT=true` (default false), the UI shows a "Scripted agent" label, the run records `agent_mode`, and its runs are excluded from evaluation results.
- **Pacing.** `AGENT_STEP_MIN_DURATION_MS` defaults to 0. Only the demo and evaluation environment files set it.

## 5. Planning service

Pure functions over three inputs: inventory snapshot, affected orders, active constraints.

1. Compute available stock per warehouse (inventory service).
2. Apply `exclude_warehouse`, then hold stock for `reserve_stock` constraints.
3. Sort remaining orders by customer priority (descending), due day (ascending), order id.
4. Determine transferable stock on lanes enabled by `allow_transfer`, capped by `transport_budget`.
5. Generate options with two strategies: `max_coverage` (most on-time units within all constraints, cheapest on ties) and `min_cost` (meet reservations only, at the lowest transfer cost). Identical options are merged.
6. For each binding constraint, compute the smallest relaxation that gives full coverage.
7. Mark every option `compliant` or list its `violations`.

The data set is small, so exhaustive enumeration is sufficient. No solver is used. Expected outputs for the seed scenario are in the [data model](DATA_MODEL.md#7-seed-scenario) and are verified in backend `pytest` suites.

## 6. Live updates

- Each task has an append-only `task_events` table with a per-task sequence number `seq`.
- `GET /tasks/{id}/events` is an SSE stream. On connect it replays events after `Last-Event-ID` (or `after_seq`) from the database, then forwards new events from the in-process bus.
- The frontend uses a fetch-based SSE client so it can send the `Authorization` header.
- **Constraint:** the bus is in-process, so the backend must run as **one worker**. Scaling out would need Postgres `LISTEN/NOTIFY` or a broker. This is documented as a known limitation, not hidden.

## 7. Security boundaries

| Boundary | Rule |
|---|---|
| Browser to database | Not allowed. Row Level Security is enabled on every table with no policies for the `anon` and `authenticated` roles. The Supabase client in the browser is used for sign-in only. |
| Browser to API | Every request carries a Supabase access token. FastAPI verifies signature, expiry and audience against the project's signing keys (`HS256` / `JWKS`), then loads the user's role from `profiles`. |
| API to database | FastAPI connects with a server-side Postgres credential that is never sent to the browser. |
| LLM to data | The model sees tool results only. It has no database access and no write tools. |
| Approval | Only users with role `operations_manager` can approve (or create simulated parcels / reset demo). Checked server-side. The server derives the actions from the stored plan option and compares their hash with the approval's `payload_hash`; it never executes a payload sent by the client. |
| Secrets | LLM and database credentials exist only in backend environment variables. |

## 8. Repository layout

```
override/
  README.md
  memory.md
  frontend-memory.md
  override-docs-v2/docs/
  backend/
    pyproject.toml
    app/
      main.py  config.py  auth.py  errors.py
      api/        operations.py  inventory.py  parcels.py  tasks.py  approvals.py  activity.py  events.py  admin.py
      schemas/    operations.py  parcels.py  governance.py  tasks.py  constraints.py
      db/         session.py  models.py
      services/
        inventory.py  planning.py  collaboration.py  runner.py
        execution.py  events.py  metrics.py  hashing.py
        agent/    orchestrator.py  tools.py  interpreter.py  prompts.py  scripted.py  llm.py  explanation_check.py
    db/           schema.sql  seed.py  apply_schema.py
    scripts/      compare.py
    tests/
  frontend/
    package.json  tsconfig.json  vite.config.ts  index.html
    src/
      styles/     tokens.css  globals.css
      api/        client.ts  types.ts  sse.ts
      lib/        auth.ts  format.ts  motion.ts  ui-store.ts
      hooks/      useTaskStream.ts
      components/
        ui/         Button, Badge, GlassPanel, Dialog, Drawer, Input, Select, Tabs, Table, Tooltip, Skeleton, AlertBanner
        layout/     AppShell, PersistentSidebar, TopContextBar
        3d/         Asset3DFrame, Truck3D, Train3D, Aircraft3D, Vessel3D, ParcelCrate3D, WarehouseHub3D
        settings/   SettingsDrawer
        overview/   OverviewKpiGrid, DisruptionSummaryCard, ModeDistributionPanel, RecentTasksGovernancePanel
        workspace/  12 integrated collaboration components
        map/        LogisticsControlMap, ModeMarkerLayer, MovingVehicleLayer, WarehouseHubLayer, RouteLaneLayer, ParcelLookupBar, AddParcelModal, ParcelDetailCard
        operations/ InventoryTable, ShipmentsOrdersTabs, ParcelsAndShipmentsView, CustomerOrdersTable
        governance/ ApprovalsTable, ApprovalInspectionModal, ActivityAuditTable, AuditPayloadDrawer
      pages/      SignInPage, OverviewPage, WorkspacePage, WorkspaceTaskPage, LogisticsMapPage, InventoryPage, ShipmentsOrdersPage, ApprovalsPage, ActivityPage
    e2e/          Playwright specs + helpers
```

## 9. Architectural decisions

| # | Decision | Reason | Status |
|---|---|---|---|
| D1 | FastAPI + React + Supabase | Team choice; long-lived Python process makes cancellation direct | Decided |
| D2 | Task state in Postgres, not in memory | Survives restarts; enables the stale-write guard | Decided |
| D3 | Integer `revision` per task plus `active_run_id` as the concurrency control | Simple, testable, sufficient for one task editor | Decided |
| D4 | Planner reads constraints from the database | Guarantees human constraints are never dropped by the model | Decided |
| D5 | Full replan on every revision, diff against previous version | The planner runs in milliseconds; partial recomputation adds risk without benefit. What is preserved is the investigation, not plan fragments. | Decided |
| D6 | SSE, single worker, in-process bus | Smallest thing that streams reliably | Decided, with limitation |
| D7 | Scripted agent fallback | Demo resilience; lets the interruption path be tested without model variance | Decided |
| D8 | Text primary keys for operational entities (`BLR`, `ORD-2001`, `PCL-4001`) | Readable in tool results, logs, map lookups and the UI | Decided (implemented) |
| D9 | Direct `OpenAICompatibleLLMClient` over `httpx` behind `LLMClient` protocol | Zero agent-framework bloat; deterministic cancellation on `await` | Decided (implemented) |
| D10 | Free OSM-based MapLibre style with `"Simulated positions"` label | No paid key required; clear simulated-data disclosure | Decided |
| D11 | Typed instructions are parsed to a draft and applied only on human confirmation | A misread message must not cancel good work; the model never applies a constraint | Decided |
| D12 | Approvals carry a SHA-256 payload hash checked at decision and execution | Proves the human approved exactly the actions that run | Decided |
| D13 | Scripted agent is off by default and labelled when on; pacing delay defaults to 0 | No hidden stand-in for the model; no artificial delay in real use | Decided |
| D14 | Explanation number check is must-have in numeric form | Cheap way to enforce rule C1 on prose | Decided |
| D15 | Baseline-plus-information condition and an API-only comparison script | Controls the information-display confound; gives an evaluation path without participants | Decided (implemented in backend) |
| D16 | 7-destination sidebar shell, glassmorphism, 3D logistics assets, Apple-style springs, 4-mode simulated `parcels` & global governance endpoints | Approved stakeholder showcase UX (R1–R7) while preserving `C1`–`C13` | Decided |

## 10. Deployment

| Unit | Requirement |
|---|---|
| Frontend | Any static host. |
| Backend | A host that keeps one long-lived process and allows long HTTP responses (for SSE). Serverless function hosts are unsuitable. |
| Database | Supabase project. With SQLAlchemy and `asyncpg`, use the direct connection or the session-mode pooler. The transaction-mode pooler disables prepared statements (`statement_cache_size=0` in `app/db/session.py`). |

A local run on one laptop is the primary demo configuration.
