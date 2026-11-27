# Design

Related: [Agent interaction model](AGENT_INTERACTION_MODEL.md) · [API contracts](API_CONTRACTS.md) · [Demo plan](DEMO_PLAN.md) · [Rules, section 5](RULES.md#5-frontend-conventions) · Design System Mapping (`override/override-docs-v2/docs/DESIGN_SYSTEM_MAPPING.md`) · Figma Specs (`override/override-docs-v2/docs/FIGMA_SPECS.md`)

## 1. Direction

OVERRIDE is an operations control platform where a human operations manager and an agent collaborate on persistent logistics tasks and monitor simulated network movements. It should read as calm, dense, engineered software — pairing **layered frosted glassmorphism**, **purposeful 3D logistics visual assets**, and **Apple-style fluid spring motion** with industrial precision and strict data legibility.

Why generated UIs look generic: coding agents fall back on decorative AI tropes, neon gradients, ungrounded chat-only layouts, and unreadable low-contrast badges. This document forbids those patterns while codifying the approved R6/R7 showcase system.

### 1.1 Banned patterns

| Banned | Use instead |
|---|---|
| Neon colours, glowing AI halos, heavy opaque drop-shadow blobs, or uncontrolled multi-hue backgrounds | Cool neutral canvas (`#F6F7F9`) with subtle ambient tint (`<= 4.5%` opacity), frosted glass surfaces (`--glass-bg*`), hairline specular borders (`--glass-border`), and calibrated elevation shadows (section 2.1, 2.4) |
| Stacking a light translucent surface directly on another light translucent surface | Use `--glass-bg-elevated` (`0.86`) for modals/drawers/popovers and `--glass-bg-sidebar` (`0.78`) for structural chrome so legibility never collapses |
| Emoji anywhere in the interface, including titles, buttons and empty states | `lucide-react` monochrome icons (`1.75px` stroke, section 2.3), or plain text |
| Sparkle, magic-wand, brain or "AI" iconography; the word "AI" as a badge | Plain labels: "Agent", "Run", "Plan" |
| Chat bubbles as the main workspace layout | A timeline of typed rows plus the 12 integrated workspace components (sections 4, 6–10). Chat bubbles appear only in baseline modes, because that is the thing being compared. |
| Centred marketing hero blocks, stock photos, generic mascots, or decorative confetti | Left-aligned dense operational layouts paired with **purposeful 3D logistics assets** (vehicles, parcels, warehouse hubs — section 2.5) |
| Identical type size and weight for everything | The hierarchy in section 2.2 |
| Spinner as the only loading state | Skeleton rows matching final layout geometry (section 12) |
| Placeholder text ("Lorem ipsum", "Item 1", "John Doe") | Realistic seed text and the worst-case stress fixture (section 13) |

### 1.2 Principles

- **Do:** layered frosted glass over a cool neutral canvas, calibrated `1px` borders, tabular mono numbers, compact operational rows, plain labels, custom 3D logistics assets, critically damped springs (`prefers-reduced-motion` gated), and one saturated colour reserved for the human's interventions (`--human` / `--human-ink`).
- **Light theme primary** for control-room and projector clarity, with full `@media (prefers-reduced-transparency: reduce)` and `@media (prefers-contrast: more)` solid fallbacks.
- Every element on screen answers an operational or collaboration question in section 3.

## 2. Tokens

### 2.1 Colour

#### Canvas and Glass Surfaces

| Token | Value | Use |
|---|---|---|
| `--bg-canvas` | `#F6F7F9` | Cool neutral app background (replaces legacy `#F4F5F0` for frosted glass legibility) |
| `--bg-canvas-ambient` | `radial-gradient(1200px 700px at 15% 0%, rgba(31, 95, 191, 0.045), transparent 60%), radial-gradient(900px 600px at 90% 10%, rgba(15, 118, 110, 0.035), transparent 55%), #F6F7F9` | Subtle ambient depth behind frosted surfaces |
| `--glass-bg` | `rgba(255, 255, 255, 0.72)` | Primary frosted glass panels and cards (`backdrop-filter: var(--glass-blur)`) |
| `--glass-bg-sidebar` | `rgba(248, 249, 252, 0.78)` | Heavier structural glass for the persistent sidebar |
| `--glass-bg-elevated` | `rgba(255, 255, 255, 0.86)` | Modals, slide-over drawers, popovers, dropdowns (`backdrop-filter: var(--glass-blur-elevated)`) |
| `--glass-bg-map-overlay` | `rgba(255, 255, 255, 0.88)` | Floating controls, lookup bar, and detail cards over MapLibre GL |
| `--glass-border` | `rgba(17, 19, 24, 0.09)` | Crisp `1px` outer border on glass panels and control dividers |
| `--glass-border-strong` | `rgba(17, 19, 24, 0.14)` | Elevated modal/drawer borders and active focus containers |
| `--glass-highlight` | `inset 0 1px 0 0 rgba(255, 255, 255, 0.85)` | Top specular catch-light on glass surfaces |
| `--glass-blur` | `blur(16px) saturate(160%)` | Default frosted glass filter |
| `--glass-blur-elevated` | `blur(24px) saturate(180%)` | Elevated floating chrome filter |

Under `@media (prefers-reduced-transparency: reduce)` or `[data-reduced-transparency="true"]` (toggled in Settings), `--glass-bg`, `--glass-bg-elevated`, and `--glass-bg-map-overlay` resolve to `#FFFFFF`, `--glass-bg-sidebar` resolves to `#F8F9FC`, and blur filters resolve to `none`.

#### Semantic Ink, Borders, and Badges (WCAG 2.1 AA Verified)

| Token | Value | Use |
|---|---|---|
| `--foreground` | `#111318` | Primary text and the neutral primary button (`17.33:1`–`18.23:1` on canvas/glass) |
| `--muted-strong` | `#4B505B` | Secondary table labels and subtle headings (`7.54:1`–`7.93:1`) |
| `--muted-foreground` | `#5C616B` | Secondary text, metadata, timestamps (`5.80:1`–`6.10:1` AA) |
| `--border` | `#E5E7EB` | Solid control borders and table row hairlines |
| `--human` | `#D9480F` | **Human interventions** structural accents: `3px` constraint bars, icons, active constraint lanes (`4.01:1`–`4.22:1` >= 3:1 AA UI) |
| `--human-ink` | `#BD3B09` | **Human text, badges, and solid CTA fills** (`4.79:1` on `--human-soft`, `5.54:1` with `#FFFFFF` text, `5.43:1` on glass — AA >= 4.5:1) |
| `--agent` | `#1F5FBF` | **Agent activity**, findings, agent questions (`5.16:1` on `--agent-soft`, `5.98:1` on glass — AA >= 4.5:1) |
| `--ok` | `#1E7B4D` | On time, compliant, executed (`4.57:1` on `--ok-soft`, `5.16:1` on glass — AA >= 4.5:1) |
| `--warn` | `#B26A00` | Delayed dashed routes, stale borders, warning icons (`3.95:1`–`4.16:1` >= 3:1 AA UI) |
| `--warn-ink` | `#8F5300` | **Warning/stale text and badges** (`5.42:1` on `--warn-soft`, `6.05:1` on glass — AA >= 4.5:1) |
| `--danger` | `#B3261E` | Violation, shortage, failed (`5.38:1` on `--danger-soft`, `6.41:1` on glass — AA >= 4.5:1) |

Soft badge backgrounds (used only behind text/icons of their matching ink token):
- `--human-soft: #FDEBE2` (pair with `--human-ink`)
- `--agent-soft: #E4EDFA` (pair with `--agent`)
- `--ok-soft: #E3F3EA` (pair with `--ok`)
- `--warn-soft: #FBEFD9` (pair with `--warn-ink`)
- `--danger-soft: #FBE4E2` (pair with `--danger`)

#### Transport Mode Palette (Collision-Free with Semantic Status Tokens)

| Canonical Mode | UI Label | Lucide Icon (`1.75px`) | Soft Fill | Ink Text (AA) | Map Marker Fill (`#FFF` text) |
|---|---|---|---|---|---|
| `road` | `Road / Truck` | `Truck` | `#F1F5F9` | `#1E293B` (`13.35:1`) | `#334155` (`10.35:1`) |
| `rail` | `Rail` | `TrainFront` | `#EDE9FE` | `#4C1D95` (`9.23:1`) | `#5B21B6` (`8.98:1`) |
| `air` | `Air` | `Plane` | `#E0F2FE` | `#075985` (`6.59:1`) | `#0369A1` (`5.93:1`) |
| `sea` | `Sea / Maritime` | `Ship` | `#CCFBF1` | `#115E59` (`6.73:1`) | `#0F766E` (`5.47:1`) |

Decisions preserved:
- **No brand green.** `--ok` is reserved exclusively for compliant/executed status. The neutral primary button (`Create task`, `Select`, `Sign in`) uses `--foreground` (`#111318`) with white text. `--human` / `--human-ink` is reserved exclusively for human interventions and approvals.
- **Colour is never the only signal.** Status and transport mode colours always appear paired with a visible text label and/or a `lucide-react` icon.

### 2.2 Typography

IBM Plex Sans for interface text, IBM Plex Mono for ids, coordinates, quantities, costs, timestamps and countdowns, always with `font-variant-numeric: tabular-nums` so figures never shift when updating. No other typefaces.

| Role | Size / weight | Tracking / leading | Example |
|---|---|---|---|
| Key metric | `24px / 600` | `-0.02em` / `1.2` | `"3 of 4 orders on time"`, `"₹4,800"` |
| Page heading | `20px / 600` | `-0.015em` / `1.3` | `"Operations Overview"`, `"SHP-1001 delay"` |
| Panel title | `12px / 600`, uppercase | `+0.06em` / `1.3` | `"CONSTRAINTS"`, `"CONTROL & GOVERNANCE"` |
| Body | `14px / 400` | `0` / `1.5` | Row summaries, constraints, explanations |
| Metadata | `12px / 400`, `--muted-foreground` | `+0.01em` / `1.4` | Timestamps, revision numbers, mono ids |

### 2.3 Icons

`lucide-react` only, uniform `1.75px` stroke width, `16px` in rows/badges and `20px` in buttons/sidebar navigation, monochrome (`currentColor`). Icons never carry meaning alone: every icon has a visible label or accessible name (`aria-label`). Zero emoji; zero multi-colour or filled decorative icons.

### 2.4 Shape, spacing, shadows, and control size

- **Spacing grid:** every padding, margin, and gap uses the 4px scale (`0, 4, 8, 12, 16, 24, 32, 40, 48, 64`, with `2px` reserved for hairlines/gaps).
- **Tailwind radius scale & nested radius formula:** `4px` (`sm`, compact badges), `8px` (`md`, buttons, inputs, option/question cards), `12px` (`lg`, drawers, nested glass cards), `16px` (`xl`, top-level glass panels, modals), `9999px` (`full`, pills, status beacons). When a rounded element sits inside another with `gap < 32px`, compute `innerRadius = max(4, outerRadius - padding)`.
- **Elevation shadows:**
  - `--glass-shadow`: `0 8px 24px -6px rgba(17, 19, 24, 0.07), 0 1px 3px rgba(17, 19, 24, 0.04)` (glass cards and map overlays)
  - `--glass-shadow-elevated`: `0 20px 48px -12px rgba(17, 19, 24, 0.16), 0 4px 12px rgba(17, 19, 24, 0.06)` (modals, slide-over drawers, popovers)
- **Control sizes:** On desktop (`>= 1024px`), primary actions (`Send`, `Interrupt and apply`, `Answer`, `Select`, `Approve and execute`, `Reject`, `+ Add Parcel`) are at least `40px` high; dense row controls (`Edit`, `Remove`, toggles) are at least `32px` high with `8px` spacing. On mobile (`< 768px`), interactive touch targets expand to at least `44 x 44px`.

### 2.5 Purposeful 3D Visual Assets

Six domain-specific 3D logistics assets represent physical entities across Overview cards, Detail drawers, and MapLibre markers without external stock images or decorative filler:

1. `Truck3D` (`road`) — Cab + ribbed freight container + twin axle wheels
2. `Train3D` (`rail`) — Aerodynamic locomotive nose + container wagon + bogies
3. `Aircraft3D` (`air`) — Swept-wing cargo fuselage + nacelles + altitude drop shadow
4. `Vessel3D` (`sea`) — Container ship hull + stacked TEU cargo blocks + bridge + wake
5. `ParcelCrate3D` (parcels) — Isometric reinforced crate + seam + barcode face + highlight ring
6. `WarehouseHub3D` (warehouses) — Isometric hub with loading bays + status beacon

**Rendering architecture:** Interactive showcase cards render lightweight Three.js / `@react-three/fiber` scenes paired with crisp axonometric 30-degree **isometric 3D SVG** assets (`src/components/3d/`) for MapLibre GL `HTMLElement` markers (`32px`/`44px`), instant CSS-token tinting, headless/reduced-motion fallbacks, and direct Figma vector portability. Hover lift is capped at `translateY(-2px)` (`2deg` subtle tilt in 3D canvases); continuous idle spinning/bobbing loops are prohibited.

### 2.6 Fluid Spring Motion

All motion follows Apple *Designing Fluid Interfaces* principles and respects `@media (prefers-reduced-motion: reduce)` plus the in-app Settings `reduced_motion` toggle:

- **Default UI springs (`motion`):** Critically damped (`bounce: 0`, `duration: 0.35s` / CSS fallback `cubic-bezier(0.22, 1, 0.36, 1)` in `320ms`) for panels, drawers, modals, and tabs.
- **Pointer-down press feedback:** Instant `transform: scale(0.985)` in `100ms ease-out` on `:active` (never delayed until `click`).
- **Symmetric spatial paths:** Drawers (`SettingsDrawer`, `EvidenceViewer`, `WhatIfDrawer`, `AuditPayloadDrawer`, `Vaul` mobile sheets) enter and exit along the exact same edge and axis.
- **Interruptible map focus:** MapLibre `flyTo({ duration: 650, essential: false })` immediately yields to user pointer/wheel input.
- **Numeric transitions:** `NumberFlow` animates metric updates with `tabular-nums` and falls back to instant swap when reduced motion is enabled.
- **Reduced motion fallback:** All slides, springs, and pulses convert to `<= 150ms` static/opacity cross-fades with `transform: none !important`.

## 3. Information hierarchy

1. Where am I in the operations network, and is the data simulated? (sidebar + status bar)
2. What is the task and whose move is it? (task header + agent status bar)
3. What has the human required? (constraints)
4. What is the agent doing or asking? (activity timeline)
5. What is the current plan and what changed? (plan comparison & history)
6. Where are the parcels, vehicles, shipments, and stock? (control map & operational tables)

## 4. Layout and 7-destination navigation

OVERRIDE uses a **persistent 3-section sidebar shell** (`AppShell` + `PersistentSidebar`) plus a bottom **Settings** drawer across responsive breakpoints (`1440px` desktop `260px` sidebar, `1024px` compact `72px` icon rail, `390px` mobile slide-out `Vaul`/glass drawer):

| Section | Destination | Route | Role |
|---|---|---|---|
| **WORKSPACE** | Operations Overview | `/overview` | **Post-login landing page.** Live operational KPIs, `SHP-1001` disruption summary, 4-mode parcel breakdown with 3D thumbnails, active tasks & pending approvals. |
| **WORKSPACE** | Human-Agent Workspace | `/workspace`, `/workspace/:taskId` | **P0 collaboration hub.** Task list table (`/workspace`) and 3-column task workspace (`/workspace/:taskId`) hosting all 12 integrated components. |
| **OPERATIONS** | Logistics Control Map | `/logistics/map` | **P1 interactive map.** MapLibre GL view of all simulated parcels across all 4 modes, moving vehicles, warehouses, lanes, disruptions, Parcel ID lookup/highlight (`Cmd+K` via `cmdk` or search bar), and Add Parcel modal. |
| **OPERATIONS** | Inventory & Warehouses | `/inventory` | Warehouse stock table (`on_hand`, `reserved`, `blocked`, `available`, `incoming`), staleness badges, post-execution diffs. |
| **OPERATIONS** | Shipments & Orders | `/shipments`, `/orders` | Segmented tabs for delayed shipments + 4-mode parcel directory (`Locate on Map` links) and customer orders. |
| **CONTROL & GOVERNANCE** | Approvals & Decisions | `/approvals` | Global filterable approval queue, action/before-after/SHA-256 hash inspection, approve/reject (`operations_manager`), `409` invalidation handling. |
| **CONTROL & GOVERNANCE** | Activity & Audit Trail | `/activity` | Global chronological task events & decisions with task/actor/type filters and payload inspection drawer. |
| **Footer** | Settings | Drawer (`SettingsDrawer`) | Agent mode (`llm`/`scripted`), `"Simulated data"` & `stale_inventory_hours`, `Reduced Motion` & `Reduced Transparency` toggles, S1/S2 Demo Reset (`operations_manager`). |
| **Auth** | Sign In | `/signin` | Centered `420px` elevated glass card with `WarehouseHub3D` + `ParcelCrate3D` vignette; routes to `/overview` on success. |

### `/workspace/:taskId` 3-Column Grid (12 Integrated Components)

```
+--------------+--------------------------------------------------------------------+
| PERSISTENT   | SHP-1001 delay | [Agent working · rev 2] | Simulated data | user   |
| SIDEBAR      +------------------+------------------------------+------------------+
| (260px)      | 1. TaskHeader &  | SITUATION (55%)              | 2. AgentStatusBar|
|              | 7. ConstraintEd. |   Mini Map / Inventory tabs  | 3. CollabTimeline|
| WORKSPACE    | 6. Intervention  |------------------------------| 4. AgentActivity |
|  Overview    |    Controller    | 9. PlanComparison            |    Feed          |
|  Workspace   | 8. SharedContext | 10. PlanHistory (What chg.)  | 5. Instruction   |
|              |    Panel         | 11. ApprovalPanel (Modal)    |    Composer      |
| OPERATIONS   |                  | 12. EvidenceViewer (Drawer)  |    + DraftCard   |
|  Control Map |                  |                              |                  |
|  Inventory   |                  |                              |                  |
|  Shipments   |                  |                              |                  |
|              |                  |                              |                  |
| GOVERNANCE   |                  |                              |                  |
|  Approvals   |                  |                              |                  |
|  Activity    |                  |                              |                  |
|  [Settings]  |                  |                              |                  |
+--------------+------------------+------------------------------+------------------+
```

- Desktop (`1440px`): Sidebar `260px` (collapsible to `72px` when inspecting wide plan diffs), Left constraints column `280px`, Centre situation/plan flexible (`55%` top / `45%` bottom with draggable divider), Right activity + pinned composer `360px`.
- Tablet (`1024px`): Sidebar `72px` icon rail; Left+Centre stacked/tabbed beside Right `340px` column.
- Mobile (`390px`): Top bar with sidebar drawer trigger + segmented switcher (`Activity` | `Plan` | `Constraints` | `Map`) so all 12 components remain accessible without horizontal overflow.

## 5. Status bar

A single badge states the task status in words (preserved verbatim):

| Status | Badge text | Colour token |
|---|---|---|
| `active` | Agent working | `--agent` / `--agent-soft` |
| `awaiting_human` | Your decision needed | `--warn-ink` / `--warn-soft` |
| `awaiting_approval` | Approval required | `--human-ink` / `--human-soft` |
| `paused` | Paused | `--muted-strong` / neutral glass |
| `executing` | Applying approved actions | `--agent` / `--agent-soft` |
| `completed` | Completed | `--ok` / `--ok-soft` |
| `cancelled` | Cancelled | `--muted-strong` / neutral glass |
| `failed` | Agent run failed · Retry | `--danger` / `--danger-soft` |

Next to it: revision number (`rev N` in mono), a permanent **"Simulated data"** label, **"Scripted agent"** when `agent_mode` is `scripted`, and a **"Baseline"** or **"Baseline + information"** banner in those modes (section 12).

## 6. Constraints panel

- Each active constraint is a row with a human-coloured left edge (`3px` `--human`), type label, plain-language summary (`"Reserve 100 units of CU-450 for Apex Motors at BLR"`), the revision it was added in, and `Edit` / `Remove` controls (`>= 32px` height).
- Constraints created from a typed message show the original text beneath: *From your message: "..."*, with **Undo**.
- **+ Add constraint** opens a typed form (`reserve_stock`, `allow_transfer`, `transport_budget`, `exclude_warehouse`, `customer_priority`): selects populated from the snapshot and numeric inputs. No free text.
- Removed constraints are listed in a collapsed `"Removed"` section.
- The panel is enabled in every non-terminal status, **including while the agent is working**.

## 7. Agent activity

A vertical timeline rendered from `task_events` (`CollaborationTimeline` + `AgentActivityFeed`), newest at the bottom, grouped by `run_id`:

| Element | Appearance |
|---|---|
| Run header | `"Run 2 · replan · started by: reservation added"` |
| Running activity | Agent-coloured spinner (`--agent`), label in present tense (`"Checking inventory for CU-450"`) |
| Completed activity | Check icon, one-line summary, expandable to the structured `result` |
| Reused finding | Listed under the new run header as `"Reused from run 1"`, muted |
| Discarded activity | Struck through, labelled `"Discarded: superseded by your change"` |
| Superseded run | Header struck through, labelled `"Superseded"` |
| Human intervention | Full-width row with `3px` `--human` edge: `"You added: Reserve 100 units for Apex Motors"` |
| Agent question | Highlighted bordered card (section 9) |
| Explanation rejected | System row: `"Explanation replaced by template: it contained a figure not in the results"`. Visible, not hidden. |
| Stale result discarded | Small system row. Shown in a `"Details"` toggle. |

When an intervention arrives during a run, the user sees three things at once: their intervention row, the previous run marked `Superseded`, and the new run starting. Do not collapse these.

### 7.1 Instruction box and draft card (`InstructionComposer`)

The instruction box (bottom of the right column) is a single-line input with the label `"Instruct the agent"` (`Ctrl/Cmd + I`). Typed text **never changes the task by itself**. Submitting it requests `POST /tasks/{id}/constraints/parse` and displays a floating glass **DraftPreviewCard** directly above the input:

- The structured constraint(s) the text was read as, in plain language.
- Resolved assumptions (`"Warehouse not stated; using BLR, the fulfilment warehouse of ORD-2001"`).
- A feasibility line from the backend (`"100 requested; 50 available at BLR"`).
- Buttons: **Apply** (`--human-ink` fill; reads **Interrupt and apply** while a run is active), **Edit**, **Discard**.
- If the text is ambiguous, the card lists `ambiguities` and offers **Edit** and **Use the form**; no constraint is proposed.

The running agent is untouched until **Apply** / **Interrupt and apply** is pressed. In baseline modes the box is a plain chat input disabled while a run is active (section 12).

## 8. Plan panel (`PlanComparison`, `PlanHistory`, `EvidenceViewer`, `SharedContextPanel`)

- Header: version selector (`v2`, `v1`), status of the selected version, and a **What changed** toggle.
- **What changed:** a compact list from `changes`: `constraints_added`, `constraints_removed`, `options_added`, `options_removed`, and each order's outcome before and after (`orders`).
- **Options comparison:** one column per option, rows for transfer quantity, transfer cost, orders on time, units late, each order's outcome, and stock remaining per warehouse. Quantities and costs are tabular, right-aligned and mono (`tabular-nums`). Differences between options are bold.
- Each option column has a **compliance row** listing every active constraint with a check or violation message.
- **Relaxations** appear below the table as plain statements: `"Full on-time coverage needs ₹6,000 (₹1,200 over your budget)."` + **Try this**, which opens `WhatIfDrawer` prefilled.
- **Evidence** link per option opens `EvidenceViewer` slide-over drawer showing raw structured findings for `evidence_activity_ids`.
- **Agent explanation** is shown under the table in a bordered block labelled `"Agent's explanation"`. Figures in the table come from structured data; the explanation is commentary. If replaced by the template, the block is labelled `"Template explanation"`.
- Actions per option: **Select** (`--foreground`, compliant options only) and **Reject** (opens reason modal).
- Superseded versions are read-only and visibly labelled `"Superseded"`.

**What-if drawer (`WhatIfDrawer`):** a `12px`-radius elevated glass drawer with editable copies of constraints (`POST /tasks/{id}/scenarios/evaluate`). **Evaluate** shows resulting options beside the current plan, labelled `"What-if: not applied"`. **Apply as constraints** converts it into a real intervention.

## 9. Agent question

A bordered glass card in the activity column and a banner above the plan panel:

- The agent's wording (`prompt`).
- Backend-generated choices as radio rows with their facts (`"Mysuru to Bengaluru: 160 available, ₹40 per unit, 1 day"`), figures in mono.
- Optional typed fields relevant to the choice (`budget`).
- **Answer** button (`--human-ink`). Answering is an intervention.

## 10. Approval (`ApprovalPanel` & `ApprovalModal`)

An elevated glass modal dialog (`16px` radius, `--glass-bg-elevated`, `--glass-shadow-elevated`) that cannot be dismissed by clicking outside (`disableBackdropDismiss=true`):

- Title: `"Approve these actions?"`
- A list of `proposed_actions` in plain language, each with its mono figures.
- **Before and after** table for affected inventory.
- The constraints the plan satisfies.
- `payload_hash` (`sha256:...`) displayed in a mono pill for verification.
- Statement: `"These actions change simulated operational records."`
- Buttons: **Approve and execute** (`--human-ink`), **Reject** (asks for a reason), **Back**.
- Users with role `viewer` see the dialog without **Approve and execute**.

If the approval is invalidated while open (or on `409 approval_not_pending` / `409 approval_payload_mismatch`), the dialog displays `"This approval is no longer valid because the task changed"` and only **Close**.

After execution, the plan panel shows an `"Executed"` record: who approved, when, and each action with its result.

## 11. Logistics Control Map (`/logistics/map`) & Inventory (`/inventory`)

- **MapLibre GL** canvas on `/logistics/map` (and compact situation view inside `/workspace/:taskId`), centred on India's logistics corridors, muted light base style.
- **Permanent honesty labels:** A floating bottom-left glass badge always reads **"Simulated positions"** and **"Simulated data"** alongside the 4-mode legend.
- **4-Mode Simulated Parcels (`GET /api/v1/parcels`):** Every parcel renders at `[position_lng, position_lat]` with its mode colour, Lucide `1.75px` icon, and parcel ID label (colour never alone):
  - `road` (`Road / Truck`, `Truck` icon, `#334155` / `#F1F5F9` / `#1E293B`)
  - `rail` (`Rail`, `TrainFront` icon, `#5B21B6` / `#EDE9FE` / `#4C1D95`)
  - `air` (`Air`, `Plane` icon, `#0369A1` / `#E0F2FE` / `#075985`)
  - `sea` (`Sea / Maritime`, `Ship` icon, `#0F766E` / `#CCFBF1` / `#115E59`)
- **Parcel ID Lookup & Highlight (`ParcelLookupBar` + `cmdk` `Cmd/Ctrl + K`):** Searching or selecting any parcel ID highlights that parcel marker on the map (`1.25x` scale, `--human-ink` focus ring + pulse halo when reduced motion is off), interruptibly pans/focuses the map (`map.flyTo`), and slides in `ParcelDetailCard` (displaying the corresponding 3D asset + `ParcelCrate3D`, mono `[lat, lng]`, route, ETA, and `"Simulated position"` notice). Unknown IDs render an explicit `"No parcel found matching ID ..."` inline empty state.
- **Add Parcel (`AddParcelModal` -> `POST /api/v1/parcels`):** Operations managers can add a parcel (ID, current location name, lat/lng or corridor preset, transport mode `road`/`rail`/`air`/`sea`, status, origin/destination, ETA). On `201`, the parcel immediately renders at its coordinates, is highlighted, and pans into focus. `400`/`409 parcel_exists` errors display inline.
- **Warehouses (`WarehouseHubLayer`):** `WarehouseHub3D` / square markers (`BLR`, `MYS`, `MAA`) showing code and `available` units; shortage warehouses have a `--danger` outline.
- **Delayed shipments & moving vehicles (`MovingVehicleLayer`, `RouteLaneLayer`):** Dashed `--warn` line from origin to destination, vehicle marker at simulated position (`"SHP-1001 · delayed · ETA Day 5"`).
- **Transfer lanes:** Thin neutral lines when available, `--human` when enabled by a constraint, `--agent` with quantity label when part of the selected option, solid `--ok` when executed.
- **Customers:** Small dots for affected orders, coloured by outcome in the current plan.

**Inventory view (`/inventory` & workspace Inventory tab):** Table with one row per warehouse (`on_hand`, `reserved`, `blocked`, `available`, `incoming`) and `WarehouseHub3D` thumbnails. A stale record shows `"Stale · last verified 10 days ago"` in `--warn-ink` / `--warn-soft`. After execution, changed cells show the previous value struck through beside the new one (`160 -> 40`).

## 12. Modes, states and empty views

### Baseline modes

Deliberately conventional comparison layout using the same design tokens: a single chat column with the map and inventory read-only beside it. No constraints panel; input disabled while the agent runs. The approval dialog is identical.

| Mode | Banner | Timeline and plan history |
|---|---|---|
| `baseline` | `"Baseline: prompt-and-wait"` | Hidden. A `"Working..."` indicator only. |
| `baseline_info` | `"Baseline + information"` | Read-only timeline, findings, plan versions and What changed are visible. Input still disabled while the agent runs; no constraints panel. |

`baseline_info` exists to separate the effect of seeing the agent's work from the effect of being able to interrupt it (see Evaluation Plan in `override/override-docs-v2/docs/EVALUATION_PLAN.md`).

### Loading, empty and error states

Every panel across all 7 destinations has all three states written out in plain text, with no spinner as the only signal:

- **Loading:** skeleton rows/cards with the final layout geometry (`Skeleton` primitive), pulsing softly between `rgba(17,19,24,0.07)` and `rgba(17,19,24,0.12)`. No shimmer gradient. Pulsing is disabled under `prefers-reduced-motion` / Settings `reduced_motion`.
- **Empty:** a two-part sentence saying what is missing and what happens next — never a bare `"No data"`:
  - Plan: `"No plan yet. The agent has finished 2 of 4 investigation steps."`
  - Constraints: `"No constraints. The agent plans from stock data alone. Add one when you know something the data does not."`
  - Question open: `"Waiting for your answer on the Mysuru or Chennai lane."`
  - Task list (`/workspace`): `"No tasks. Create one for a delayed shipment."`
  - Map lookup (`/logistics/map`): `"No parcel matches ID 'PCL-9999'. Check the ID or clear the search filter."`
  - Approvals (`/approvals`): `"No approvals match this filter. Select an option in a workspace task to create one."`
  - Activity (`/activity`): `"No audit events match the active filters. Clear filters or create a task to record events."`
- **Error:** clear failure message + **Retry** button (`"Could not load operational snapshot. Retry."`); on `409 revision_conflict`, `"The task changed. Review and try again."`.

## 13. Realistic content

Layouts are built and tested against real text lengths. No placeholder strings in fixtures, stories, or screenshots.

- Use seed data verbatim: customers `"Apex Motors"`, `"Kaveri Retail"`, `"Nandi Engineering"`, `"Southline Traders"`; `"Bengaluru DC"`; `"Pune supplier"`; parcels `PCL-4001`.. across `road`, `rail`, `air`, `sea`.
- Keep one **worst-case stress fixture** used in component tests: `"Sri Venkateshwara Auto Components (Peenya) Pvt. Ltd."`, a 7-digit order/parcel ID, `₹1,24,500`, a 3-line constraint summary, 0 items, `999+` counts, and non-Latin UTF-8 strings (`"பெங்களூரு"` / `"ಮೈಸೂರು"`). Nothing may overflow or truncate silently; truncated text exposes the full value in a `Tooltip` and accessible name (`min-w-0` + `truncate`).
- Show Indian number grouping for rupee amounts (`₹1,24,500`) and plain grouping for unit counts.

## 14. Accessibility

- All text and background pairs meet WCAG 2.1 AA (`>= 4.5:1` body/badges, `>= 3.0:1` large text and UI borders/icons), including `--human-ink` (`#BD3B09`) and `--warn-ink` (`#8F5300`) badge/button pairs.
- Every control is keyboard reachable. `Ctrl/Cmd + I` focuses the workspace instruction box; `Ctrl/Cmd + K` opens the parcel/navigation command palette (`cmdk`).
- Timeline updates announce via `aria-live="polite"`; agent questions and approval requests use `assertive`.
- Dialogs trap focus and restore it on close.
- Status and transport mode are always text + colour + Lucide icon.
- Spring motion and glass translucency respect `@media (prefers-reduced-motion: reduce)`, `@media (prefers-reduced-transparency: reduce)`, `@media (prefers-contrast: more)`, and Settings drawer overrides.

## 15. Review checklist for every screen

- [ ] Layered glassmorphism (`--glass-bg*`, `--glass-border`, `--glass-blur`) with no light-glass-on-light-glass stacking and solid reduced-transparency fallback
- [ ] Purposeful 3D logistics assets (`Truck3D`, `Train3D`, `Aircraft3D`, `Vessel3D`, `ParcelCrate3D`, `WarehouseHub3D`) with zero emoji, zero AI-sparkle icons, zero stock photos
- [ ] Apple-style critically damped spring motion (`prefers-reduced-motion` gated) and instant pointer-down feedback
- [ ] All spacing on the 4px grid; Tailwind radii (`4/8/12/16/full`) follow nested radius formula (`inner = outer - gap`)
- [ ] `IBM Plex Sans` + `IBM Plex Mono` (`tabular-nums`) only; `lucide-react` `1.75px` monochrome icons paired with text
- [ ] `--human` / `--human-ink` and `--agent` used strictly for their meanings; 4 transport mode palettes distinct and paired with icon + text
- [ ] Permanent `"Simulated data"` and `"Simulated positions"` labels visible
- [ ] Written skeleton, empty, and error states present on every panel
- [ ] Verified against the worst-case stress fixture (`"Sri Venkateshwara Auto Components (Peenya) Pvt. Ltd."`, 7-digit IDs, `₹1,24,500`, non-Latin UTF-8, zero/high counts)
