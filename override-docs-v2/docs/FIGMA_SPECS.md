# Figma Component & Frame Specifications (`OVERRIDE` Showcase)

> **Figma MCP Status Notice:** No Figma MCP server is connected in this environment (verified active MCP configuration: `21st-dev` only). Live Figma nodes and frames could not be pushed directly over MCP. All variable collections, text styles, effect styles, Auto Layout constraints, nested corner-radius math, component variant matrices, and multi-breakpoint frame blueprints below are structured for immediate import into Figma (via Figma Variables / Tokens Studio or Plugin API) in strict compliance with the `figma-designer`, `design-system`, and `apple-design` standards.

---

## 1. Figma File Architecture (6 Pages)

| Page Name | Contents |
|---|---|
| **`00 Tokens & Variables`** | `Foundations` showcase frame: `Core Colors` swatches (10+ shade ramps + `White-Alpha` / `Grayscale-Alpha`), `Color System` (`Light` primary + `Dark` spec columns), `spacing/*` bars, `radius/*` squares, `Effect/GlassBlur` styles, and `Text styles` (`IBM Plex Sans` + `IBM Plex Mono`). |
| **`01 Primitives & Glass Surfaces`** | Component sets for `Button` (5 types x 5 states x 2 sizes), `Badge` (semantic + 4 transport modes), `GlassPanel` (4 weights), `Input` / `Textarea` (7 states), `Select`, `Tabs`, `Table / Row`, `Skeleton`, `AlertBanner`, `Tooltip`. |
| **`02 3D Logistics Assets`** | Master axonometric 30-degree vector components (`Truck3D`, `Train3D`, `Aircraft3D`, `Vessel3D`, `ParcelCrate3D`, `WarehouseHub3D`) with `Size = 32 \| 64 \| 96` and `Mode` / `Status` variable bindings. |
| **`03 Domain Components`** | `PersistentSidebar` (`Expanded 260` / `Compact 72` / `Mobile Drawer`), `TopContextBar`, `SettingsDrawer`, `OverviewKpiCard`, all 12 Workspace components, Map floating components (`ParcelLookupBar`, `ParcelDetailCard`, `AddParcelModal`), `InventoryTable`, `ApprovalsTable`, `ApprovalModal`, `ActivityAuditTable`, `AuditPayloadDrawer`. |
| **`04 Desktop Frames (1440x900)`** | Complete `1440x900` frames: Sign-In + all 7 destinations + Workspace Baseline mode variant + Approval hash modal + Add Parcel modal + Settings drawer. |
| **`05 Responsive (1024x768 & 390x844)`** | Adapted tablet (`1024x768`, collapsed `72px` sidebar) and mobile (`390x844`, drawer sidebar, `44x44px` touch targets, stacked workspace tabs, bottom-sheet map detail card) frames. |

---

## 2. Variables, Effect Styles & Text Styles

### 2.1 Number Collections (`spacing` & `radius`)

- **`spacing` (`FLOAT`, scope `GAP` — bound to ALL Auto Layout padding & `itemSpacing`, zero raw numbers):**
  `spacing/0 = 0`, `spacing/25 = 2`, `spacing/50 = 4`, `spacing/75 = 8`, `spacing/100 = 12`, `spacing/200 = 16`, `spacing/300 = 24`, `spacing/400 = 32`, `spacing/500 = 40`, `spacing/600 = 48`, `spacing/700 = 64`.
- **`radius` (`FLOAT`, scope `CORNER_RADIUS`):**
  `radius/0 = 0`, `radius/4 = 4`, `radius/8 = 8`, `radius/12 = 12`, `radius/16 = 16`, `radius/full = 9999`.
- **Nested Radius Formula (Mandatory):** When `gap < 32`, `innerRadius = max(4, outerRadius - padding)`.
  - Example 1: Top-level `GlassPanel` (`radius/16`, `padding: spacing/200 [16]`) -> inner `Button` / `Input` uses `radius/8` (or `max(4, 16 - 16) -> 4` / `8` control token).
  - Example 2: `GlassPanel` (`radius/16`, `padding: spacing/50 [4]`) -> nested card uses `radius/12`.

### 2.2 Color Collections (`Core Colors` -> `Color System`)

