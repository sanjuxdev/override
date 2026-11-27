# Design System Mapping (`OVERRIDE` Showcase)

> **Purpose:** Complete 3-layer token architecture (Primitive -> Semantic -> Component / Tailwind / shadcn/ui -> Figma Variables & Styles), mathematically verified WCAG 2.1 AA contrast ratios, 4 transport-mode palettes, and full component inventory aligned with `DESIGN.md`, `RULES.md`, `PROJECT.md`, and `frontend-memory.md`.

---

## 1. Three-Layer Token Mapping Matrix

### 1.1 Canvas, Glass Surfaces, Borders, Shadows, and Semantic Ink

| Layer 1: CSS Primitive (`:root`) | Layer 2: Semantic (`:root` / Tailwind) | Layer 3: Component / shadcn/ui | Figma Variable (`Core Colors` -> `Color System`) |
|---|---|---|---|
| `--slate-25: #F6F7F9` | `--bg-canvas` | `body` background | `Grayscale/50` -> `Surface/Canvas` |
| `--ink-950: #111318` | `--foreground` | `--primary` (neutral CTA fill) | `Grayscale/950` -> `Text/Primary`, `Action/Neutral` |
| `--ink-700: #4B505B` | `--muted-strong` | Table secondary, section headers | `Grayscale/700` -> `Text/Secondary` |
| `--ink-600: #5C616B` | `--muted-foreground` | Metadata, timestamps, mono ids | `Grayscale/600` -> `Text/Tertiary` |
| `--slate-200: #E5E7EB` | `--border` | Solid input borders, row hairlines | `Grayscale/200` -> `Border/Subtle` |
| `--white-a72: rgba(255,255,255,0.72)` | `--glass-bg` | `--card`, `GlassPanel` (`base`) | `White-Alpha/72` -> `Surface/Glass-Base` |
| `--slate-a78: rgba(248,249,252,0.78)` | `--glass-bg-sidebar` | `PersistentSidebar` fill | `Grayscale-Alpha/Sidebar-78` -> `Surface/Glass-Sidebar` |
| `--white-a86: rgba(255,255,255,0.86)` | `--glass-bg-elevated` | `--popover`, `Dialog`, `Drawer` | `White-Alpha/86` -> `Surface/Glass-Elevated` |
| `--white-a88: rgba(255,255,255,0.88)` | `--glass-bg-map-overlay` | Map floating controls & cards | `White-Alpha/88` -> `Surface/Glass-MapOverlay` |
| `--ink-a09: rgba(17,19,24,0.09)` | `--glass-border` | Glass card `1px` outer border | `Grayscale-Alpha/950-09` -> `Border/Primary` |
| `--ink-a14: rgba(17,19,24,0.14)` | `--glass-border-strong` | Elevated modal/drawer border | `Grayscale-Alpha/950-14` -> `Border/Strong` |
| `--orange-600: #D9480F` | `--human` | Constraint `3px` bar, icon accent | `Human/500` -> `Accent/Human-Edge` |
| `--orange-700: #BD3B09` | `--human-ink` | Human badge text, Interrupt/Approve CTA | `Human/700` -> `Action/Human`, `Text/Human` |
| `--orange-100: #FDEBE2` | `--human-soft` | Human badge background | `Human/100` -> `Surface/Human-Subtle` |
| `--blue-600: #1F5FBF` | `--agent` | Agent run spinner, activity icon | `Agent/500` -> `Accent/Agent`, `Text/Agent` |
| `--blue-100: #E4EDFA` | `--agent-soft` | Agent badge background | `Agent/100` -> `Surface/Agent-Subtle` |
| `--green-600: #1E7B4D` | `--ok` | Compliant/Executed badge & text | `Green/500` -> `Text/Success`, `Action/Success` |
| `--green-100: #E3F3EA` | `--ok-soft` | Ok badge background | `Green/100` -> `Surface/Success-Subtle` |
| `--amber-600: #B26A00` | `--warn` | Delayed dashed route, stale border | `Yellow/500` -> `Border/Warning`, `Icon/Warning` |
| `--amber-800: #8F5300` | `--warn-ink` | Stale / awaiting human badge text | `Yellow/800` -> `Text/Warning` |
| `--amber-100: #FBEFD9` | `--warn-soft` | Warning badge background | `Yellow/100` -> `Surface/Warning-Subtle` |
| `--red-600: #B3261E` | `--danger` | `--destructive`, shortage outline | `Red/500` -> `Action/Error`, `Text/Error` |
| `--red-100: #FBE4E2` | `--danger-soft` | Danger badge background | `Red/100` -> `Surface/Error-Subtle` |

