# OVERRIDE — UI/UX Design Specification

**Product:** OVERRIDE  
**Tagline:** AI Executes. Humans Decide.  
**Design direction:** Professional operational workspace for human-agent collaboration  
**Core:** PS3 — Human-Agent Interaction  
**Supporting domain:** PS2 — Inventory Intelligence  
**Version:** 1.0

---

# 1. Design Vision

OVERRIDE should look and behave like a serious workspace where a person and an AI agent collaborate on operational tasks.

The interface must communicate three things immediately:

1. What the agent is trying to accomplish.
2. What the agent is currently doing.
3. What control the human has over the task.

The interface is not a generic chatbot, a standard inventory dashboard or a futuristic AI control room.

It is a **shared human-agent workspace**.

The agent's plan, execution state, evidence and human interventions should be the central elements of the product.

## 1.1 Design priorities

Priority order:

1. Clarity of current task state.
2. Visibility of the agent's plan and actions.
3. Easy human intervention.
4. Evidence and explanation.
5. Approval and decision clarity.
6. Consistent visual design.
7. Decorative polish.

Do not sacrifice usability to make the interface look more futuristic.

# 2. Visual Identity

## 2.1 Overall visual direction

Use a dark, minimal, professional interface.

The design should feel:
- Focused.
- Technical.
- Reliable.
- Calm.
- Precise.
- Operational.

Avoid excessive neon colours, glowing borders, glassmorphism, large gradients, decorative 3D elements and oversized AI illustrations.

OVERRIDE should feel like a serious productivity tool rather than a gaming dashboard.

## 2.2 Colour palette

Use the following colour tokens as the initial design system.

| Token | Hex | Usage |
|---|---|---|
| `background` | `#0B1220` | Main application background |
| `surface-primary` | `#111C2E` | Main panels |
| `surface-secondary` | `#17243A` | Cards and elevated sections |
| `surface-tertiary` | `#1D2C43` | Hover and selected surfaces |
| `border` | `#26364D` | Dividers and panel borders |
| `text-primary` | `#E8EEF7` | Main text |
| `text-secondary` | `#9AAAC0` | Secondary information |
| `text-muted` | `#708199` | Subtle metadata |
| `accent-primary` | `#5B9BFF` | Primary actions and selected navigation |
| `accent-hover` | `#78ADFF` | Hover state |
| `success` | `#36B37E` | Completed and permitted states |
| `warning` | `#E7A94B` | Risk and pending attention |
| `danger` | `#E06464` | Failed, rejected and destructive actions |
| `info` | `#79B8D8` | Informational states |

### Colour rules

- Blue represents the primary interaction and focus colour.
- Green indicates a verified successful state.
- Amber indicates risk or a decision requiring attention.
- Red is reserved for errors, destructive actions and critical warnings.
- Do not use colour as the only indicator of a task state.
- Every important status must also contain readable text or an icon with an accessible label.

## 2.3 Typography

Use a clean interface typeface such as Inter.

Suggested hierarchy:

| Element | Suggested size |
|---|---:|
| Main page title | 24–28px |
| Section heading | 16–18px |
| Card heading | 14–16px |
| Body text | 14px |
| Secondary text | 12–13px |
| Metadata | 11–12px |

Use:
- Clear font weights.
- Comfortable line spacing.
- Consistent heading hierarchy.
- Tabular numerals for inventory quantities, dates and metrics.
- Short, readable labels.

Avoid making every section heading bold and large.

# 3. Layout System

## 3.1 Desktop layout

The main collaboration workspace should use three primary regions.

```text
┌──────────────────────────────────────────────────────────────────────┐
│ OVERRIDE       Workspace / Task                     User / Settings   │
├───────────────┬──────────────────────────────────┬───────────────────┤
│               │                                  │                   │
│ LEFT          │ MAIN COLLABORATION AREA          │ RIGHT             │
│ TASK NAV      │                                  │ CONTEXT PANEL     │
│               │ Task objective                    │                   │
│ Task list     │ Agent status                      │ Evidence          │
│ Filters       │ Execution plan                    │ Inventory facts   │
│ Recent tasks  │ Activity and interventions        │ Risk details      │
│               │ Approval request                  │ Assumptions       │
│               │                                  │                   │
├───────────────┴──────────────────────────────────┴───────────────────┤
│ TASK ACTIVITY TIMELINE                                                │
└──────────────────────────────────────────────────────────────────────┘
```

### Left navigation

Suggested width: 220–250px.

Contains:
- OVERRIDE identity.
- Workspace navigation.
- Active tasks.
- Pending approvals.
- Completed tasks.
- Evaluation view.
- Settings.