- **`Core Colors` (raw hex + alpha opacity stored on variable):**
  - `Grayscale`: `00 (#FFFFFF)`, `50 (#F6F7F9)`, `100 (#F1F5F9)`, `200 (#E5E7EB)`, `600 (#5C616B)`, `700 (#4B505B)`, `950 (#111318)`.
  - `White-Alpha`: `72 (rgba(255,255,255,0.72))`, `86 (rgba(255,255,255,0.86))`, `88 (rgba(255,255,255,0.88))`, `85 (rgba(255,255,255,0.85))`.
  - `Grayscale-Alpha`: `Sidebar-78 (rgba(248,249,252,0.78))`, `950-09 (rgba(17,19,24,0.09))`, `950-14 (rgba(17,19,24,0.14))`, `950-32 (rgba(17,19,24,0.32))`.
  - `Human` (Orange): `100 (#FDEBE2)`, `500 (#D9480F)`, `700 (#BD3B09)`.
  - `Agent` (Blue): `100 (#E4EDFA)`, `500 (#1F5FBF)`.
  - `Green` (Ok): `100 (#E3F3EA)`, `500 (#1E7B4D)`.
  - `Yellow` (Warn): `100 (#FBEFD9)`, `500 (#B26A00)`, `800 (#8F5300)`.
  - `Red` (Danger): `100 (#FBE4E2)`, `500 (#B3261E)`.
  - `Mode-Road`: `100 (#F1F5F9)`, `600 (#334155)`, `800 (#1E293B)`.
  - `Mode-Rail`: `100 (#EDE9FE)`, `600 (#5B21B6)`, `800 (#4C1D95)`.
  - `Mode-Air`: `100 (#E0F2FE)`, `600 (#0369A1)`, `800 (#075985)`.
  - `Mode-Sea`: `100 (#CCFBF1)`, `600 (#0F766E)`, `800 (#115E59)`.
- **`Color System` (`Light` primary mode; every value aliases `Core Colors` with scoped `FRAME_FILL`/`TEXT_FILL`/`STROKE_COLOR`):**
  - `Surface/Canvas -> Grayscale/50`
  - `Surface/Glass-Base -> White-Alpha/72`
  - `Surface/Glass-Sidebar -> Grayscale-Alpha/Sidebar-78`
  - `Surface/Glass-Elevated -> White-Alpha/86`
  - `Surface/Glass-MapOverlay -> White-Alpha/88`
  - `Border/Primary -> Grayscale-Alpha/950-09`
  - `Border/Strong -> Grayscale-Alpha/950-14`
  - `Action/Neutral -> Grayscale/950`, `Action/Human -> Human/700`, `Accent/Human-Edge -> Human/500`, `Accent/Agent -> Agent/500`, `Action/Error -> Red/500`
  - `Text/Primary -> Grayscale/950`, `Text/Secondary -> Grayscale/700`, `Text/Tertiary -> Grayscale/600`, `Text/Human -> Human/700`, `Text/Agent -> Agent/500`, `Text/Success -> Green/500`, `Text/Warning -> Yellow/800`, `Text/Error -> Red/500`
  - `Overlay/Scrim -> Grayscale-Alpha/950-32`

### 2.3 Effect Styles (`Effect/GlassBlur`)

| Style Name | Background Blur | Fill Token | Inside Border (`1px`) | Specular Inner Shadow | Drop Shadow |
|---|---|---|---|---|---|
| `Glass/Base` | `16px` | `Surface/Glass-Base` | `Border/Primary` | `0 1 0 0 White-Alpha/85` | `X:0 Y:8 Blur:24 Spread:-6 #111318@7%` |
| `Glass/Sidebar` | `16px` | `Surface/Glass-Sidebar` | `Border/Primary` (right edge separator) | `0 1 0 0 White-Alpha/85` | None |
| `Glass/Elevated` | `24px` | `Surface/Glass-Elevated` | `Border/Strong` | `0 1 0 0 White-Alpha/85` | `X:0 Y:20 Blur:48 Spread:-12 #111318@16%` |
| `Glass/MapOverlay` | `20px` | `Surface/Glass-MapOverlay` | `Border/Primary` | `0 1 0 0 White-Alpha/85` | `X:0 Y:8 Blur:24 Spread:-6 #111318@10%` |

### 2.4 Text Styles (IBM Plex Sans & IBM Plex Mono — Zero Italics)

