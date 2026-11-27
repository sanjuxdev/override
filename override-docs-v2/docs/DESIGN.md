# Design

Related: [Agent interaction model](AGENT_INTERACTION_MODEL.md) · [API contracts](API_CONTRACTS.md) · [Demo plan](DEMO_PLAN.md) · [Rules, section 5](RULES.md#5-frontend-conventions)

## 1. Direction

OVERRIDE should look like a tool an operations control room would use all day: dense, calm, precise. It should read as engineered for a job, not as a generated template.

Why generated UIs look generic: coding agents fall back on safe, repeated patterns. This document bans those patterns by name, so the implementing agent has no default to fall back on.

### 1.1 Banned patterns

| Banned | Use instead |
|---|---|
| Gradients of any kind, neon colours, glow, glassmorphism, translucent panels | Flat surfaces, solid colours, 1px borders |
| Heavy drop shadows or elevation | No shadows. The one exception is a modal dialog (section 2.4). |
| Emoji anywhere in the interface, including titles, buttons and empty states | Lucide icons only (section 2.3), or plain text |
| Sparkle, magic-wand or "AI" iconography; the word "AI" as a badge | Plain labels: "Agent", "Run", "Plan" |
| Every block wrapped in a white rounded card | Panels separated by 1px hairline rules. Bordered cards are reserved for things the user acts on: a question, an option, an approval request. |
| Chat bubbles as the main layout | A timeline of typed rows (section 7). Chat bubbles appear only in baseline mode, because that is the thing being compared. |
| Centred hero blocks, oversized headings, decorative illustrations, stock photos | Left-aligned dense content. No illustrations. |
| Identical type size and weight for everything | The hierarchy in section 2.2 |
| Spinner as the only loading state | Skeleton rows (section 12) |
| Placeholder text ("Lorem ipsum", "Item 1", "John Doe") | Realistic seed text (section 13) |

### 1.2 Principles

- **Do:** flat surfaces, hairline borders, tabular numbers, compact rows, plain labels, one strong colour reserved for the human's interventions.
- Light theme only for the MVP. It reads better on a projector.
- Every pixel on screen answers a question in section 3. If it does not, remove it.

## 2. Tokens

### 2.1 Colour

| Token | Value | Use |
|---|---|---|
| `--background` | `#F4F5F0` | App background (warm off-white; easier on the eye than pure white on a projector) |
| `--surface` | `#FFFFFF` | Panels, dialogs |
| `--border` | `#E5E7EB` | 1px hairlines and control borders |
| `--foreground` | `#16181D` | Primary text and the neutral primary button |
| `--muted-foreground` | `#5C616B` | Secondary text and metadata |
| `--human` | `#D9480F` | **Human interventions**, constraints, the Interrupt control, approval |
| `--agent` | `#1F5FBF` | **Agent activity**, findings, agent questions |
| `--ok` | `#1E7B4D` | On time, compliant, executed |
| `--warn` | `#B26A00` | At risk, awaiting human, stale data |
| `--danger` | `#B3261E` | Violation, shortage, failed |

Each status colour also has a **soft background** for badges, used only behind a label of the same hue: `--human-soft #FDEBE2`, `--agent-soft #E4EDFA`, `--ok-soft #E3F3EA`, `--warn-soft #FBEFD9`, `--danger-soft #FBE4E2`. Badge text uses the strong colour, so each pair must be checked for WCAG AA before use.

Decisions recorded against the common advice for logistics apps:

- **No brand green.** `--ok` is already green and means "compliant" or "executed". A second green as a brand colour would make success and decoration indistinguishable. The primary neutral button (Create task, Select option) is `--foreground` fill with white text. `--human` is the only saturated action colour, and it means "the human is deciding".
- **Muted text is `#5C616B`, not `#6B7280`.** On `#F4F5F0` the lighter grey measures about 4.4:1, below AA for 12px text. This value passes.

Status colour always appears with a text label or an icon. Colour is never the only signal.

### 2.2 Typography

IBM Plex Sans for interface text, IBM Plex Mono for ids, quantities, costs, timestamps and countdowns, always with `font-variant-numeric: tabular-nums` so figures do not shift when they update. No other typefaces.

| Role | Size / weight | Example |
|---|---|---|
| Key metric | 24px / 600 | "3 of 4 orders on time", "₹4,800" |
| Panel title | 12px / 600, uppercase, +0.06em tracking | "CONSTRAINTS" |
| Body | 14px / 400, line height 1.5 | Row summaries |
| Metadata | 12px / 400, `--muted-foreground` | Timestamps, revision numbers, ids |

Key figures are large and bold; everything that is not a figure the human decides on is small and quiet.

### 2.3 Icons

Lucide, one stroke width (1.75px), 16px in rows and 20px in buttons, monochrome (`currentColor`). Icons never carry meaning alone: each has a visible label or an accessible name. No filled or multi-colour icons.

### 2.4 Shape, spacing, size

- **Spacing grid:** every padding, margin and gap is on the 4px scale: 4, 8, 12, 16, 24, 32. No 13px, no 22px.
- **Two radii only:** `8px` for buttons, inputs, badges, option cards and question cards; `12px` for dialogs and drawers. Panels and table rows have no radius.
- **Borders:** 1px `--border`. No shadows, except a single shadow on modal dialogs to separate them from the page.
- **Control size (desktop):** the 44 to 48px touch-target guidance is for handheld apps. This is a mouse-and-keyboard workspace shown on a projector, so primary actions (Send, Interrupt and apply, Answer, Select, Approve and execute, Reject) are at least 40px high; dense row controls (edit, remove, toggles) are at least 32px high with 8px between them.

## 3. Information hierarchy

1. What is the task and whose move is it? (status bar)
2. What has the human required? (constraints)
3. What is the agent doing or asking? (activity)
4. What is the current plan and what changed? (plan)
5. What does the network look like? (map and inventory)

## 4. Layout

Desktop only, minimum width 1280px. One workspace screen per task. Operational, not marketing: nothing is centred, nothing is a hero.

```
+--------------------------------------------------------------------------------+
| OVERRIDE | SHP-1001 delay | [Agent working · rev 2] | Simulated data | user     |
+----------------------+-----------------------------------+---------------------+
| TASK                 | SITUATION   [Map] [Inventory]     | AGENT ACTIVITY      |
| goal, shipment       |  (55% of column height)           | run 2 · replan      |
|                      |        map / inventory table      |  > activity         |
| CONSTRAINTS          |                                   |  > activity         |
|  reserve 100 Apex    +-----------------------------------+  x discarded (run 1)|
|  + Add constraint    | PLAN  v2 (v1)   [What changed]    |  ! question         |
|                      |  (45%)                            |                     |
| CONTROLS             |  Option A | Option B | Relaxation +---------------------+
|  Pause  Cancel       |  comparison table                 | Instruct the agent  |
|                      |  [Select option]                  |  draft card         |
+----------------------+-----------------------------------+---------------------+
```

- Left column 320px, right column 380px, centre flexible. Flexbox for the columns; CSS grid only for the option comparison table.
- The centre column is **situation first**: the map takes the top 55% and the plan the lower 45%, with a draggable divider. Columns scroll independently. The status bar and the instruction box are always visible.
- Panels are separated by hairlines, not boxed into cards.
- Task list page: a dense table (title, shipment, status, revision, updated), not a card grid.

**Navigation:** a task list page (`/tasks`), the workspace (`/tasks/:id`), and a sign-in page. No sidebar navigation.

## 5. Status bar

A single badge states the task status in words:

| Status | Badge text | Colour |
|---|---|---|
| `active` | Agent working | agent |
| `awaiting_human` | Your decision needed | warn |
| `awaiting_approval` | Approval required | human |
| `paused` | Paused | muted |
| `executing` | Applying approved actions | agent |
| `completed` | Completed | ok |
| `cancelled` | Cancelled | muted |
| `failed` | Agent run failed · Retry | danger |

Next to it: revision number, a permanent **"Simulated data"** label, **"Scripted agent"** when `agent_mode` is `scripted`, and a **"Baseline"** or **"Baseline + information"** banner in those modes (section 12).

## 6. Constraints panel

- Each active constraint is a row with a human-coloured left edge (3px, not a card): type label, plain-language summary ("Reserve 100 units of CU-450 for Apex Motors at BLR"), the revision it was added in, and edit and remove controls.
- Constraints created from a typed message show the original text beneath: *From your message: "..."*, with **Undo**.
- **Add constraint** opens a small form: choose the type, then fill typed fields (selects populated from the snapshot, numeric inputs). No free text.
- Removed constraints are listed in a collapsed "Removed" section.
- The panel is enabled in every non-terminal status, **including while the agent is working**. That is the point of the product.

## 7. Agent activity

A vertical timeline rendered from task events, newest at the bottom, grouped by run.

| Element | Appearance |
|---|---|
| Run header | "Run 2 · replan · started by: reservation added" |
| Running activity | Agent-coloured spinner, label in present tense ("Checking inventory for CU-450") |
| Completed activity | Check icon, one-line summary, expandable to the structured result |
| Reused finding | Listed under the new run header as "Reused from run 1", muted |
| Discarded activity | Struck through, labelled "Discarded: superseded by your change" |
| Superseded run | Header struck through, labelled "Superseded" |
| Human intervention | Full-width row with human-coloured edge: "You added: Reserve 100 units for Apex Motors" |
| Agent question | Highlighted card (section 9) |
| Explanation rejected | System row: "Explanation replaced by template: it contained a figure not in the results". Visible, not hidden. |
| Stale result discarded | Small system row. Shown only in a "Details" toggle. |

When an intervention arrives during a run, the user must be able to see three things at once: their intervention row, the previous run marked superseded, and the new run starting. Do not collapse these.

### 7.1 Instruction box and draft card

The instruction box (bottom of the right column) is a single-line input with the label "Instruct the agent". It is one of two ways to intervene, not the main interface.

Typed text **never changes the task by itself**. Submitting it requests a draft and shows a **draft card** directly above the box:

- The structured constraint(s) the text was read as, in plain language.
- Resolved assumptions ("Warehouse not stated; using BLR, the fulfilment warehouse of ORD-2001").
- A feasibility line from the backend ("100 requested; 50 available at BLR").
- Buttons: **Apply** (human colour; reads **Interrupt and apply** while a run is active), **Edit**, **Discard**.
- If the text is ambiguous the card lists the questions and offers **Edit** and **Use the form**; no constraint is proposed.

The running agent is untouched until **Apply** is pressed. In baseline modes the box is a plain chat input (section 12).

## 8. Plan panel

- Header: version selector (`v2`, `v1`), status of the selected version, and a **What changed** toggle.
- **What changed:** a compact list from `changes`: constraints added, options added or removed, each order's outcome before and after.
- **Options comparison:** one column per option, rows for transfer quantity, transfer cost, orders on time, units late, each order's outcome, and stock remaining per warehouse. Quantities and costs are tabular, right-aligned and mono. Differences between options are bold.
- Each option column has a **compliance row** listing every active constraint with a check or a violation message.
- **Relaxations** appear below the table as plain statements: "Full on-time coverage needs ₹6,000 (₹1,200 over your budget). **Try this**" which opens the what-if panel prefilled.
- **Evidence** link per option opens the supporting findings.
- **Agent explanation** is shown under the table in a bordered block labelled "Agent's explanation". Figures in the table come from structured data; the explanation is commentary. If it was replaced by the template, the block is labelled "Template explanation".
- Actions per option: **Select** (compliant options only) and **Reject** (asks for a reason).
- Superseded versions are read-only and visibly labelled.

**What-if panel:** a drawer (12px radius) with editable copies of the constraints. **Evaluate** shows the resulting options beside the current plan, labelled "What-if: not applied". **Apply as constraints** converts it into a real intervention.

## 9. Agent question

A bordered card in the activity column and a banner above the plan panel:

- The agent's wording.
- Backend-generated choices as radio rows with their facts ("Mysuru to Bengaluru: 160 available, ₹40 per unit, 1 day"), figures in mono.
- Optional typed fields relevant to the choice (budget).
- **Answer** button. Answering is an intervention.

## 10. Approval

A modal dialog (12px radius, the only shadow in the product) that cannot be dismissed by clicking outside:

- Title: "Approve these actions?"
- A list of proposed actions in plain language, each with its figures.
- **Before and after** table for affected inventory.
- The constraints the plan satisfies.
- A statement: "These actions change simulated operational records."
- Buttons: **Approve and execute** (human colour), **Reject** (asks for a reason), **Back**.
- Users with role `viewer` see the dialog without the approve button.

If the approval is invalidated while open, the dialog shows "This approval is no longer valid because the task changed" and only **Close**. The same applies if the server reports that the proposed actions no longer match what was approved.

After execution, the plan panel shows an "Executed" record: who approved, when, and each action with its result.

## 11. Map

- MapLibre GL, centred on southern India, muted base style.
- **Warehouses:** square markers with the code and available quantity. A warehouse with a shortage has a danger outline.
- **Delayed shipment:** dashed line from origin to destination in the warn colour, a vehicle marker at its simulated position, label "SHP-1001 · delayed · ETA Day 5".
- **Transfer lanes:** thin grey lines when available, human colour when enabled by a constraint, agent colour with quantity label when part of the selected option, solid ok colour when executed.
- **Customers:** small dots for affected orders, coloured by outcome in the current plan.
- Clicking a warehouse opens its inventory row. Clicking a shipment or order highlights the related entities.
- Everything on the map comes from `/operations/snapshot` and the current plan. Nothing is decorative. A corner label reads "Simulated positions".

**Inventory tab:** a table with one row per warehouse: on hand, reserved, blocked, available, incoming. Rows are separated by hairlines. A stale record shows a warn-coloured "Stale · last verified 10 days ago" label. After execution, changed cells show the previous value struck through beside the new one.

## 12. Modes, states and empty views

### Baseline modes

A deliberately conventional layout for the comparison, using the same tokens: a single chat column with the map and inventory read-only beside it. No constraints panel, input disabled while the agent runs. The approval dialog is the same.

| Mode | Banner | Timeline and plan history |
|---|---|---|
| `baseline` | "Baseline: prompt-and-wait" | Hidden. A "Working..." indicator only. |
| `baseline_info` | "Baseline + information" | Read-only timeline, findings, plan versions and What changed are visible. Input still disabled while the agent runs; no constraints panel. |

`baseline_info` exists to separate the effect of seeing the agent's work from the effect of being able to interrupt it ([Evaluation plan](EVALUATION_PLAN.md#22-the-information-display-confound)).

### Loading, empty and error states

Every panel has all three, in plain text, with no spinner as the only signal.

- **Loading:** skeleton rows with the final row heights, a flat grey block pulsing between two flat tones. No shimmer gradient. Pulsing is disabled under `prefers-reduced-motion`.
- **Empty:** a sentence that says what is missing and what happens next, never a bare "No data".
  - Plan: "No plan yet. The agent has finished 2 of 4 investigation steps."
  - Constraints: "No constraints. The agent plans from stock data alone. Add one when you know something the data does not."
  - Question open: "Waiting for your answer on the Mysuru or Chennai lane."
  - Task list: "No tasks. Create one for a delayed shipment."
- **Error:** what failed, and the action: "Could not load the plan. Retry."; on `409 revision_conflict`, "The task changed. Review and try again."

## 13. Realistic content

Layouts are built and tested against real text lengths. No placeholder strings in fixtures, stories or screenshots.

- Use the seed data verbatim: customers "Apex Motors", "Kaveri Retail", "Nandi Engineering", "Southline Traders"; "Bengaluru DC"; "Pune supplier".
- Keep one **stress fixture** with long values, used in component tests: "Sri Venkateshwara Auto Components (Peenya) Pvt. Ltd.", an order id with a 7-digit number, a ₹ amount of 1,24,500, a constraint summary of three lines. Nothing may overflow or truncate silently; truncated text has the full value in a tooltip and an accessible name.
- Show Indian number grouping for rupee amounts (₹1,24,500) and plain grouping for unit counts.

## 14. Accessibility

- All text and background pairs meet WCAG AA contrast, including every badge pair in section 2.1.
- All controls are reachable by keyboard. The Interrupt action has the shortcut `Ctrl/Cmd + I` and focuses the instruction box.
- Timeline updates are announced through an `aria-live="polite"` region; agent questions and approval requests use `assertive`.
- Dialogs trap focus and restore it on close.
- Status is always text plus colour or icon.
- Motion is limited to the pulse and spinner above and respects `prefers-reduced-motion`.

## 15. Review checklist for every screen

- [ ] No gradient, shadow (outside dialogs), emoji or non-Lucide icon
- [ ] Only the two radii; panels are separated by hairlines, not nested cards
- [ ] All spacing on the 4px scale
- [ ] Numbers are mono and tabular; key figures are large, metadata is small
- [ ] `--human` and `--agent` used only for their meanings
- [ ] Loading, empty and error states present and written out
- [ ] Tested with the stress fixture