The task list should show concise information:
- Task title.
- Status.
- Last updated time.
- Small attention indicator where necessary.

### Main collaboration area

This is the most important region.

It should contain:
- Task header.
- Task objective.
- Agent status.
- Current plan.
- Activity updates.
- Human intervention interface.
- Approval or clarification area when necessary.

The current plan should be more prominent than a conversation transcript.

### Right context panel

Suggested width: 300–340px.

Contains context relevant to the active task:
- Evidence.
- Inventory position.
- Affected orders.
- Supplier delivery details.
- Risk explanation.
- Data assumptions.
- Unknown or conflicting information.

The content should change based on the selected task or plan step.

### Bottom timeline

Displays:
- Task creation.
- Agent status changes.
- Plan revisions.
- Tool execution.
- Human interventions.
- Approval decisions.
- Errors and recovery.
- Final completion.

The timeline must be chronological and distinguish human actions from agent actions.

## 3.2 Responsive behaviour

On narrower screens:
- Collapse the left navigation into a drawer.
- Move the right context panel into a tab or drawer.
- Preserve access to pause and intervention controls.
- Allow plan steps to wrap without hiding their status.
- Stack inventory tables when necessary.
- Avoid horizontal scrolling for the main task workflow.

The primary user journey must remain usable without a desktop-width screen.

# 4. Main Application Screens

## 4.1 Workspace Overview

Purpose: Give users a quick overview of ongoing work.

Display:
- Active task count.
- Tasks requiring human input.
- Pending approvals.
- Recently completed tasks.
- Recent inventory events.
- Task cards with clear states.

Suggested structure:

```text
OVERRIDE
Human-AI Collaboration Workspace

[Active Tasks] [Waiting for Input] [Awaiting Approval]

ACTIVE TASKS
------------------------------------------------
Supplier Delay — Order Risk Investigation
Status: Investigating
Last update: ...

Inventory Discrepancy Review
Status: Waiting for Input
Last update: ...

PENDING APPROVALS
------------------------------------------------
Purchase Order Proposal — ...
```

Do not turn the overview into a large collection of decorative charts. Show operational information that helps users decide what to inspect next.

## 4.2 Active Collaboration Workspace

This is the primary OVERRIDE screen and the most important screen for the hackathon demonstration.

### Task header

Display:
- Task title.
- Task ID.
- Source event.
- Task status.
- Creation time.
- Assigned user if available.

Example:

```text
Supplier Delay — Order Risk Investigation

Triggered by: Supplier delivery delay
Status: RUNNING
Task ID: TASK-001
```

### Objective section

Show a short explanation of what the agent is trying to achieve.

Example:

```text
OBJECTIVE

Identify customer orders affected by the delayed supplier delivery,
evaluate available inventory and prepare safe recovery alternatives.
```

The objective must be editable only through an explicit user action.

### Agent status section

Show:
- Current activity.
- Current step.
- Completed steps.
- Next planned step.
- Waiting reason, if any.

Example:

```text
AGENT STATUS

Investigating inventory availability

Completed: 2 steps
Current: Evaluating affected orders
Next: Compare recovery alternatives
```

This should report actual execution state, not an invented activity message.

### Plan section

The plan is the main visual component.

Example:

```text
EXECUTION PLAN

01  Retrieve supplier delivery details       COMPLETED
02  Calculate inventory availability          COMPLETED
03  Identify affected customer orders         RUNNING
04  Compare recovery alternatives             READY
05  Prepare purchase-order proposal           BLOCKED
```

Each step can expand to show:
- Purpose.
- Dependencies.
- Evidence.
- Result.
- Status.
- Available human actions.

Allow eligible plan steps to be edited or rejected.

Do not allow the user to accidentally edit a completed historical result as though it were still pending.

### Activity and collaboration section

Show a chronological stream of meaningful events.

Example:

```text
AGENT

The supplier delivery date has changed.
Three customer orders may be affected.

EVIDENCE

The current stock calculation indicates a shortage
against the combined demand.

HUMAN

Do not reallocate stock from the protected customer order.

AGENT

Constraint recorded.
Recalculating the recovery alternatives.
```

The interface should make it easy to distinguish:
- Human message.
- Agent update.
- System event.
- Verified tool result.
- Clarification request.

This is a collaboration history, not a display of hidden chain-of-thought.

### Human intervention composer

Place the intervention input in a persistent and obvious location.

It should support:
- Natural-language redirect.
- Constraint changes.
- Requests for explanation.
- Requests to stop or modify a plan.