### 1.2 Verified WCAG 2.1 AA Contrast Matrix

Computed via sRGB relative luminance ($L$) and alpha-compositing ($C_{comp} = \alpha C_{fg} + (1 - \alpha) C_{bg}$). WCAG AA requires `>= 4.5:1` for normal text/badges and `>= 3.0:1` for large text and UI graphics/borders.

| Foreground Token | Hex | On `--bg-canvas` (`#F6F7F9`) | On `--glass-bg` (`0.72` -> `#FCFDFD`) | On `--glass-bg-sidebar` (`0.78` -> `#F8F9FB`) | On `--glass-bg-map-overlay` (`0.88` over `#CBD5E1` -> `#F9FAFB`) | Status |
|---|---|---|---|---|---|---|
| `--foreground` | `#111318` | `17.33:1` | `18.23:1` | `17.64:1` | `17.78:1` | PASS AA |
| `--muted-strong` | `#4B505B` | `7.54:1` | `7.93:1` | `7.67:1` | `7.74:1` | PASS AA |
| `--muted-foreground` | `#5C616B` | `5.80:1` | `6.10:1` | `5.90:1` | `5.95:1` | PASS AA |
| `--agent` | `#1F5FBF` | `5.68:1` | `5.98:1` | `5.78:1` | `5.83:1` | PASS AA |
| `--ok` | `#1E7B4D` | `4.90:1` | `5.16:1` | `4.99:1` | `5.03:1` | PASS AA |
| `--danger` | `#B3261E` | `6.10:1` | `6.41:1` | `6.20:1` | `6.25:1` | PASS AA |
| `--human` (3px bars/icons) | `#D9480F` | `4.01:1` | `4.22:1` | `4.08:1` | `4.11:1` | PASS AA-UI (`>= 3:1`) |
| `--human-ink` (text/badges/CTA) | `#BD3B09` | `5.17:1` | `5.43:1` | `5.25:1` | `5.29:1` | PASS AA (`>= 4.5:1`) |
| `--warn` (routes/borders/icons) | `#B26A00` | `3.95:1` | `4.16:1` | `4.02:1` | `4.06:1` | PASS AA-UI (`>= 3:1`) |
| `--warn-ink` (text/badges) | `#8F5300` | `5.76:1` | `6.05:1` | `5.86:1` | `5.90:1` | PASS AA (`>= 4.5:1`) |

Badge & Solid CTA pairs:
- `--human-ink` (`#BD3B09`) on `--human-soft` (`#FDEBE2`) = **`4.79:1`** | `#FFFFFF` on `--human-ink` = **`5.54:1`**
- `--warn-ink` (`#8F5300`) on `--warn-soft` (`#FBEFD9`) = **`5.42:1`**
- `--agent` (`#1F5FBF`) on `--agent-soft` (`#E4EDFA`) = **`5.16:1`** | `#FFFFFF` on `--agent` = **`6.09:1`**
- `--ok` (`#1E7B4D`) on `--ok-soft` (`#E3F3EA`) = **`4.57:1`** | `#FFFFFF` on `--ok` = **`5.26:1`**
- `--danger` (`#B3261E`) on `--danger-soft` (`#FBE4E2`) = **`5.38:1`** | `#FFFFFF` on `--danger` = **`6.54:1`**

### 1.3 Collision-Free Transport Mode Tokens (4 Modes)

| Canonical Mode | API Input Aliases | UI Display Label | Lucide Icon (`1.75px`) | Soft Tint (`--mode-*-soft`) | Text Ink (`--mode-*-ink`) | Ink/Soft Contrast | Map Marker Fill | `#FFF`/Marker Contrast | Figma Token |
|---|---|---|---|---|---|---|---|---|---|
| `road` | `road`, `truck` | `Road / Truck` | `Truck` | `#F1F5F9` | `#1E293B` | `13.35:1` | `#334155` | `10.35:1` | `Mode/Road-*` |
| `rail` | `rail` | `Rail` | `TrainFront` | `#EDE9FE` | `#4C1D95` | `9.23:1` | `#5B21B6` | `8.98:1` | `Mode/Rail-*` |
| `air` | `air` | `Air` | `Plane` | `#E0F2FE` | `#075985` | `6.59:1` | `#0369A1` | `5.93:1` | `Mode/Air-*` |
| `sea` | `sea`, `maritime` | `Sea / Maritime` | `Ship` | `#CCFBF1` | `#115E59` | `6.73:1` | `#0F766E` | `5.47:1` | `Mode/Sea-*` |