| Folder / Style | Family | Size / Line Height | Weight | Tracking | Use |
|---|---|---|---|---|---|
| `Heading / KeyMetric` | IBM Plex Mono (`tabular-nums`) | `24 / 28` | SemiBold (`600`) | `-0.02em` | KPI figures, rupee totals (`₹4,800`) |
| `Heading / PageTitle` | IBM Plex Sans | `20 / 26` | SemiBold (`600`) | `-0.015em` | Page & task headings |
| `Title / PanelUppercase` | IBM Plex Sans | `12 / 16` | SemiBold (`600`) | `+0.06em` | Uppercase panel & sidebar section headers |
| `Title / CardTitle` | IBM Plex Sans | `16 / 24` | Medium (`500`) | `0` | Card & modal titles |
| `Body / Regular` | IBM Plex Sans | `14 / 21` | Regular (`400`) | `0` | Operational summaries, explanations |
| `Body / Strong` | IBM Plex Sans | `14 / 21` | Medium (`500`) | `0` | Primary table cells, constraint labels |
| `Button / Button-md` | IBM Plex Sans | `14 / 20` | SemiBold (`600`) | `0` | `40px` primary CTAs |
| `Button / Button-sm` | IBM Plex Sans | `12 / 16` | SemiBold (`600`) | `0` | `32px` dense row actions |
| `Caption / Mono` | IBM Plex Mono (`tabular-nums`) | `12 / 16` | Regular (`400`) | `+0.01em` | Parcel IDs, lat/lng, revisions, hashes, timestamps |
| `Caption / Sans` | IBM Plex Sans | `12 / 16` | Regular (`400`) | `+0.01em` | Metadata, helper text, badges |

---

## 3. Component Variant & Interactive State Rules

- **Auto Layout:** Every component and frame uses Auto Layout (`HORIZONTAL` or `VERTICAL`), with padding and gaps bound strictly to `spacing/*` variables.
- **No Single-Side Card Borders:** Borders wrap all 4 sides (`Border/Primary`). Row dividers and the `3px` human constraint edge indicator are explicit `1px` / `3px` vector strips inside Auto Layout rather than partial card strokes.
- **Buttons (`Button` Component Set):**
  - `Type` = `Neutral` | `Human` | `Secondary` | `Ghost` | `Destructive`
  - `Size` = `md (40px desktop / 44px mobile)` | `sm (32px dense row)`
  - `State` = `Default` | `Hover` | `Pressed` (`scale 0.985`) | `Focus` (`2px` outside `#1F5FBF` ring) | `Disabled`
- **Inputs (`Input` / `Textarea`):** `Default`, `Hover`, `Focus`, `Filled`, `Error` (`Border/Error` + inline message), `Disabled`.
- **Data Views (`Overview`, `Workspace`, `Map`, `Inventory`, `Shipments`, `Approvals`, `Activity`):** Every view frame includes 4 documented state variants: `Populated`, `Loading (Skeleton)` (flat neutral blocks matching exact row/card heights), `Empty` (2-sentence explanation + next action), and `Error` (failure description + Retry / `409` notice), plus `Invalidated` for `ApprovalModal` and `Superseded` for `PlanHistory`.
- **Icons:** `lucide-react` `1.75px` stroke imported as clean SVG nodes, bound to `Icon/*` tokens. Zero Material Icons, zero emoji.
- **Prototype Motion (`Smart Animate`):** Custom cubic-bezier `0.22, 1, 0.36, 1` (`320ms`–`500ms` for layout/drawers, `240ms`–`300ms` for opacity/scrim), matching `apple-design` symmetric entry/exit paths.

---

## 4. Complete Screen & Frame Blueprints (`1440x900`, `1024x768`, `390x844`)

### 4.1 Sign-In (`/signin`)
- **`1440x900`:** Canvas `Surface/Canvas` (`#F6F7F9` + subtle 4% ambient radial tints). Centered `420px` wide `Glass/Elevated` card (`padding: spacing/400 [32]`, `itemSpacing: spacing/300 [24]`, `radius/16`). Top lockup: `WarehouseHub3D` (`64px`) + `ParcelCrate3D` (`48px`) + `"OVERRIDE"` wordmark. Email & Password `Input`s (`40px`, `radius/8`), full-width `Button/Neutral` `"Sign in"` (`40px`), muted footer `"Simulated logistics operations showcase"`.
- **`1024x768`:** Identical centered `420px` card.
- **`390x844`:** Full-width card inside `spacing/200 [16]` horizontal padding; `44px` height inputs and CTA.