Example placeholder:

```text
Tell the agent what should change...
```

A submitted instruction must be acknowledged by the backend before the UI displays it as successfully applied.

### Task controls

Keep important controls accessible.

Recommended controls:
- Pause.
- Resume.
- Interrupt.
- Cancel.
- Request explanation.

Only show controls relevant to the current state.

For example:
- Show Pause while a task is running.
- Show Resume while paused.
- Show approval controls when a valid approval request exists.
- Do not show Approve on an ordinary informational recommendation.

Confirm cancellation and other destructive operations.

## 4.3 Plan Review Screen

Purpose: Allow users to review a plan before or during execution.

Display:
- Current plan version.
- Objective.
- Plan summary.
- Ordered steps.
- Dependencies.
- Approval requirements.
- Evidence requirements.
- Previous versions.

When a plan changes, show a comparison:

```text
PLAN VERSION 2 → PLAN VERSION 3

Changed:
- Protected order constraint added.
- Allocation simulation updated.

Unchanged:
- Supplier event investigation.
- Initial inventory calculation.

Invalidated:
- Previous allocation recommendation.
```

Do not hide old versions.

The human should be able to understand what changed and why.

## 4.4 Approval Review Screen

Purpose: Make consequential decisions understandable before the human acts.

Display:
- Proposed action.
- Reason for the proposal.
- Relevant inventory records.
- Quantities and affected orders.
- Expected impact.
- Assumptions.
- Known limitations.
- Approver identity or required role.

Buttons:
- Approve.
- Reject.
- Request changes.

The approval interface must distinguish between:
- Proposal created.
- Approval pending.
- Approved as a simulated decision.
- Rejected.
- Changes requested.
- Executed external action.

The MVP must not display a real purchase order as sent or created when only a simulated proposal exists.

## 4.5 Task Timeline and Audit Screen

Purpose: Show what actually happened.

Each event should show:
- Timestamp.
- Actor.
- Event type.
- Summary.
- Related plan version.
- Related step.
- Result or error.

Example:

```text
10:15 — SYSTEM
Supplier delivery delay received.

10:15 — AGENT
Task created.

10:16 — AGENT
Plan version 1 generated.

10:18 — TOOL
Inventory availability calculation completed.

10:20 — HUMAN
Protected-order constraint added.

10:21 — SYSTEM
Plan version 1 marked partly stale.

10:22 — AGENT
Plan version 2 generated.
```

Do not let the audit timeline become an editable chat history.

## 4.6 Evaluation Screen

Purpose: Present the project's comparative experiment.

Display:
- Baseline condition.
- OVERRIDE condition.
- Test scenario.
- Participant or run identifier.
- Task correctness.
- Completion time.
- Action errors.
- Intervention count and type.
- Recovery time.
- Perceived control and effort results.

Use charts only when they make a comparison easier to understand.

Always display the number of participants or test runs associated with a result.

Label preliminary or incomplete data honestly.

Do not present fabricated or placeholder numbers as experimental findings.

# 5. Component Specifications

## 5.1 TaskListItem

Displays:
- Task title.
- Status.
- Short description.
- Updated time.
- Attention indicator.

Interaction:
- Opens the selected task.
- Shows a clear selected state.
- Does not hide pending approval information.

## 5.2 TaskHeader

Displays:
- Task name.
- Task ID.
- Source event.
- Current state.
- Creation time.
- Relevant actions.

## 5.3 AgentStatusIndicator

Displays:
- Running.
- Planning.
- Waiting.
- Paused.
- Blocked.
- Completed.
- Failed.

Use both an icon and a text label.

Do not use a continuously animated indicator to imply activity when the backend is idle.

## 5.4 TaskObjective

Displays the current task objective and important constraints.

If the objective changes, show that a human change was made and record the updated version.

## 5.5 PlanStep

Displays:
- Step number.
- Step title.
- Status.
- Dependency information.
- Evidence.
- Result summary.
- Available actions.

Expanded state should provide enough detail to understand the step without overwhelming the main plan.

## 5.6 PlanVersionHistory

Displays:
- Version number.
- Creation time.
- Reason for revision.
- Human or agent initiator.
- Summary of changes.

## 5.7 InterventionComposer

Accepts:
- Free-text instruction.
- Optional structured constraints.
- Optional target step.

After submission:
- Show pending state.
- Wait for backend acknowledgement.
- Display validation errors.
- Show whether the intervention was applied, rejected or requires clarification.

## 5.8 TaskControlBar

Displays:
- Pause.
- Resume.
- Interrupt.
- Cancel.
- Relevant approval state.