### 1.4 Typography, Spacing, Radii, Blur, and Motion Tokens

- **Tailwind `fontFamily`**:
  - `sans`: `["IBM Plex Sans", "system-ui", "sans-serif"]`
  - `mono`: `["IBM Plex Mono", "ui-monospace", "monospace"]` (always paired with `.tabular-nums { font-variant-numeric: tabular-nums; }`)
- **Spacing (4px grid -> Figma `spacing/*`)**: `0`, `2` (`spacing/25` hairline), `4` (`spacing/50`), `8` (`spacing/75`), `12` (`spacing/100`), `16` (`spacing/200`), `24` (`spacing/300`), `32` (`spacing/400`), `40` (`spacing/500`), `48` (`spacing/600`), `64` (`spacing/700`).
- **Border Radius (Tailwind -> Figma `radius/*`)**: `sm: 4px`, `md: 8px`, `lg: 12px`, `xl: 16px`, `full: 9999px`. Nested elements follow `innerRadius = max(4, outerRadius - padding)`.
- **Glass Blur & Shadows (`--glass-blur*` / `--glass-shadow*`)**:
  - `Glass/Base`: `backdrop-filter: blur(16px) saturate(160%)`, `--glass-highlight`, `0 8px 24px -6px rgba(17,19,24,0.07), 0 1px 3px rgba(17,19,24,0.04)`
  - `Glass/Elevated`: `backdrop-filter: blur(24px) saturate(180%)`, `--glass-highlight`, `0 20px 48px -12px rgba(17,19,24,0.16), 0 4px 12px rgba(17,19,24,0.06)`
  - Fallbacks: `@media (prefers-reduced-transparency: reduce)`, `@media (prefers-contrast: more)`, and `[data-reduced-transparency="true"]` swap to opaque `#FFFFFF` / `#F8F9FC` and `backdrop-filter: none`.
- **Spring Motion Tokens (`src/lib/motion.ts` + `motion`)**:
  - `SPRING_DEFAULT`: `{ type: "spring", bounce: 0, duration: 0.35 }` (CSS fallback: `320ms cubic-bezier(0.22, 1, 0.36, 1)`)
  - `SPRING_SHEET`: `{ type: "spring", bounce: 0, duration: 0.36 }` (same-edge enter/exit)
  - `PRESS_ACTIVE`: `scale(0.985)` in `100ms ease-out` on `:active`
  - `REDUCED_MOTION`: `@media (prefers-reduced-motion: reduce)` and `[data-reduced-motion="true"]` force `transform: none !important` and `<= 150ms` opacity transitions.

---

## 2. Complete Component Inventory (47+ Components Mapped to Code & Libraries)

### A. UI Primitives (`src/components/ui/`) — 12 Components

| Component | Backing Library / Primitive | Variants / States |
|---|---|---|
| `Button` | Radix Slot + Tailwind + `motion` press | `neutral` (`--foreground`), `human` (`--human-ink`), `secondary` (glass), `ghost`, `destructive` (`--danger`); `40px` desktop / `44px` mobile / `32px` dense `sm` |
| `Badge` | Tailwind + `lucide-react` | `human`, `agent`, `ok`, `warn`, `danger`, `neutral`, `mode-road`, `mode-rail`, `mode-air`, `mode-sea`; icon + text |
| `GlassPanel` / `Card` | Custom glass primitive | `base` (`--glass-bg`), `elevated`, `sidebar`, `mapOverlay`; `1px` `--glass-border` + specular highlight |
| `Dialog` | Radix Dialog + `motion` | Scrim `rgba(17,19,24,0.32)`, `elevated` glass, `disableBackdropDismiss` prop, focus trap |
| `Drawer` / `Sheet` | Radix Dialog + `Vaul` (mobile sheets) | Right/left edge slide, symmetric enter/exit spring, `elevated` glass |
| `Input` / `Textarea` | Native + Tailwind | `40px` (`32px` dense), `radius/8`, `2px` `--agent` focus ring, inline error + `aria-invalid` |
| `Select` | Radix Select | `40px` trigger, `elevated` glass dropdown (`radius/12`), keyboard nav |
| `Tabs` | Radix Tabs + `motion` | Segmented glass pill container (`radius/8`) for `/shipments`\|`/orders`, `Map`\|`Inventory` |
| `Table` | Semantic HTML `<table>` | `44px` min row height, `1px` `--glass-border` dividers, `tabular-nums`, `min-w-0 truncate` + Tooltip |
| `Tooltip` | Radix Tooltip | `#111318` fill, `#FFFFFF` text, exposes full text on worst-case truncated strings |
| `Skeleton` | CSS pulse (`reduced-motion` safe) | Flat neutral block matching exact target row/card heights, zero shimmer gradients |
| `AlertBanner` | Custom banner + `lucide-react` | `warn`, `danger`, `agent`, `human`, `neutral` (Baseline banners, `409`, Invalidation, Error + Retry) |

