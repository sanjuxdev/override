# OVERRIDE Implementation Roadmap (`M1`–`M7` + `E2E Testing Track`)

> **Authoritative Build Plan:** This document supersedes the legacy Phase 6 layout notes in [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) for the stakeholder showcase build (`R1`–`R7`), while keeping all `C1`–`C13` invariants strictly binding.

---

## 1. Milestone Dependency Graph

```mermaid
flowchart LR
  M1["M1: Env Provisioning & Backend Extensions<br/>(parcels, /approvals, /activity, /settings)"] --> M3["M3: Frontend Scaffold, Auth,<br/>7-Destination Shell, 3D Assets & /overview"]
  M2["M2: Docs Alignment, DESIGN.md R6/R7,<br/>Design Mapping, Roadmap & Figma Specs"] --> M3
  M1 --> E2E_INFRA["E2E Track: Playwright Suite<br/>(Tiers 1–4 + TEST_INFRA + TEST_READY)"]
  M3 --> M4["M4 (P0): Human-Agent Workspace<br/>(SSE + 12 Integrated Components)"]
  M3 --> M5["M5 (P1): Logistics Control Map (4 Modes,<br/>Parcel Lookup/Add/Highlight) & Operations"]
  M3 --> M6["M6 (P2): Governance (/approvals, /activity)<br/>& Worst-Case UI Resilience"]
  M3 --> E2E_INFRA
  M4 --> M7["M7: Final Milestone<br/>(Tiers 1–4 Sequential + Tier 5 Adversarial)"]
  M5 --> M7
  M6 --> M7
  E2E_INFRA --> M7
```

---

## 2. Milestone Summary Table

| # | Milestone | Scope | Dependencies | Target Directory |
|---|---|---|---|---|
| **M1** | Environment & Backend Extensions | Provision `uv`/Python 3.12, Node 22, Playwright; verify 26/26 existing `pytest`; add `parcels` schema/seed/APIs (`GET/POST /parcels`, `GET /parcels/{id}` with `truck->road`, `maritime->sea` aliases) + `GET /approvals`, `GET /activity`, `GET /settings` + tests | None | `override/backend/` |
| **M2** | Docs, Roadmap & Figma Specs | Align all 8 shared docs (`diff -rq` parity) + 4 extra docs; update `DESIGN.md` (R6/R7); author `DOCS_VERIFICATION.md`, `DESIGN_SYSTEM_MAPPING.md`, `ROADMAP.md`, `FIGMA_SPECS.md` | None | `frontend-building/` & `override/override-docs-v2/docs/` |
| **M3** | Frontend Shell, Auth, 3D Assets & `/overview` | Scaffold Vite + React + strict TS + Tailwind + shadcn/ui + TanStack Query + MapLibre + `motion`/`cmdk`/`sonner`/`vaul`/`@number-flow/react`/`recharts`/`@react-three/fiber`/`zustand`; Sign-In -> `/overview`; 7-destination sidebar + Settings drawer; 6 3D assets; `/overview` | M1, M2 | `override/frontend/` |
| **M4** | P0 Human-Agent Workspace | `useTaskStream.ts` (`fetch` SSE + `Last-Event-ID` + exact invalidation rules); `/workspace` & `/workspace/:taskId` with all 12 integrated components + baseline modes | M1, M3 | `override/frontend/` |
| **M5** | P1 Map & Operational Views | `/logistics/map` (MapLibre GL, 4 modes with colour+Lucide+text, moving vehicles, hubs, lanes, disruptions, `"Simulated data"`/`"Simulated positions"`), Parcel ID lookup/add/highlight (`Cmd+K`), `/inventory`, `/shipments` & `/orders` tabs | M1, M3 | `override/frontend/` |
| **M6** | P2 Governance & UI Resilience | `/approvals`, `/activity`, full written skeleton/empty/error states on every panel, worst-case stress fixture verification across all 7 destinations | M1, M3 | `override/frontend/` |
| **E2E** | E2E Testing Track | Opaque-box Playwright suite (Tiers 1–4) + `TEST_INFRA.md` + `TEST_READY.md` | M1, M3 | `override/frontend/e2e/` |
| **M7** | Final Milestone (Tiers 1–4 + Tier 5) | Execute 100% of E2E Tiers 1–4 sequentially + Tier 5 white-box adversarial hardening (Challenger -> Worker -> Reviewer) | M4, M5, M6, E2E | `override/` |

---

## 3. Detailed Milestone Specifications & Verification Gates

