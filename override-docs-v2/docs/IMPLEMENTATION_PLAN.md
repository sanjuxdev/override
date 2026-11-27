# Implementation Plan (Historical Phases 0–8)

> **Status & Authoritative Roadmap Notice:** Backend **Phases 0–5 and 7-backend (7.1, 7.3, 7.4, 7.5)** are **COMPLETED and verified** (`26/26 pytest` passing in `override/backend/`). For the active stakeholder showcase build (`M1`–`M7` + `E2E Testing Track` covering the 7-destination sidebar shell, glassmorphism, 3D logistics assets, 4-mode simulated `parcels`, and Playwright E2E), see **[ROADMAP.md](ROADMAP.md)** as the authoritative build plan.

A phased roadmap for the implementing agent. Read [RULES.md](RULES.md) first. Contracts are in [API_CONTRACTS.md](API_CONTRACTS.md), tables in [DATA_MODEL.md](DATA_MODEL.md), behaviour in [AGENT_INTERACTION_MODEL.md](AGENT_INTERACTION_MODEL.md).

## Overview

| Phase | Outcome | Status |
|---|---|---|
| 0 | Repository, tooling, auth dependency (`GET /me`, `/health`) | **Completed (backend)**; frontend scaffold moved to [ROADMAP.md](ROADMAP.md) **M3** |
| 1 | Operational data, snapshot API, S1/S2 seed & reset | **Completed (backend)**; `parcels` extension in **M1** |
| 2 | Inventory and planning services | **Completed (backend, verified S1 & S2)** |
| 3 | Collaboration engine with a scripted agent | **Completed (backend, verified interruption & `StaleRunError`)** |
| 4 | LLM agent (`OpenAICompatibleLLMClient`) and instruction interpreter | **Completed (backend, verified with fake LLM)** |
| 5 | Approval and execution | **Completed (backend, verified hash & transaction rollback)** |
| 6 | Frontend workspace | **Superseded by [ROADMAP.md](ROADMAP.md) M3–M6** (7-destination shell + 12 workspace components + 4-mode parcel map + governance) |
| 7 | Baseline mode and metrics | **7.1, 7.3, 7.4, 7.5 Completed (backend)**; 7.2 Baseline UI in **M4** |
| 8 | Hardening and demo preparation | **Backend hardening verified**; E2E & showcase hardening in **E2E Track + M7** |

```mermaid
flowchart LR
  P0 --> P1 --> P2 --> P3 --> P4
  P3 --> P5
  P1 --> P6a[P6: map + inventory]
  P3 --> P6b[P6: task workspace]
  P5 --> P6c[P6: approval UI]
  P4 --> P7
  P6b --> P7
  P7 --> P8
```

**Change from the suggested order.** The brief proposed agent tools before the collaboration engine. This plan builds the collaboration engine first, driven by a scripted agent, and adds the LLM afterwards. Interruption is the highest-risk feature; it should be proven with deterministic tests before model variability is introduced. The scripted agent is also the demo fallback, so no work is wasted.

**Parallel work.** With two or more people, frontend work on the map and inventory views can start after Phase 1, against the documented contracts.

---

## Phase 0: Foundation

**Objective:** a running empty backend and frontend with authentication.

