# Product Requirements Document

Related: [Agent interaction model](AGENT_INTERACTION_MODEL.md) · [Architecture](ARCHITECTURE.md) · Evaluation plan (`override/override-docs-v2/docs/EVALUATION_PLAN.md`) · Roadmap (`override/override-docs-v2/docs/ROADMAP.md`)

## 1. Problem

Resolving a logistics disruption requires information from shipments, orders, warehouses and inventory, plus business context that is often not in the data (contractual priorities, budget limits, stock that must be protected).

AI agents can do the investigation, but the usual interaction is prompt-and-wait. The human can only add context after the agent has finished, and each correction costs another full cycle. The human becomes a reviewer of finished answers instead of a participant in the work.

## 2. Product goal

Demonstrate an interaction model in which a human and an AI agent work on one persistent operational task, and show with measurements whether it improves on prompt-and-wait for the same task, model, data and planning logic.

## 3. Target users

| User | Needs | MVP |
|---|---|---|
| **Operations manager** (primary) | Resolve disruptions quickly, inject business context at any moment, stay in control of commitments | Yes |
| Viewer (analyst, judge) | Inspect a task, its history and its plans without changing anything | Read-only role |
| Warehouse or transport staff | Act on approved transfers | Out of scope |

## 4. User journey (primary workflow)

| Step | Human | Agent / system |
|---|---|---|
| 1 | Creates a task for delayed shipment `SHP-1001` | Task becomes `active`; agent starts investigating |
| 2 | Watches activity as it happens | Retrieves shipment, affected orders, inventory, transfer lanes |
| 3 | **Interrupts**: reserve 100 units for Apex Motors | Current run superseded; constraint stored; new run starts with preserved findings |
| 4 | Reads the consequence | Reports that the reservation cannot be met from Bengaluru stock; asks how to proceed |
| 5 | Answers: allow Mysuru to Bengaluru transfer, budget ₹4,800 | Replans; publishes plan v2 with two compliant options and the cost of full coverage |
| 6 | Compares options, selects one | Prepares proposed actions and an approval request |
| 7 | Approves | Execution service revalidates and updates simulated state; decision recorded |

## 5. Functional requirements

Priority: **M** = required for the demo, **S** = should have, **F** = future.

### 5.1 PS3 core: human-agent interaction

| ID | Requirement | Pri |
|---|---|---|
| HAI-1 | A task has persistent state: goal, status, revision, constraints, findings, plan versions, event history. | M |
| HAI-2 | Agent activity is streamed to the UI as it happens, one entry per tool call. | M |
| HAI-3 | The human can add a constraint while an agent run is in progress. The in-flight run is cancelled and its unfinished results cannot be written. | M |
| HAI-4 | After an intervention, completed findings are reused. The investigation is not repeated from the beginning. | M |
| HAI-5 | Constraints can be added through direct controls and through typed text. Typed text becomes a draft shown for confirmation; nothing changes until the human applies it. Both paths produce the same structured constraint. | M |
| HAI-6 | Constraints can be edited and removed. Removed constraints stay in history. | S |
| HAI-7 | Every replan creates a new plan version. Earlier versions stay readable. The UI shows what changed. | M |
| HAI-8 | The agent asks a structured question when no option satisfies all constraints. It never picks a non-compliant option itself. | M |
| HAI-9 | Every plan option shows evidence, assumptions, constraint compliance and trade-offs. | M |
| HAI-10 | The human can reject an option with a reason. The agent replans with that feedback. | S |
| HAI-11 | The human can pause, resume and cancel a task. Resume continues from saved context. | S |
| HAI-12 | Consequential actions need explicit approval by an operations manager. | M |
| HAI-13 | An approval request becomes invalid if the task changes after it was created, or if the proposed actions no longer match the hash recorded when the option was selected. | M |
| HAI-14 | The record shows who approved what, when, and which records changed. | M |
| HAI-15 | What-if evaluation: the human can test alternative constraint values without changing the task. | S |
| HAI-16 | A baseline mode offers the same agent and tools through a prompt-and-wait interface. | M (for evaluation) |
| HAI-17 | Persisted scenario branches that can be developed independently. | F |
| HAI-18 | A baseline-plus-information mode shows the agent's timeline and plan history read-only, without interruption, to separate the effect of visibility from the effect of interruption. | S (for evaluation) |