The available buttons must depend on backend task state.

## 5.9 EvidenceCard

Displays:
- Evidence title.
- Source type.
- Source identifier.
- Relevant value.
- Timestamp.
- Calculation or rule where applicable.

The user should be able to trace an important recommendation to its supporting evidence.

## 5.10 InventoryPositionCard

Displays:
- SKU.
- Location.
- On-hand quantity.
- Allocated quantity.
- Reserved quantity, if separate.
- Incoming quantity.
- Available-now quantity.

Show units consistently.

## 5.11 AffectedOrdersTable

Displays:
- Order ID.
- SKU.
- Required quantity.
- Allocated quantity.
- Requested delivery date.
- Risk state.
- Reason.

Use sortable columns only when sorting helps the current task.

## 5.12 AlternativePlanComparison

Compares recovery options using:
- Orders protected.
- Orders exposed.
- Quantity differences.
- Expected date effects.
- Assumptions.
- Trade-offs.

Never label an option as the best choice without explaining the criteria used.

## 5.13 ApprovalRequestPanel

Displays:
- Proposed action.
- Impact.
- Supporting evidence.
- Assumptions.
- Required role.
- Available decisions.

## 5.14 AuditEvent

Displays:
- Actor type.
- Timestamp.
- Event summary.
- Event category.
- Related task or plan version.

Human and agent activity must be visually distinguishable.

## 5.15 UncertaintyNotice

Displays:
- Missing information.
- Conflicting information.
- Estimated values.
- The consequence of the uncertainty.
- What clarification is required.

It should explain what is unknown rather than simply showing a generic warning.

# 6. Interaction States

## 6.1 Monitoring

The agent is observing or receiving events.

Display:
- Monitoring status.
- Recent relevant events.
- No false indication of active execution.

## 6.2 Planning

The agent is preparing or updating a structured plan.

Display:
- Planning status.
- Current objective.
- Plan generation state.
- Clarification request if required.

## 6.3 Running

The agent is executing permitted steps.

Display:
- Current step.
- Recent tool results.
- Progress.
- Pause and interrupt controls.

## 6.4 Waiting for Input

A human decision or clarification is required.

Display:
- Exact question or missing field.
- Why the information matters.
- Relevant evidence.
- Input control.

Do not keep showing a running animation while waiting for the human.

## 6.5 Awaiting Approval

A consequential proposal is pending.

Display:
- Proposal details.
- Evidence.
- Expected impact.
- Approval controls.

Do not allow the next dependent action to proceed.

## 6.6 Paused

The human has paused execution.

Display:
- Paused status.
- Last completed step.
- Pending step.
- Resume and cancel controls.
- Any action that was still in progress when the pause request was received.

## 6.7 Blocked

The task cannot safely proceed.

Display:
- Reason for the block.
- Missing requirement.
- Relevant error or policy.
- Available recovery action.

## 6.8 Completed

The task has reached its final state.

Display:
- Outcome summary.
- Completed steps.
- Unresolved issues.
- Evidence.
- Timeline.

## 6.9 Failed

Execution could not complete.

Display:
- Failed step.
- Failure reason.
- Partial work.
- Safe recovery options.

Never hide partial success.

# 7. Human Intervention Behaviour

Human intervention is the defining interaction requirement.

### Pause

- The user selects Pause.
- The frontend sends a backend pause request.
- The interface shows a pending pause state.
- The backend acknowledges the request.
- The execution coordinator stops starting new steps at a safe checkpoint.
- The interface shows the confirmed paused state.

Do not immediately claim that execution has stopped if a tool call is still in progress.

### Redirect

- The user enters a new instruction.
- The frontend sends it to the intervention API.
- The backend validates and records it.
- The agent interprets the instruction into structured changes.
- The policy engine checks the resulting action plan.
- Affected steps become stale.
- The agent generates a revised plan.
- The interface displays the new version and its differences.

### Resume

- The user selects Resume.
- The backend checks the current task and plan state.
- Only valid ready steps can execute.
- The interface shows the confirmed state.

### Cancel

- Ask the user to confirm.
- Send the request to the backend.
- Stop new steps from starting.
- Record the cancellation.
- Explain what work has already been completed.

### Approval

- The user reviews the pending proposal.
- The user selects a decision.
- The backend validates the actor and approval state.
- The frontend displays the confirmed decision.

# 8. Motion and Feedback

Use restrained motion.

Appropriate:
- Subtle panel transitions.
- Small state-change animations.
- Expand/collapse plan steps.
- Clear loading indicators.
- Short confirmation feedback.