### B. Shell, Layout & Auth (`src/components/layout/`, `src/components/settings/`, `src/pages/SignInPage.tsx`) — 4 Components

| Component | Path | Purpose & Stack |
|---|---|---|
| `AppShell` | `src/components/layout/AppShell.tsx` | Ambient `#F6F7F9` canvas, `PersistentSidebar` + `TopContextBar` (`"Simulated data"` permanent pill, route heading, role badge, `Cmd+K` trigger, `Settings` button) + `<Sonner />` toaster |
| `PersistentSidebar` | `src/components/layout/PersistentSidebar.tsx` | `260px` desktop / `72px` tablet (`1024px`) / `Vaul` drawer mobile (`390px`); 3 sections (`WORKSPACE`, `OPERATIONS`, `CONTROL & GOVERNANCE`) across 7 destinations + footer `Settings` & `Sign out`; `zustand` UI collapse state only |
| `SettingsDrawer` | `src/components/settings/SettingsDrawer.tsx` | Wired to `GET /api/v1/settings`: Agent Mode (`llm`/`scripted`), `"Simulated data"` & `stale_inventory_hours`, `Reduced Motion` & `Reduced Transparency` toggles, S1/S2 Demo Reset (`operations_manager`, `POST /api/v1/admin/reset-demo`) |
| `SignInPage` | `src/pages/SignInPage.tsx` | `420px` `elevated` glass card, `WarehouseHub3D` + `ParcelCrate3D` vignette, Supabase Auth sign-in -> redirects to `/overview` |

### C. Operations Overview (`src/components/overview/`) — 4 Components

1. `OverviewKpiGrid` — 4 glass metric tiles using `@number-flow/react` (`tabular-nums` mono): Orders At Risk/On Time, Active Parcels Across 4 Modes, Pending Approvals, Active Tasks.
2. `DisruptionSummaryCard` — `SHP-1001` delay summary + `Truck3D` + `"Open in Workspace"` & `"View on Map"` CTAs.
3. `ModeDistributionPanel` — 4 transport mode rows (`road`, `rail`, `air`, `sea`) with `recharts` clean horizontal breakdown + 3D thumbnails (`Truck3D`, `Train3D`, `Aircraft3D`, `Vessel3D`) + deep links to `/logistics/map?mode=...`.
4. `RecentTasksGovernancePanel` — Live snapshot of active tasks and pending approvals with direct navigation.

### D. Human-Agent Workspace (`src/components/workspace/`) — All 12 Integrated Components

1. `TaskHeader` — Title, `subject_shipment_id`, 8-state status badge (`DESIGN.md` §5), `rev N` mono pill, `"Simulated data"`, `"Scripted agent"`, `Baseline` / `Baseline + information` banner.
2. `AgentStatusBar` — Active run (`run N · investigate/replan`), tool step, SSE connection state, `aria-live="polite"`.
3. `CollaborationTimeline` — Chronological `task_events` stream, superseded run strikethroughs, `3px` `--human` intervention rows, `explanation.rejected` notices, `stale_result.discarded` toggle.
4. `AgentActivityFeed` — Run-grouped activities, `"Reused from run 1"`, `"Discarded: superseded by your change"`, inline `AgentQuestionCard`.
5. `InstructionComposer` — Bottom `"Instruct the agent"` (`Ctrl/Cmd + I`) + floating `DraftPreviewCard` (`POST /constraints/parse` -> **Apply** / **Interrupt and apply** / **Edit** / **Discard**; plain chat input in baseline modes).
6. `InterventionController` — **Pause**, **Resume**, **Cancel**, **Retry** (`POST /tasks/{id}/control` + `expected_revision`).
7. `ConstraintEditor` — Active constraints (`3px` `--human` edge, `"From your message"` + Undo, Edit/Remove `32px`), `+ Add constraint` typed form, collapsed `Removed` list; enabled during `active` runs.
8. `SharedContextPanel` — Preserved `findings`, `facts`, `assumptions`, `"What-if analysis"` -> `WhatIfDrawer` (`POST /scenarios/evaluate` -> `"What-if: not applied"` + `"Apply as constraints"`).
9. `PlanComparison` — Side-by-side option columns, `tabular-nums` diffs, compliance rows, **Relaxations** (`"Try this"`), **Select** / **Reject**, `"Agent's explanation"` / `"Template explanation"`.
10. `PlanHistory` — Version selector (`v2`, `v1`), `"Superseded"` label, `"What changed"` toggle (`changes` object).
11. `ApprovalPanel` — Inline banner + `ApprovalModal` (`disableBackdropDismiss=true`, proposed actions, inventory before/after, `payload_hash`, `"Approve and execute"`, `"Reject"`, `viewer` read-only, `409` invalidation state).
12. `EvidenceViewer` — Slide-over glass drawer rendering raw structured findings for `evidence_activity_ids`.