### Milestone M1: Environment & Backend Extensions (`override/backend/`)
- **Exact File Targets:** `db/schema.sql`, `db/seed.py`, `app/db/models.py`, `app/schemas/parcels.py`, `app/schemas/governance.py`, `app/api/parcels.py`, `app/api/approvals.py`, `app/api/activity.py`, `app/main.py`, `tests/test_phase9_parcels_and_governance.py` (existing 8 test files untouched).
- **Acceptance Criteria:**
  1. All 26 existing `pytest` tests continue to pass unchanged (`26/26` green).
  2. `parcels` table seeded in S1 and S2 across all 4 canonical transport modes (`road`, `rail`, `air`, `sea`), restored on `POST /api/v1/admin/reset-demo`.
  3. `GET /api/v1/parcels?mode=&status=&q=` and `GET /api/v1/parcels/{parcel_id}` return `ParcelOut` with `simulated: true`; `POST /api/v1/parcels` requires `operations_manager`, normalizes `truck`->`road` and `maritime`->`sea`, returns `201` (`400 validation_error`, `403 forbidden`, `409 parcel_exists`).
  4. `GET /api/v1/approvals`, `GET /api/v1/activity`, and `GET /api/v1/settings` return documented shapes with auth/viewer enforcement.
- **Verification Gate:** `pytest` passes 100% (existing 26 + new Phase 9 suite).

### Milestone M2: Docs, Roadmap & Figma Specs (Completed)
- **Exact File Targets:** 8 shared docs in both `frontend-building/` and `override/override-docs-v2/docs/`; 4 updated extra docs + `DOCS_VERIFICATION.md`, `DESIGN_SYSTEM_MAPPING.md`, `ROADMAP.md`, `FIGMA_SPECS.md` in `override/override-docs-v2/docs/`.
- **Verification Gate:** `diff -rq` confirms 0 diffs on all 8 shared `.md` files; zero broken links; all 19 backend discrepancies resolved; `C1`–`C13` intact.

### Milestone M3: Frontend Scaffold, Auth, 3D Assets & Operations Overview (`override/frontend/`)
- **Exact File Targets:** `package.json`, `tsconfig.json`, `vite.config.ts`, `index.html`, `src/styles/{tokens,globals}.css`, `src/api/{client,types,sse}.ts`, `src/lib/{auth,format,motion,ui-store}.ts`, `src/components/ui/*`, `src/components/layout/{AppShell,PersistentSidebar,TopContextBar}.tsx`, `src/components/3d/*` (`Asset3DFrame`, `Truck3D`, `Train3D`, `Aircraft3D`, `Vessel3D`, `ParcelCrate3D`, `WarehouseHub3D`), `src/components/settings/SettingsDrawer.tsx`, `src/components/overview/*`, `src/pages/SignInPage.tsx`, `src/pages/OverviewPage.tsx`, `src/App.tsx`.
- **Acceptance Criteria:**
  1. Strict `tsc --noEmit` and `vite build` pass with zero errors.
  2. Sign-in authenticates and redirects to `/overview`; `PersistentSidebar` renders 3 sections (`WORKSPACE`, `OPERATIONS`, `CONTROL & GOVERNANCE`), 7 destinations, and bottom `SettingsDrawer` (`GET /api/v1/settings`, reduced-motion/transparency toggles, `POST /admin/reset-demo`).
  3. `/overview` displays live KPI tiles (`@number-flow/react`), `SHP-1001` disruption card, 4-mode parcel breakdown (`recharts` + 3D assets), active tasks/approvals, and permanent `"Simulated data"` label.
- **Verification Gate:** `npx tsc --noEmit && npm run build` + dev-server auth/sidebar/overview smoke test.

### Milestone M4 (P0): Human-Agent Workspace (`override/frontend/`)
- **Exact File Targets:** `src/hooks/useTaskStream.ts`, `src/components/workspace/*` (all 12 components: `TaskHeader`, `AgentStatusBar`, `CollaborationTimeline`, `AgentActivityFeed`, `InstructionComposer` + `DraftPreviewCard`, `InterventionController`, `ConstraintEditor`, `SharedContextPanel` + `WhatIfDrawer`, `PlanComparison`, `PlanHistory`, `ApprovalPanel` + `ApprovalModal`, `EvidenceViewer`), `src/pages/WorkspacePage.tsx`, `src/pages/WorkspaceTaskPage.tsx`.
- **Acceptance Criteria:**
  1. `fetch`-based SSE client streams with `Authorization` header and `Last-Event-ID` replay, applying exact `API_CONTRACTS.md §6` invalidations.
  2. All 12 workspace components render real backend state (zero fake progress animations, zero chatbot layout in collaborative mode, zero dead buttons).
  3. Draft-and-confirm (`POST /constraints/parse` -> `DraftPreviewCard` -> **Apply** / **Interrupt and apply**), mid-run interruption (intervention row + `Superseded` run + reused findings), plan comparison/history diffs, evidence drawer, and SHA-256 hash-bound approval (`409` invalidation handling) work end-to-end in scripted mode; `baseline` and `baseline_info` modes render their documented layouts.
- **Verification Gate:** `npx tsc --noEmit && npm run build` + workspace scripted-mode integration verification.