Avoid:
- Continuous glowing effects.
- Large bouncing or floating elements.
- Excessive parallax.
- Decorative loading screens.
- Animations that delay human intervention.

Motion must never make an important control difficult to locate or use.

# 9. Accessibility

- Maintain readable contrast.
- Support keyboard navigation.
- Provide visible focus states.
- Use semantic buttons and headings.
- Label form controls.
- Provide accessible status announcements for important updates.
- Do not rely on colour alone.
- Maintain readable text sizes.
- Ensure expanded and collapsed sections are keyboard accessible.
- Confirm destructive actions.
- Keep numeric columns aligned.
- Display units alongside quantities.
- Avoid rapid auto-scrolling that moves the user's focus.

Target WCAG 2.2 AA where practical and verify important text and control contrast with an actual contrast checker before finalising the interface.

# 10. Loading, Empty, Error and Recovery States

Every major component must have defined non-success states.

### Loading

Show what is loading and avoid making the user think the task has stopped.

### Empty

Explain why no data is available.

Example:

```text
No affected orders found.

The current scenario did not identify orders exposed
to this supplier delivery delay.
```

### Error

Explain what failed and whether the task is still running.

### Reconnecting

Show when live updates are disconnected.

Fetch the latest authoritative task state after reconnecting.

### Partial result

Display completed work and the failed or blocked part separately.

Do not hide successful steps because a later step failed.

### Stale data

Display a warning when evidence or calculations belong to an earlier plan or data version.

# 11. Suggested Frontend Component Structure

```text
frontend/src/
├── components/
│   ├── layout/
│   │   ├── AppShell.tsx
│   │   ├── Sidebar.tsx
│   │   ├── Topbar.tsx
│   │   └── ContextPanel.tsx
│   ├── ui/
│   ├── status/
│   ├── feedback/
│   └── data-display/
├── features/
│   ├── workspace/
│   │   ├── WorkspacePage.tsx
│   │   ├── TaskNavigation.tsx
│   │   └── WorkspaceOverview.tsx
│   ├── tasks/
│   │   ├── TaskHeader.tsx
│   │   ├── TaskObjective.tsx
│   │   ├── TaskStatus.tsx
│   │   └── TaskControls.tsx
│   ├── plans/
│   │   ├── PlanViewer.tsx
│   │   ├── PlanStep.tsx
│   │   ├── PlanEditor.tsx
│   │   └── PlanVersionHistory.tsx
│   ├── interventions/
│   │   ├── InterventionComposer.tsx
│   │   └── InterventionHistory.tsx
│   ├── evidence/
│   │   ├── EvidencePanel.tsx
│   │   └── EvidenceCard.tsx
│   ├── approvals/
│   │   ├── ApprovalQueue.tsx
│   │   └── ApprovalReview.tsx
│   ├── inventory/
│   │   ├── InventoryPosition.tsx
│   │   ├── AffectedOrders.tsx
│   │   └── AlternativeComparison.tsx
│   ├── timeline/
│   │   ├── TaskTimeline.tsx
│   │   └── AuditEvent.tsx
│   └── evaluation/
│       ├── EvaluationOverview.tsx
│       └── ComparisonResults.tsx
├── hooks/
├── services/
├── types/
└── app/
```

This is a suggested structure. The team may adjust file organisation while preserving the component responsibilities.

# 12. Design Acceptance Criteria

The design is accepted when:

1. A user can identify the current task state without opening multiple screens.
2. The current agent objective is visible.
3. The execution plan is more prominent than the chat transcript.
4. A user can locate Pause or the relevant control while a task is running.
5. The user can submit a redirect without losing the current task context.
6. A plan revision clearly shows what changed.
7. Important recommendations display supporting evidence.
8. Unknown and conflicting information is visibly labelled.
9. Pending approvals are visually distinct from completed actions.
10. Simulated purchase-order approval is not represented as a real purchase order.
11. Task history distinguishes agent actions from human decisions.
12. Loading, failure and recovery states are implemented.
13. The interface remains usable at narrower screen sizes.
14. Keyboard and contrast checks are completed.
15. The core supplier-delay demonstration can be completed without navigating through unrelated dashboard features.

# 13. Final Design Principle

The OVERRIDE interface should never make the human wonder:

- What is the agent doing?
- Why is it doing that?
- Did it actually complete the action?
- Which information supports its recommendation?
- Can I stop or change it?
- Is it waiting for my approval?
- What happened after I intervened?

The workspace must answer these questions through visible task state, structured plans, evidence, meaningful controls and a reliable history.

**The interface should make the agent's work understandable and the human's authority unmistakable.**