### 5.2 PS2 supporting: inventory intelligence

| ID | Requirement | Pri |
|---|---|---|
| INV-1 | Available quantity per warehouse and product is calculated as `on_hand - reserved - blocked`. Incoming stock is reported separately. | M |
| INV-2 | Orders affected by a delayed shipment are identified from data relationships. | M |
| INV-3 | Shortage per order and in total is calculated deterministically. | M |
| INV-4 | Allocation respects reservation constraints first, then priority, then due date. | M |
| INV-5 | Transfer feasibility checks source availability, lane existence, transit time and cost. | M |
| INV-6 | Plans are evaluated against a transport budget. | M |
| INV-7 | When a constraint prevents full coverage, the planner reports the smallest relaxation that would allow it. | M |
| INV-8 | Excess stock detection and reorder suggestions. | F |

### 5.3 Operational workspace

| ID | Requirement | Pri |
|---|---|---|
| OPS-1 | Map showing warehouses, the delayed shipment, transfer lanes and simulated vehicles, driven by application data. | M |
| OPS-2 | Inventory table per warehouse with on-hand, reserved, blocked, available, incoming. | M |
| OPS-3 | Map and tables update after an approved action is executed. | M |
| OPS-4 | Demo reset restores the seeded scenario (including 4-mode simulated parcels). | M |
| OPS-5 | Animated vehicle movement along lanes. | S |
| OPS-6 | Persistent 3-section sidebar navigation across 7 destinations (`WORKSPACE`: `/overview` post-login landing, `/workspace` & `/workspace/:taskId`; `OPERATIONS`: `/logistics/map`, `/inventory`, `/shipments` & `/orders` tabs; `CONTROL & GOVERNANCE`: `/approvals`, `/activity`) plus bottom Settings drawer. | M |
| OPS-7 | Logistics Control Map (`/logistics/map`) renders all simulated parcels across all 4 transport modes (`road`/`truck`, `rail`, `air`, `sea`/`maritime`) distinguished by colour + Lucide icon + text label, alongside moving vehicles, warehouses, routes, and disruptions, with permanent `"Simulated data"` / `"Simulated positions"` labels. | M |
| OPS-8 | Parcel ID lookup/selection highlights the matching parcel marker anywhere on `/logistics/map` and pans/focuses it; adding a new parcel (`id`, location, transport mode) persists via backend, renders immediately, and highlights it. | M |
| OPS-9 | Global Governance views (`/approvals`, `/activity`) allow reviewing/acting on approvals and auditing chronological task events across tasks. | M |

## 6. Non-functional requirements

| Area | Requirement |
|---|---|
| Correctness | Every quantity and cost shown in a plan comes from the inventory or planning service. |
| Responsiveness | An intervention is acknowledged in the UI within 1 second of the human applying it (target). Time to the revised plan is measured, not promised. |
| Consistency | Stale agent results never overwrite newer task state. Enforced in the database write path. |
| Auditability | Task events are append-only. |
| Security | All writes go through FastAPI with an authenticated user. The browser has no direct database access. |
| Reliability | A scripted agent mode allows the demo to run if the language model is unavailable. It is off unless explicitly enabled, its use is labelled in the UI, and its runs are excluded from evaluation results. |
| Honesty | Simulated data and simulated positions are permanently labelled as simulated throughout the UI. |
| Grounding | Agent prose that contains a figure not present in the run's tool results is replaced by a template, and the replacement is recorded and shown. |
| Visual quality & resilience | Follows the [design document](DESIGN.md): layered glassmorphism, purposeful 3D logistics assets, Apple-style critically damped springs (`prefers-reduced-motion` gated), IBM Plex Sans/Mono (`tabular-nums`), Lucide `1.75px` icons, zero emoji, WCAG AA contrast, written skeleton/empty/error states on every panel, and resilience against the worst-case stress fixture. |

## 7. Scope