### Milestone M5 (P1): Logistics Control Map & Operational Views (`override/frontend/`)
- **Exact File Targets:** `src/components/map/*` (`LogisticsControlMap`, `ModeMarkerLayer`, `MovingVehicleLayer`, `WarehouseHubLayer`, `RouteLaneLayer`, `ParcelLookupBar`, `AddParcelModal`, `ParcelDetailCard`), `src/components/operations/*` (`InventoryTable`, `ShipmentsOrdersTabs`, `ParcelsAndShipmentsView`, `CustomerOrdersTable`), `src/pages/LogisticsMapPage.tsx`, `src/pages/InventoryPage.tsx`, `src/pages/ShipmentsOrdersPage.tsx`.
- **Acceptance Criteria:**
  1. `/logistics/map` renders MapLibre GL with all seeded parcels across all 4 modes (`Road / Truck` `Truck`, `Rail` `TrainFront`, `Air` `Plane`, `Sea / Maritime` `Ship` — never colour alone), moving vehicles, warehouses, lanes, disruptions, and permanent `"Simulated data"` / `"Simulated positions"` labels.
  2. Searching/selecting any parcel ID (in `ParcelLookupBar` or `Cmd+K` `cmdk` palette) highlights its marker, pans/focuses the map (`map.flyTo`), and opens `ParcelDetailCard` with matching 3D asset and coordinates. Unknown IDs show an explicit written empty state.
  3. Submitting `AddParcelModal` persists via `POST /api/v1/parcels`, renders the new parcel at its coordinates, and immediately highlights & pans to it (`400`/`409` handled inline).
  4. `/inventory` and `/shipments` / `/orders` tabs render live backend data and update on `action.executed` or parcel creation.
- **Verification Gate:** `npx tsc --noEmit && npm run build` + map 4-mode & parcel CRUD/highlight verification.

### Milestone M6 (P2): Governance Views & Worst-Case UI Resilience (`override/frontend/`)
- **Exact File Targets:** `src/components/governance/*` (`ApprovalsTable`, `ApprovalInspectionModal`, `ActivityAuditTable`, `AuditPayloadDrawer`), `src/pages/ApprovalsPage.tsx`, `src/pages/ActivityPage.tsx`, worst-case resilience test fixtures across components.
- **Acceptance Criteria:**
  1. `/approvals` lists global approvals with status/task filters, hash & before/after inspection, `operations_manager` approve/reject, and `409` invalidation handling.
  2. `/activity` lists global chronological audit events with task/actor/type filters and JSON payload drawer.
  3. Every panel across all 7 destinations implements written skeleton, empty, and error states, zero emoji, `tabular-nums`, and passes the worst-case stress fixture (`"Sri Venkateshwara Auto Components (Peenya) Pvt. Ltd."`, 7-digit IDs, `₹1,24,500`, 3-line constraints, 0 items, `999+` counts, non-Latin UTF-8) without overflow.
- **Verification Gate:** `npx tsc --noEmit && npm run build` + component/resilience audit.

### E2E Testing Track & Milestone M7 (Final Verification & Tier 5 Hardening)
- **Exact File Targets:** `override/frontend/e2e/` Playwright specs + `TEST_INFRA.md` + `TEST_READY.md`.
- **Scope:** Sequential Playwright verification (Tiers 1–4): login -> `/overview`, 7-destination navigation, P0 workspace interruption & approval, P1 4-mode `/logistics/map` + existing parcel highlight + new parcel add/highlight, P2 governance, and worst-case resilience; followed by Tier 5 adversarial white-box Challenger -> Worker -> Reviewer hardening.
- **Living Memory Rule:** Every milestone (`M1`–`M7` & `E2E`) MUST append its completion summary, architectural decisions, implemented routes/components/endpoints, and verified test/build results to `/home/sanjuxdev/Desktop/override/override/frontend-memory.md` (and `memory.md`).

---

## 4. Non-Negotiable "Never Drop" Invariants (`C1`–`C13`)

No showcase polish, glassmorphism, 3D visual, or library addition may ever weaken:
- **`C1`–`C3`:** Zero LLM-invented figures (explanation numeric guard stays active), zero LLM operational writes, zero approval bypass (server-side role + revision + SHA-256 `payload_hash` + transactional revalidation).
- **`C4`–`C6`:** Planner loads active constraints from Postgres; real interruption (`revision + 1`, `superseded`, coroutine cancel); single `commit_run_output` guard (`StaleRunError`).
- **`C7`, `C12`, `C13`:** Permanent `"Simulated data"` / `"Simulated positions"` labels; typed text always draft-then-confirm; scripted fallback off by default and labelled `"Scripted agent"`.
- **No client-side business logic:** Availability, planning, compliance, and diffs stay 100% on FastAPI; `zustand` holds ephemeral UI/map highlight state only.