### 4.2 Operations Overview (`/overview` — Post-Login Landing)
- **`1440x900`:** `AppShell` horizontal split: `PersistentSidebar` (`260px` Fixed, `Glass/Sidebar`) + Main Column (`1180px` Fill):
  - `TopContextBar` (`56px` Fixed height, `padding: 0 24`): `"Operations Overview"` title, permanent `"Simulated data"` pill, `Cmd+K` search button, user role badge, `Settings` icon button.
  - Scrollable Content (`padding: spacing/300 [24]`, `itemSpacing: spacing/300 [24]`):
    1. **4-Column `OverviewKpiGrid`** (`gap: spacing/200 [16]`): `Glass/Base` cards (`radius/16`, `padding: 16`) with `24px/600` mono KPIs (`Orders At Risk`, `Active Parcels (4 Modes)`, `Pending Approvals`, `Active Tasks`).
    2. **Asymmetric 7:5 Bento Row** (`gap: spacing/200 [16]`): Left `DisruptionSummaryCard` (`SHP-1001` delayed + `Truck3D` `64px` + `"Open in Workspace"` / `"View on Map"` CTAs) | Right `ModeDistributionPanel` (4 mode rows with `Truck3D`, `Train3D`, `Aircraft3D`, `Vessel3D` `32px` thumbnails, Lucide icons, counts, and deep links to `/logistics/map?mode=...`).
    3. **Bottom Row**: `RecentTasksGovernancePanel` (`Glass/Base`, compact table of active tasks & pending approvals).
- **`1024x768`:** `PersistentSidebar` collapses to `72px` icon rail; KPI grid shifts to `2x2`; Bento row stacks vertically.
- **`390x844`:** `56px` mobile top bar with sidebar drawer trigger; 1-column KPI stack; `44px` touch targets.

### 4.3 Human-Agent Workspace (`/workspace` & `/workspace/:taskId` — P0)
- **`/workspace` (`1440x900`):** Dense tasks table inside `Glass/Base` (`title`, `subject_shipment_id`, 8-state status badge, `rev N` mono, `mode`, `updated_at`) + `+ New Task` modal trigger (`Button/Neutral`, `40px`).
- **`/workspace/:taskId` (`1440x900`):** `PersistentSidebar` (`260px` or `72px` collapsed toggle) + Right Workspace Shell:
  - `TaskHeader` (`56px`): `SHP-1001 delay`, status badge, `rev N`, `"Simulated data"`, `"Scripted agent"` (when active), Baseline banner (when applicable).
  - **3-Column Workspace Split (`Fill` height):**
    - `Left Column (280px Fixed)`: `ConstraintEditor` (`3px` `--human` strips, `"From your message"` + Undo, `+ Add constraint`, collapsed `Removed`), `InterventionController` (Pause/Resume/Cancel/Retry), `SharedContextPanel` (`"What-if analysis"` -> `WhatIfDrawer`).
    - `Centre Column (Fill)`: Draggable vertical split (`55%` top Situation Mini-Map/Inventory tabs | `45%` bottom `PlanComparison`, `PlanHistory` + `"What changed"`, `ApprovalPanel` banner, `"Evidence"` link -> `EvidenceViewer` right drawer).
    - `Right Column (360px Fixed)`: `AgentStatusBar` (`aria-live="polite"`) -> scrollable `CollaborationTimeline` + `AgentActivityFeed` (run headers, `Superseded` strikethrough, `Reused from run 1`, `AgentQuestionCard`) -> bottom-pinned `DraftPreviewCard` + `InstructionComposer` (`Ctrl/Cmd+I`).
- **`1024x768`:** `72px` sidebar; Left+Centre combined in tabbed split beside `340px` Right column.
- **`390x844`:** Mobile segmented switcher (`Activity` | `Plan` | `Constraints` | `Map`) keeping all 12 components accessible with zero horizontal overflow.