**In scope:** one product, three warehouses, one delayed shipment, four affected orders, five constraint types, 4-mode simulated parcels (`road`/`truck`, `rail`, `air`, `sea`/`maritime`), 7-destination sidebar shell (`/overview` landing + `/workspace` 12-component collaboration + `/logistics/map` + `/inventory` + `/shipments`/`/orders` + `/approvals` + `/activity` + Settings), baseline mode, simulated execution, responsive desktop/tablet/mobile layouts (`1440px` / `1024px` / `390px`).

**Out of scope:** multi-product orders, partial order fulfilment, real carrier or ERP integrations, live GPS, reverse logistics, multi-user concurrent editing, optimisation solvers, push notifications.

## 8. Acceptance criteria

Criteria 1–15 are **verified in backend `pytest` (26/26 passing)** on the seeded scenarios; criteria 16–22 verify the full showcase platform and Playwright E2E flow:

1. Creating a task starts an agent run whose activities appear in the UI as they occur.
2. Adding the reservation during the run marks that run `superseded` and no plan is published from it.
3. The new run does not repeat the shipment and affected-order lookups.
4. Plan v1 reports the reservation as unsatisfied by 50 units and the task waits on an agent question.
5. After the transfer lane and ₹4,800 budget are added, plan v2 contains Option A (120 units, ₹4,800, three orders on time) and Option B (50 units, ₹2,000, one order on time), and reports that full coverage needs ₹6,000.
6. No option marked compliant violates an active constraint.
7. Selecting Option A creates an approval request listing one transfer and four order changes.
8. Changing a constraint after selection invalidates the approval request.
9. Approving executes the actions in one transaction. Mysuru available stock becomes 40 and Bengaluru available stock becomes 0.
10. The event history shows every intervention, run, plan version and the approval with the approver's identity.
11. The same scenario can be completed in baseline mode using chat messages only.
12. A typed instruction produces a draft and changes nothing until applied; the running agent is unaffected until then.
13. Approving fails if the proposed actions no longer match the approval's recorded hash.
14. An agent explanation containing a figure absent from the tool results is replaced by the template, and the event is recorded.
15. Scenario S2 can be loaded by reset and its planner outputs match the data model.
16. Authenticated login lands on `/overview`, and sidebar navigation routes across all 7 destinations plus Settings with zero dead controls.
17. `/workspace/:taskId` renders all 12 integrated components wired to real SSE events and backend endpoints.
18. `/logistics/map` renders all 4 transport modes (`road`/`truck`, `rail`, `air`, `sea`/`maritime`) with text + Lucide icons + colour and permanent `"Simulated data"` / `"Simulated positions"` labels.
19. Looking up/selecting any parcel ID highlights that parcel on `/logistics/map` and focuses it; adding a new parcel persists via `POST /api/v1/parcels`, renders, and highlights it immediately.
20. `/approvals`, `/activity`, and `Settings` inspect and act on real backend governance/settings data.
21. Every panel has written skeleton, empty, and error states, passes worst-case data stress tests, and adheres to [DESIGN.md](DESIGN.md).
22. Automated Playwright E2E suite verifies login -> `/overview`, 7-destination navigation, workspace interruption & approval, 4-mode parcel map lookup/add/highlight, and governance views.

## 9. Success criteria

Measured as defined in the Evaluation Plan (`override/override-docs-v2/docs/EVALUATION_PLAN.md`). Targets are hypotheses, not results:

- Fewer rework cycles than the baseline for the same task.
- Lower total task completion time than the baseline.
- Constraint compliance of the final plan is not worse than the baseline.
- Higher reported sense of control.

## 10. Assumptions to confirm

| # | Assumption |
|---|---|
| A1 | One product and single-product orders are sufficient for the demo. |
| A2 | Transfers are only evaluated on lanes the human has allowed. This is a deliberate product rule that makes moving stock between regions a human decision. |
| A3 | Orders are fulfilled completely or not at all. |
| A4 | Currency is INR and the scenario figures in the data model are acceptable. |
| A5 | One operations manager account is enough; a viewer role is optional. |
| A6 | A labelled scripted fallback is acceptable if the language model is unavailable during the demo. |