### E. Logistics Control Map (`src/components/map/`) — 8 Components

1. `LogisticsControlMap` — MapLibre GL canvas, permanent `"Simulated positions"` + `"Simulated data"` glass badge, 4-mode legend.
2. `ModeMarkerLayer` — Renders all parcels from `GET /api/v1/parcels` with mode colour + Lucide icon + parcel ID; highlighted parcel scales `1.25x` with `--human-ink` focus ring + halo.
3. `MovingVehicleLayer` — Renders vehicles from `/operations/snapshot` with `"Simulated positions"` tooltip.
4. `WarehouseHubLayer` — `WarehouseHub3D` / square markers (`BLR`, `MYS`, `MAA`) with `available` counts and `--danger` shortage outline.
5. `RouteLaneLayer` — Dashed `--warn` delayed shipment line + state-coloured transfer lanes + affected order dots.
6. `ParcelLookupBar` — Floating glass search bar + `cmdk` (`Cmd/Ctrl + K`) parcel ID lookup/select, 4 mode filter pills, `"Not found"` empty state, **"+ Add Parcel"** CTA (`operations_manager`).
7. `AddParcelModal` — Modal (`POST /api/v1/parcels`), corridor presets + manual lat/lng, `400`/`409` handling, immediate highlight & pan on `201`.
8. `ParcelDetailCard` — Floating `elevated` glass card with matching 3D vehicle (`Truck3D` / `Train3D` / `Aircraft3D` / `Vessel3D`) + `ParcelCrate3D`, mono coordinates, route, ETA, `"Simulated position"` notice.

### F. Operational Views (`src/components/operations/`) — 4 Components

1. `InventoryTable` — Warehouse rows, `WarehouseHub3D` thumbnails, `tabular-nums` figures, stale badge (`--warn-ink`), post-execution strikethrough diffs.
2. `ShipmentsOrdersTabs` — Tab container for `/shipments` & `/orders`.
3. `ParcelsAndShipmentsView` — Delayed shipments + 4-mode filtered parcels table with `"Locate on Map"` deep links.
4. `CustomerOrdersTable` — Orders with worst-case `truncate` + Tooltip protection, quantities, due/promised dates, status badges.

### G. Governance Views (`src/components/governance/`) — 4 Components

1. `ApprovalsTable` — `GET /api/v1/approvals?status=&task_id=` with status filter tabs and mono hash pills.
2. `ApprovalInspectionModal` — Reuses `ApprovalModal` anatomy for global approvals + `409` handling.
3. `ActivityAuditTable` — `GET /api/v1/activity?task_id=&actor=&type=` with task/actor/type filters.
4. `AuditPayloadDrawer` — Right `elevated` glass drawer showing formatted JSON payload, `seq`, `revision`, `run_id`, UTC timestamp.

### H. 3D Logistics Assets (`src/components/3d/`) — 7 Modules

- `Asset3DFrame`: Renders interactive `@react-three/fiber` / `three` 3D scenes on showcase cards when WebGL is available and reduced-motion is off, automatically falling back to crisp axonometric 30-degree isometric 3D SVGs (`sm` 32px, `md` 64px, `lg` 96px) for MapLibre GL DOM markers, headless environments, and reduced-motion mode.
- Domain modules: `Truck3D`, `Train3D`, `Aircraft3D`, `Vessel3D`, `ParcelCrate3D`, `WarehouseHub3D`.