### 4.4 Logistics Control Map (`/logistics/map` — P1)
- **`1440x900`:** `260px` sidebar + `1180x844` full-bleed MapLibre GL canvas below `56px` header.
  - **Top-left floating `ParcelLookupBar` (`Glass/MapOverlay`, `width: 580px`, `padding: 12`, `radius/16`):** Parcel ID search input (`Cmd+K` hint), 4 mode filter pills (`All`, `Road / Truck`, `Rail`, `Air`, `Sea / Maritime` — each with Lucide icon + text), and `+ Add Parcel` button (`Button/Neutral`).
  - **Bottom-left permanent disclosure (`Glass/MapOverlay`, `padding: 8 12`, `radius/12`):** `"Simulated positions · Simulated data"` mono/sans badge + 4-mode legend.
  - **Map markers:** Warehouses (`WarehouseHub3D` / square badges), moving vehicles (`MovingVehicleLayer`), delayed shipment dashed `--warn` route, transfer lanes, and all parcels from `GET /api/v1/parcels` (`ModeMarkerLayer`). Highlighted parcel marker scales `1.25x` with `--human-ink` 2-ring focus halo.
  - **Right floating `ParcelDetailCard` (`Glass/Elevated`, `width: 360px`, `padding: 24`, `radius/16`):** Slides in when a parcel is looked up, clicked, or added. Displays matching 3D asset (`64px`) + `ParcelCrate3D`, mono `id`, mode badge (`icon + text`), status badge, `current_location_name`, `[lat, lng]` mono, `origin -> destination`, `eta`, `"Simulated position"` caption, `"Center Map"` & `"Close"` buttons.
  - **Modal slot:** `AddParcelModal` (`480px` wide, `Glass/Elevated`, `radius/16`) with ID, transport mode select, location name, lat/lng + corridor presets, status, origin/destination, ETA.
- **`1024x768`:** `72px` sidebar, `ParcelLookupBar` `480px`, `ParcelDetailCard` `320px`.
- **`390x844`:** Full-screen map, compact top `ParcelLookupBar` + horizontal scrollable mode chips, `Vaul` bottom-sheet `ParcelDetailCard`.

### 4.5 Inventory & Warehouses (`/inventory` — P1)
- **`1440x900`:** `Glass/Base` container (`padding: 24`, `radius/16`) hosting `InventoryTable` with `WarehouseHub3D` (`32px`) thumbnails, `tabular-nums` mono columns (`On Hand`, `Reserved`, `Blocked`, `Available`, `Incoming`), `--warn-ink` stale badge (`"Stale · last verified 10 days ago"`), and post-execution strikethrough diffs (`160 -> 40`).
- **`1024x768` / `390x844`:** Horizontal scroll wrapper or stacked warehouse cards at `390px`.

### 4.6 Shipments & Orders (`/shipments` & `/orders` — P1)
- **`1440x900`:** Segmented `Tabs` (`Shipments & Parcels` | `Customer Orders`). `Shipments & Parcels` tab displays delayed shipment `SHP-1001` card + 4-mode filtered parcels table with `"Locate on Map"` row CTA (`32px` -> `/logistics/map?parcel=PCL-...`). `Customer Orders` tab displays `ORD-2001..2004` with worst-case truncation tooltips.
- **`1024x768` / `390x844`:** Stacked order/parcel cards at `390px` with `44px` `"Locate on Map"` buttons.

### 4.7 Approvals & Decisions (`/approvals` — P2) & Approval Modal
- **`1440x900`:** Status filter tabs (`All`, `Pending`, `Approved`, `Rejected`, `Invalidated`) + `ApprovalsTable` (`Glass/Base`) with task title link, `option_id`, truncated `payload_hash` mono pill, and `"Review"` CTA (`32px`).
- **`ApprovalModal` (`640px` wide, `Glass/Elevated`, `radius/16`, scrim `Overlay/Scrim`):** `"Approve these actions?"`, plain-language `proposed_actions`, inventory before/after table, satisfied constraints, `payload_hash` (`sha256:...`), `"These actions change simulated operational records."`, `"Approve and execute"` (`Button/Human`), `"Reject"`, `"Back"`, plus `409` invalidated state (`"This approval is no longer valid because the task changed"` + `"Close"`).

### 4.8 Activity & Audit Trail (`/activity` — P2)
- **`1440x900`:** Filter toolbar (Task select, Actor select `human`/`agent`/`system`, Event Type input) + chronological `ActivityAuditTable` (`seq`, `actor`, `type`, `task_title`, `revision`, UTC timestamp) + click-to-open right `420px` `AuditPayloadDrawer` (`Glass/Elevated`) showing formatted JSON payload.
- **`390x844`:** Full-screen `Vaul` bottom sheet for payload inspection.

### 4.9 Settings Supporting Drawer (`SettingsDrawer`)
- **`1440x900` / `1024x768`:** Right-anchored `400px` `Glass/Elevated` drawer (`radius/16` left corners, `padding: 24`, `itemSpacing: 24`): Agent Mode badge (`llm` / `scripted` from `GET /api/v1/settings`), `"Simulated data"` & `stale_inventory_hours` disclosure, `Reduced Motion` & `Reduced Transparency` switches, and `Reset Demo (S1 / S2)` action (`operations_manager`).
- **`390x844`:** Full-width `Vaul` bottom sheet (`90vh` max height).