| Task | Instructions |
|---|---|
| 0.1 Repository | Create the layout in [ARCHITECTURE.md](ARCHITECTURE.md#8-repository-layout-proposed). Add `.env.example` files and a root `.gitignore`. |
| 0.2 Backend skeleton | FastAPI app, settings object, async SQLAlchemy session, error handler producing the standard error format, CORS, `GET /health`. |
| 0.3 Supabase | Create the project. Create one Auth user (email and password) for the operations manager. |
| 0.4 Auth | Dependency that verifies the bearer token and loads the role from `profiles`. `GET /me`. Role guard helper. |
| 0.5 Frontend skeleton | Vite + React + TypeScript, Tailwind, shadcn/ui, design tokens from [DESIGN.md](DESIGN.md#2-tokens), fonts, router, TanStack Query, sign-in page using Supabase Auth, API client that attaches the token. |
| 0.6 Type generation | `npm run generate:api` producing TypeScript types from `/openapi.json`. |

**Acceptance:** signing in and loading `/me` shows the user's name and role. An unauthenticated request returns `401` in the standard format.
**Tests:** auth dependency (valid, expired, missing token).

---

## Phase 1: Operational data

**Objective:** the simulated logistics network exists and is readable.
**Depends on:** Phase 0.

| Task | Instructions |
|---|---|
| 1.1 Schema | Write `db/schema.sql` for all tables in the data model (operational and task tables together, so later phases do not migrate). Enable RLS on every table. `db/apply_schema.py` applies it. |
| 1.2 Models | SQLAlchemy models matching the schema. |
| 1.3 Seed | `db/seed.py` loads scenario S1 or S2 ([section 7](DATA_MODEL.md#7-seed-scenario), [section 8](DATA_MODEL.md#8-scenario-s2-chennai)), chosen by argument, with dates relative to the current day. Idempotent. |
| 1.4 Snapshot | `GET /operations/snapshot`. `available` and `incoming` may be computed inline for now and replaced in Phase 2. |
| 1.5 Reset | `POST /admin/reset-demo?scenario=S1\|S2`. |

**Acceptance:** the snapshot returns three warehouses, one delayed shipment, four orders and two lanes with the seeded values. Reset restores them after manual changes.
**Tests:** seed idempotency for both scenarios; snapshot shape.

---

## Phase 2: Inventory and planning

**Objective:** deterministic, tested operational intelligence.
**Depends on:** Phase 1.

| Task | Instructions |
|---|---|
| 2.1 Inventory | `services/inventory.py`: `availability(records, shipments, transfers)`, `affected_orders(shipment, orders)`, staleness flag. Pure functions plus database loaders. `GET /inventory/availability`. Use it in the snapshot. |
| 2.2 Constraint schemas | Pydantic discriminated union for the five constraint types. |
| 2.3 Planner | `services/planning.py` implementing the algorithm in [ARCHITECTURE.md](ARCHITECTURE.md#5-planning-service), returning the [plan result](API_CONTRACTS.md#5-plan-result). |
| 2.4 Relaxations | For `transport_budget` and `reserve_stock`, the smallest change that yields full coverage. |
| 2.5 Proposed actions | `actions_for_option(option)` returning the deterministic action list used later by approvals. |
| 2.6 Hashing | `services/hashing.py`: canonical JSON and SHA-256 of an action list. One implementation, used by select, decision and execute. |

**Acceptance:** planner output matches every figure in the "Expected planner results" section of the data model: the no-constraint case, plan v1 (no compliant option, reservation short by 50), plan v2 (Options A and B, relaxation ₹6,000). The same for scenario S2 ([data model section 8](DATA_MODEL.md#8-scenario-s2-chennai)).
**Tests:** one test per expected result; each constraint type alone; `exclude_warehouse` and `customer_priority` behaviour; budget of zero; reservation larger than total stock.

---

## Phase 3: Collaboration engine (scripted agent)

**Objective:** a persistent task that an agent works on and a human can genuinely interrupt.
**Depends on:** Phase 2.
**This is the most important phase. Do not shorten it.**

| Task | Instructions |
|---|---|
| 3.1 Events | `append_event` (assigns `seq` under the task lock), in-process bus, `GET /tasks/{id}/events` with replay from `after_seq` or `Last-Event-ID`. |
| 3.2 Task service | Create, list, get full state. Status transition table from the interaction model; reject anything else. |
| 3.3 Runner | Registry of `task_id -> (run_id, asyncio.Task)`. `start_run`, `cancel`. Startup hook that fails orphaned `running` runs. |
| 3.4 Run guard | `commit_run_output` exactly as specified in [section 5.3](AGENT_INTERACTION_MODEL.md#53-preventing-stale-results). All run writes use it. |
| 3.5 Tools | The seven tools in `agent/tools.py` as plain async functions over the services. `generate_plan_options` loads constraints itself. |
| 3.6 Scripted agent | `agent/scripted.py`: for `investigate`, call missing investigation tools in order, then `generate_plan_options`, then `publish_plan` or `ask_human`; for `replan`, the last two steps only. Templated explanations. Starts only when `ALLOW_SCRIPTED_AGENT=true` (default false). Honour `AGENT_STEP_MIN_DURATION_MS` (default 0). |
| 3.7 Context builder | Build run context from the database as listed in [section 11](AGENT_INTERACTION_MODEL.md#11-context-preservation). Determine reusable findings. |
| 3.8 Interventions | Constraint add, update, remove following the nine steps in [section 5.1](AGENT_INTERACTION_MODEL.md#51-structured-intervention-direct-control). |
| 3.9 Plan versions | Create versions, mark previous superseded, compute `changes`. |
| 3.10 Questions | Create with backend-generated choices; answer endpoint applies the choice's constraints. |
| 3.11 Control | Pause, resume, cancel, retry. |
| 3.12 What-if | `POST /tasks/{id}/scenarios/evaluate`. |
| 3.13 Reject option | Record rejection, start replan run. |

**Acceptance (using scripted mode and an HTTP client):**

1. Creating a task streams activity events and ends with a plan or question.
2. Adding the reservation while the run is in its second activity produces `constraint.added`, `run.superseded`, `activity.discarded`, `run.started` in that order, and no plan from run 1 exists.
3. Run 2 lists the shipment and affected-order findings as reused and does not call those tools again.
4. Plan v1 has no compliant option and a `no_compliant_option` question is open with lane choices.
5. Answering with the Mysuru lane and a ₹4,800 budget yields plan v2 with the expected options and a `changes` object.
6. A request with a stale `expected_revision` returns `409`.
7. Restarting the backend mid-run marks the run and task `failed`; retry reuses findings.

**Tests:** all of the "Interruption" and "Collaboration" rows in [RULES.md](RULES.md#7-testing), including a test that forces a superseded run to attempt a write and asserts `StaleRunError` and unchanged state.

---

## Phase 4: LLM agent and interpreter

**Objective:** the agent decides its own tool sequence, explains results in natural language, and understands typed instructions.
**Depends on:** Phase 3.

| Task | Instructions |
|---|---|
| 4.1 LLM interface | `agent/llm.py` with `run_with_tools` and `structured_output`; one provider implementation; configuration by environment variable. |
| 4.2 Orchestrator | Tool-calling loop using the Phase 3 tools, activities and guard. Maximum 12 tool calls. One retry on provider error. |
| 4.3 Prompts | System prompt with the rules in [RULES.md](RULES.md#4-agent-conventions); context rendered from the context builder. |
| 4.4 Interpreter | Typed text to constraint drafts with resolved assumptions, or ambiguities. Validate ids and values; feasibility comes from the inventory service. `POST /tasks/{id}/constraints/parse` (read-only), following [section 5.2](AGENT_INTERACTION_MODEL.md#52-typed-instruction-draft-confirm-apply); the draft is applied through the ordinary constraint endpoint. Baseline modes use `POST /tasks/{id}/messages`. |
| 4.5 Mode switch | `AGENT_MODE` selects the LLM or the scripted agent. Recorded on each run. |
| 4.6 Explanation check (**must have**, cheap form) | `explanation_check.py`: extract numerals from the prose (including ₹ amounts with grouping and `Day N`); every one must appear in the run's tool results or plan. Otherwise use the templated explanation, record `explanation.rejected` and show it. A semantic check (units, number words) is should-have. |

**Acceptance:** the primary workflow completes in LLM mode with the same plan figures as scripted mode. The text "Reserve 100 units for Apex Motors" produces a draft equal to the constraint the direct control creates, and nothing changes until it is applied. An ambiguous text ("prioritise the big customer") produces a list of ambiguities and no draft, not a guess. An explanation containing an invented figure is replaced by the template. Applying a draft during an LLM call supersedes the run.
**Tests:** orchestrator and interpreter with a fake LLM implementation; no real provider calls in tests.

---

## Phase 5: Approval and execution

**Objective:** consequential actions happen only after approval, atomically.
**Depends on:** Phase 3. Can run in parallel with Phase 4.

| Task | Instructions |
|---|---|
| 5.1 Select | `POST /tasks/{id}/plans/{version}/select`: validate current version and compliance; create the approval with proposed actions, `payload_hash` and expected state change. |
| 5.2 Invalidate | Any intervention sets a pending approval to `invalidated` (already called for in Phase 3; verify). |
| 5.3 Decision | `POST /approvals/{id}/decision` with role, revision and payload-hash checks (`409 approval_payload_mismatch`). |
| 5.4 Execute | `services/execution.py`: lock inventory rows, revalidate, apply the three action types, write `action_executions` with before and after state, set the task `completed`. One transaction. |
| 5.5 Failure path | On revalidation failure: roll back, invalidate the approval, start a replan run. |

**Acceptance:** approving Option A yields the exact post-approval state in the data model. A `viewer` cannot approve. An approval whose derived actions no longer match its hash is refused. Approving after a constraint change returns `409`. A forced revalidation failure changes nothing.
**Tests:** the "Approval" and "Execution" rows in RULES.

---

## Phase 6: Frontend workspace

**Objective:** the collaboration model is visible and usable.
**Depends on:** Phase 1 for 6.1 and 6.2; Phase 3 for 6.3 to 6.8; Phase 5 for 6.9.

| Task | Instructions |
|---|---|
| 6.1 Shell | Task list page, workspace layout with three columns, status bar. |
| 6.2 Situation | Map with warehouses, shipment, lanes, customers; inventory table. |
| 6.3 Event stream | Fetch-based SSE hook with reconnection and `Last-Event-ID`; query invalidation rules. |
| 6.4 Activity timeline | Runs, activities, reused findings, discarded items, intervention rows. |
| 6.5 Constraints panel | List, typed add form, edit, remove; enabled while the agent works. |
| 6.6 Instruction box | Typed instruction becomes a draft card (Apply, Edit, Discard); "Interrupt and apply" while a run is active; "From your message" with undo. Baseline modes: plain chat input. |
| 6.7 Plan panel | Version selector, comparison table, compliance rows, relaxations, evidence, explanation, what changed. |
| 6.8 Question card and controls | Answer flow; pause, resume, cancel, retry. |
| 6.9 Approval dialog | Proposed actions, before and after, approve, reject, invalidated state; executed record; map and inventory refresh. |
| 6.10 What-if drawer (should have) | Evaluate and apply. |
| 6.11 Design conformance | Apply the [DESIGN.md section 15](DESIGN.md#15-review-checklist-for-every-screen) checklist to every screen: tokens, two radii, 4px spacing, Lucide icons, skeleton, empty and error states, long-text stress fixture. |

**Acceptance:** the primary workflow can be completed in the browser without developer tools. Interrupting during a run visibly shows the intervention, the superseded run and the new run. No figure on screen is computed in the browser. Every screen passes the design checklist.
**Tests:** Playwright run of the primary workflow in scripted mode.

---

## Phase 7: Baseline mode and metrics

**Objective:** a fair comparison is possible.
**Depends on:** Phases 4 and 6.

| Task | Instructions |
|---|---|
| 7.1 Baseline behaviour | `mode = 'baseline'` and `'baseline_info'`: messages rejected while a run is active; direct constraint and parse endpoints rejected. |
| 7.2 Baseline UI | Chat layout for both modes per [DESIGN.md](DESIGN.md#12-modes-states-and-empty-views); `baseline_info` adds the read-only timeline and plan history. |
| 7.3 Metrics | `GET /tasks/{id}/metrics` computed from events per the [evaluation plan](EVALUATION_PLAN.md#4-metrics). |
| 7.4 Export | `GET /tasks/{id}/export`: events, metrics, agent mode, model and pacing value as JSON. |
| 7.5 Comparison script (**must have**, cheap form) | `backend/scripts/compare.py` per [evaluation plan 5.1](EVALUATION_PLAN.md#51-part-a-scripted-comparison-no-participants): API only (no browser), real LLM, 10 repetitions per cell, writes JSON and CSV. |

**Acceptance:** the scenario can be completed in baseline and baseline-plus-information modes. Metrics for all modes are produced from the same code. The comparison script runs end to end in scripted engine-only mode and produces a CSV.

---

## Phase 8: Hardening and demo preparation

| Task | Instructions |
|---|---|
| 8.1 Full rehearsal | Run the [demo plan](DEMO_PLAN.md) three times in LLM mode and once in scripted mode, with a reset between each. |
| 8.2 Failure cases | LLM unavailable; network drop during SSE; double-click on approve; refresh during a run. |
| 8.3 Pacing | Set `AGENT_STEP_MIN_DURATION_MS` in the demo environment file only (default 0) so the interruption is easy to perform live. |
| 8.4 Evaluation | Run Part A (scripted comparison) first, then Part B with available participants. Record real numbers only. |
| 8.5 Status | Update [PROJECT_STATUS.md](PROJECT_STATUS.md) and the README to reflect what actually works. |

---

## Can be postponed

Listed in order of what to drop first if time runs out:

1. Vehicle animation on the map.
2. Trust probe cards.
3. Baseline-plus-information in the human study (keep it in the scripted comparison and the UI).
4. `customer_priority` and `exclude_warehouse` in the UI (keep them in the planner).
5. What-if drawer (keep the endpoint).
6. Constraint editing (keep add and remove).
7. Pause and resume.
8. Viewer role.
9. Semantic version of the explanation check (keep the numeric form).

**Never drop:** real interruption with the run guard, constraints read by the planner from the database, plan versions with changes, the approval gate with payload-hash binding, draft-and-confirm for typed text, the explanation number check, the baseline mode, the metrics endpoint and the comparison script.

## First task

**Phase 0.1 to 0.4**, then immediately **Phase 1.1**: write the complete `schema.sql`. The schema fixes the vocabulary for everything else.
