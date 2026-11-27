# OVERRIDE — Product Requirements Document

**Tagline:** AI Executes. Humans Decide.  
**Hackathon:** RESURRECT  
**Core problem statement:** PS3 — Human-Agent Interaction  
**Supporting problem statement:** PS2 — Inventory Intelligence  
**Product type:** Human-agent collaboration platform  
**Document status:** Integrated project definition  
**Version:** 1.0

---

## 1. Executive Summary

OVERRIDE is a human-agent collaboration platform that gives people meaningful visibility, control and decision authority while AI agents perform multi-step tasks.

Traditional prompt-and-wait interaction generally centres on a user submitting a request and receiving a response. OVERRIDE is designed around a persistent shared task workspace. The agent makes its objective and proposed plan visible, performs permitted work, reports verified progress, identifies uncertainty, and requests human input when necessary.

The human can inspect and edit the plan, monitor execution, pause or interrupt the agent, change constraints, reject proposed steps, and approve or reject consequential actions. These controls must change actual backend execution state; they must not be cosmetic interface elements.

### The integrated project direction

OVERRIDE has two connected parts:

**PS3 — Human-Agent Interaction: Core platform**

This is the main product innovation. It owns the collaboration model, task lifecycle, shared plan, runtime intervention, autonomy policy, evidence presentation, approvals and audit history.

**PS2 — Inventory Intelligence: Supporting domain**

This is the first application domain. It provides realistic operational events, inventory records, customer orders, supplier delivery information, allocation constraints and decisions that the collaboration engine can investigate and propose solutions for.

The distinction is fundamental:

> PS3 defines how a human and an AI agent work together. PS2 gives that collaboration a concrete operational problem to solve.

OVERRIDE must not become an inventory dashboard with a chatbot attached. The inventory system is a domain adapter connected to a reusable human-agent collaboration engine.

## 2. Background and Evolution of the Project

The original OVERRIDE concept identified two possible primary demonstrations:

1. Software development assistance.
2. Healthcare information assistance.

The software-development concept involved codebase inspection, planning, controlled code changes, testing and code-diff review. The healthcare-information concept involved extracting and summarising authorised records, identifying missing or conflicting information, and preparing evidence-grounded material for professional review.

Those ideas established the intended direction of OVERRIDE: one collaboration model that could support different application domains.

For the RESURRECT project, the team has selected a more concrete implementation direction:

- PS3 remains the core collaboration platform.
- PS2 becomes the primary demonstration domain.
- Software development and healthcare information assistance remain possible future domain adapters.
- They are not separate MVP commitments.

This is a scope decision, not a rejection of the original vision. It gives the team one shared engine and one operational domain to implement, demonstrate and evaluate properly.

## 3. Problem Definition

### 3.1 PS3 — Human-Agent Interaction

AI agents can produce plans and execute multiple steps, but users need a meaningful role while this work is happening.

The project addresses four central areas:

**Interaction design**

Move beyond a one-directional prompt-and-response experience. Humans and agents should be able to initiate work, ask questions, propose changes, interrupt, redirect and hand control to one another.

**Trust and transparency**

The human should be able to distinguish what the agent plans to do, what it actually did, what the system verified, what it inferred and what remains unknown.

**Human-in-the-loop control**

The human should be able to change the task while execution is underway. Pause, interrupt, redirect, plan editing and approval must affect the backend, not just the screen.

**Agent behaviour modelling**

The agent should know when it can continue autonomously, when it should ask for clarification, when a human decision is required, and when an action must be blocked.

### 3.2 PS2 — Inventory Intelligence

Inventory operations provide the first domain in which the collaboration model will be demonstrated.

The system will work with synthetic or explicitly authorised inventory data to:

- Calculate inventory position.
- Identify shortages.
- Find customer orders affected by stock or supplier delays.
- Detect potential requested-date / CRD risks.
- Compare allocation and replenishment alternatives.
- Explain why an order or supplier is considered at risk.
- Prepare a purchase-order proposal for human review.

The inventory engine must provide deterministic facts and calculations. The LLM may interpret requests and explain results, but it must not invent inventory data or become the authoritative calculation engine.

**Requirement verification note:** The official RESURRECT problem-statement document remains the authority for the exact organiser wording and evaluation criteria. Before the final submission, verify the PS2 and PS3 titles, required terminology and page-specific evaluation requirements against that document.

## 4. Research-Informed Product Positioning

OVERRIDE is being developed in an existing research and engineering landscape. The project must learn from prior systems without presenting established mechanisms as original inventions.

### 4.1 ResearStudio

ResearStudio presents a collaborative-workshop approach for deep-research agents. It uses a live plan-as-document and exposes actions and intermediate artefacts. Users can pause, edit plans or files, take control and resume execution.

**What OVERRIDE should study:**
- Persistent shared task state.
- Live visibility of work.
- Plan editing during execution.
- Smooth transfer between human-led and agent-led work.

**What OVERRIDE must investigate beyond simple feature imitation:**
- How inventory-domain constraints are represented and enforced.
- How human changes invalidate and recalculate dependent operational decisions.
- How evidence from inventory records is attached to recommendations.
- How domain-specific policies affect autonomy and approval.
- Whether these mechanisms improve measurable outcomes over a defined baseline.

### 4.2 OpenAgents

OpenAgents provides a shared collaboration environment where people and agents can work with common threads, tasks, files and knowledge.

**What OVERRIDE should study:**
- Shared context.
- Persistent workspaces.
- Event-driven task coordination.
- Clear separation between collaboration surfaces and the agent runtime.

### 4.3 OpenHands

OpenHands provides an agent-development and execution ecosystem, including agent-server APIs, tools, workspaces, events and a user-facing control surface.

**What OVERRIDE should study:**
- Agent execution boundaries.
- API separation.
- Tool and workspace management.
- Typed interfaces and observable execution events.

### 4.4 HumanLayer

HumanLayer provides useful patterns around human approvals, workflow phases, task sessions and review checkpoints.

**What OVERRIDE should study:**
- Explicit review boundaries.
- Human approval before sensitive tool execution.
- Resumable workflows.
- Clear records of approval decisions.

### 4.5 Research conclusion

Plan visibility, intervention, approval and shared task workspaces already exist in related systems. OVERRIDE will not claim to have invented them.

The project's intended contribution is to design and evaluate a particular integration of:

1. Event-driven domain tasks.
2. Persistent, structured human-agent task state.
3. Policy-governed execution.
4. Evidence-linked inventory recommendations.
5. Human intervention that changes the active plan.
6. Deterministic replanning after changed constraints.
7. A controlled comparison against conventional prompt-and-wait interaction.

This is a proposed contribution to be demonstrated and evaluated, not a claim that no existing system has similar capabilities.

## 5. Product Vision

**Vision:** Make AI-agent work understandable and steerable while it is happening, not merely reviewable after completion.

**Positioning:** OVERRIDE is a human-agent collaboration workbench in which an AI agent can investigate and plan within defined boundaries while humans retain visibility, intervention capability and decision authority.

**Core promise:**

- The agent can investigate.
- The agent can propose.
- The agent can execute permitted steps.
- The human can understand, change, stop and approve.
- The system records what happened.

OVERRIDE does not promise to eliminate hallucinations or guarantee perfect agent behaviour. It aims to reduce unsupported outputs and unsafe actions through validation, evidence, policy enforcement, human oversight and auditability.

## 6. Product Goals

1. Create a coherent interaction model that goes beyond prompt-and-wait.
2. Display the agent's objective, plan, current activity and execution status.
3. Give humans meaningful control during task execution.
4. Ensure interruptions and redirects change backend execution.
5. Preserve task context and plan history when human instructions change.
6. Make evidence and uncertainty visible.
7. Apply explicit autonomy rules according to action type and consequence.
8. Use deterministic inventory services as the source of operational facts.
9. Demonstrate one complete PS2 scenario through the PS3 platform.
10. Evaluate OVERRIDE against a clearly defined conventional baseline.
11. Keep the collaboration engine sufficiently independent of the inventory domain to support future adapters.

## 7. Non-Goals

The MVP will not:

- Build a complete ERP or warehouse-management system.
- Build a complete procurement platform.
- Connect to live supplier or enterprise inventory systems.
- Create or transmit real purchase orders.
- Send real supplier emails.
- Make autonomous procurement commitments.
- Diagnose patients or recommend medical treatment.
- Modify a real software repository autonomously as part of the current hackathon demonstration.
- Deliver separate full-scale software-development and healthcare products.
- Use an LLM as the source of truth for stock quantities, date calculations or permissions.
- Execute arbitrary shell commands or unrestricted external actions.
- Depend on physical IoT equipment.
- Introduce multi-agent orchestration without a specific demonstrated need.
- Claim production readiness based on a hackathon prototype.

## 8. Target Users

### 8.1 Inventory Planner

The primary user. Monitors stock, supplier events, customer orders and delivery risks. Reviews agent recommendations and communicates business priorities.

### 8.2 Operations Manager

Reviews higher-impact proposals, establishes constraints and approves consequential simulated actions.

### 8.3 Evaluator / Observer

Views task runs, plan versions, evidence, interventions and outcomes. This role can be read-only.

The MVP may implement a simplified role model, but approval decisions must still be associated with an explicit user identity or test actor.

## 9. Main Use Case

### Supplier Delay and Customer Order Risk

A supplier delivery is delayed. The delay may affect several customer orders and their requested delivery dates.

OVERRIDE should demonstrate the following workflow:

1. A supplier delay event is received.
2. The system creates a task and explains why it was initiated.
3. The agent requests relevant inventory, supplier and customer-order data.
4. The inventory services calculate availability and identify affected orders.
5. The agent generates a structured recovery plan.
6. The human reviews the plan and its evidence.
7. The human changes an important constraint, such as protecting the highest-priority order from reallocation.
8. The collaboration engine interrupts or stops dependent execution at a safe checkpoint.
9. The inventory services recalculate the alternatives under the new constraint.
10. The agent presents a revised plan and explains what changed.
11. The agent prepares a purchase-order proposal if appropriate.
12. The task pauses until an authorised human approves, rejects or requests changes.
13. The system displays the final result and a complete activity timeline.

All quantities, supplier identifiers and order data in the demonstration must come from the seeded dataset. Any illustrative numbers used in documentation must not be presented as real operational records.

## 10. Core User Journey

### Stage A — Task initiation

A task can begin from:
- A user-submitted request.
- A configured inventory event.

The system creates a persistent task with an objective, source event, initial context and status.

### Stage B — Task understanding

The agent interprets the request and identifies:
- The objective.
- Relevant inventory entities.
- Constraints.
- Missing information.
- Actions it may need to perform.

If a missing detail materially changes the outcome, the agent asks a targeted question before proceeding.

### Stage C — Planning

The agent creates a structured plan. The human can inspect it and change eligible steps or constraints.

The user-facing plan must be understandable without exposing internal model reasoning.

### Stage D — Execution

The execution coordinator runs permitted steps through domain services. The workspace displays progress, verified results and failures.

### Stage E — Human intervention

The human can:
- Pause execution.
- Resume execution.
- Interrupt at a safe checkpoint.
- Redirect the task.
- Change constraints.
- Edit an eligible plan step.
- Reject a proposed action.
- Cancel the task.

The system records the intervention and checks which existing plan steps are no longer valid.

### Stage F — Replanning

The system creates a new plan revision when the intervention materially changes the task. It recalculates affected results using the inventory domain services.

### Stage G — Approval

Consequential actions remain pending until an authorised human makes a decision.

For the MVP, purchase-order actions are proposals only. Approval records a simulated decision; it does not create a real purchase order.

### Stage H — Completion and verification

The user receives:
- A concise outcome summary.
- Completed and incomplete steps.
- Evidence supporting important conclusions.
- Unresolved risks and assumptions.
- Approval decisions.
- A chronological task history.

## 11. Functional Requirements

### FR-01 — Persistent Task Management [P0]

- Create tasks from user requests and configured inventory events.
- Assign stable task identifiers.
- Store the task objective, owner, source and current status.
- Support pause, resume, cancellation and completion.
- Preserve state across page refresh and backend restart.

### FR-02 — Structured Planning [P0]

- Generate a structured plan for multi-step tasks.
- Show step descriptions, dependencies, action types and statuses.
- Identify steps that require human input or approval.
- Allow the user to edit eligible steps and constraints.
- Preserve previous plan versions.
- Display a concise summary of changes between versions.

### FR-03 — Visible Execution [P0]

- Display the current step and recent verified activity.
- Show completed, active, blocked and pending steps.
- Distinguish planned actions from executed actions.
- Show tool output and failures.
- Never represent an unexecuted proposal as a completed operation.

### FR-04 — Meaningful Human Intervention [P0]

- Pause and resume execution.
- Interrupt the agent at defined checkpoints.
- Accept redirects and constraint changes.
- Allow rejection or editing of eligible plan steps.
- Cancel tasks.
- Preserve task context.
- Revalidate dependent steps after material changes.
- Record interventions in the audit history.

### FR-05 — Evidence and Transparency [P0]

- Link important conclusions to source records or deterministic calculations.
- Distinguish verified facts, assumptions, estimates, model interpretations and unknowns.
- Display the source and timestamp of material information where available.
- Explain recommendation trade-offs.
- Display conflicting or incomplete records.
- Provide concise rationale rather than hidden chain-of-thought.

### FR-06 — Uncertainty Handling [P0]

- Detect required fields that are missing.
- Identify conflicting values.
- Request clarification when ambiguity changes the decision.
- Escalate uncertain high-impact decisions.
- Never silently convert unknown values to zero.
- Clearly label estimates and simulated information.
- Do not claim a tool action succeeded without backend confirmation.

### FR-07 — Autonomy and Policy Enforcement [P0]

- Apply explicit policies to each action type.
- Permit approved read-only investigation and deterministic calculations.
- Allow plan generation as a proposal.
- Require human input for unresolved business-priority conflicts.
- Require human approval for consequential actions.
- Enforce all decisions in backend services.
- Fail closed when permission information is unavailable or ambiguous.

### FR-08 — Inventory Intelligence [P0]

- Maintain synthetic inventory, customer-order, supplier and delivery records.
- Calculate inventory position deterministically.
- Identify orders affected by a shortage or delayed delivery.
- Evaluate order risk using documented business rules.
- Simulate allocation and replenishment alternatives.
- Prepare purchase-order proposals.
- Return structured results and evidence references to the collaboration engine.

### FR-09 — Approval Workflow [P0]

- Create a pending proposal containing the requested action, quantities, impact and evidence.
- Support approve, reject and request-changes outcomes.
- Verify actor permissions server-side.
- Record the actor, decision and timestamp.
- Prevent an unapproved action from executing.
- Keep external procurement execution disabled in the MVP.

### FR-10 — Audit and Replay [P0]

- Record task creation and triggering events.
- Record plan versions and step transitions.
- Record tool calls and their results.
- Record human interventions and approval decisions.
- Record failures and recoveries.
- Display a chronological timeline.
- Support running the same seeded scenario repeatedly.

### FR-11 — Baseline Evaluation [P0]

- Provide or document a conventional prompt-and-wait workflow.
- Run comparable tasks under baseline and OVERRIDE conditions.
- Record completion, correctness, time, errors and interventions.
- Collect user feedback about control, trust, understanding and effort.
- Export or present the collected evaluation results.

## 12. Task and Plan States

### Task states

| State | Meaning |
|---|---|
| `queued` | Task created but not started |
| `planning` | Agent is preparing a plan |
| `running` | Permitted steps are executing |
| `waiting_for_input` | Human clarification or intervention is required |
| `awaiting_approval` | A consequential proposal requires an authorised decision |
| `paused` | Execution is stopped by a human or policy |
| `blocked` | Required information or a permitted next action is unavailable |
| `completed` | Task finished and final state was recorded |
| `failed` | Task could not complete because of an execution failure |
| `cancelled` | Task was cancelled |

### Plan-step states

| State | Meaning |
|---|---|
| `proposed` | Step has been generated but not accepted for execution |
| `ready` | Dependencies and policy checks permit execution |
| `running` | Step is currently executing |
| `awaiting_input` | Human information is required |
| `awaiting_approval` | Human approval is required |
| `blocked` | Step cannot currently proceed |
| `completed` | Step completed and result was recorded |
| `rejected` | Human or policy rejected the step |
| `failed` | Execution failed |
| `cancelled` | Step was cancelled |
| `stale` | A later intervention invalidated the step's assumptions or inputs |

## 13. Inventory Domain Requirements

### 13.1 Required entities

- Inventory item / SKU.
- Inventory location.
- Inventory balance.
- Customer order.
- Customer order line.
- Supplier.
- Supplier delivery.
- Allocation record.
- Allocation policy.
- Purchase-order proposal.

### 13.2 Required definitions

The team must document the exact meaning of:
- On-hand quantity.
- Allocated quantity.
- Reserved quantity.
- Incoming quantity.
- Available-now quantity.
- Projected availability.
- Order priority.
- Requested delivery date / CRD.
- Supplier expected arrival date.

### 13.3 Example calculation contract

A simplified calculation may be:

`available_now = on_hand - allocated - reserved_not_already_in_allocated`

`projected_available(date) = available_now + eligible_incoming_by(date)`

This is a proposed MVP formula, not a universal inventory standard. The project must define whether reserved quantities are already included in allocated quantities, whether incoming stock is eligible for allocation, and how location and date affect availability.

The implementation must prevent double-counting.

### 13.4 Risk rules

The initial system should use explicit rules rather than an unvalidated predictive model.

For each affected customer order, the service should consider:
- Required quantity.
- Available quantity.
- Existing allocations.
- Supplier arrival timing.
- Requested delivery date.
- Explicit order priority.
- Any documented business constraints.

The service must return the reason for the risk, not only a red/green label.

## 14. Autonomy Policy

The initial autonomy model is:

| Action | Default policy |
|---|---|
| Read inventory records | Autonomous |
| Read customer-order records | Autonomous |
| Read supplier delivery records | Autonomous |
| Calculate inventory availability | Autonomous |
| Identify potentially affected orders | Autonomous |
| Generate a recovery-plan proposal | Autonomous proposal |
| Resolve an undocumented priority conflict | Ask human |
| Change a protected order allocation | Approval or explicit human instruction |
| Prepare a purchase-order proposal | Draft permitted |
| Create or send a real purchase order | Disabled in MVP; would require explicit approval |
| Send a supplier email | Disabled in MVP; draft-only if later implemented |

Policy must be implemented on the server. The LLM must never be allowed to change its own permission level.

## 15. Non-Functional Requirements

### Reliability
- Persist task and plan state.
- Recover from interrupted execution.
- Use bounded retry policies.
- Expose tool failures instead of hiding them.

### Correctness
- Calculate inventory figures in deterministic services.
- Validate schemas and tool inputs.
- Test business rules independently from the LLM.

### Safety
- Enforce permissions server-side.
- Require approval for consequential actions.
- Fail closed when required approval cannot be verified.
- Do not issue real external procurement actions in the MVP.

### Explainability
- Link recommendations to data and calculations.
- Separate facts from assumptions.
- Show why a step is blocked or awaiting approval.

### Responsiveness
- Stream progress updates where useful.
- Do not make the interface depend on continuous token streaming.
- Ensure that state updates remain consistent with backend state.

### Maintainability
- Keep PS3 collaboration logic separate from PS2 inventory rules.
- Use typed interfaces and documented API contracts.
- Keep the initial system simple enough for a three-member team to test and maintain.

### Privacy
- Use synthetic demonstration records unless the team has explicit authorisation for real data.
- Do not place unnecessary personal or confidential information in prompts or logs.
- Do not use actual patient records in the current MVP.

## 16. MVP Scope

### P0 — Must be demonstrated

1. One supplier-delay or shortage scenario.
2. Seeded and internally consistent inventory data.
3. Deterministic availability and order-risk calculations.
4. Event-driven or user-triggered task creation.
5. A persistent task workspace.
6. Structured execution plan.
7. Visible agent progress.
8. Pause, resume, interrupt and redirect.
9. Replanning after a meaningful human change.
10. Evidence-linked recommendations.
11. A simulated purchase-order proposal with an approval gate.
12. Audit timeline.
13. A conventional prompt-and-wait baseline.
14. A recorded comparative evaluation.

### P1 — Implement after P0 works

- Alternative allocation comparisons.
- Per-step edit and reject.
- Explicit data-conflict handling.
- Scenario replay and evaluation export.
- Multiple inventory locations.

### P2 — Future extensions

- Supplier email drafts.
- Live inventory integration.
- Live supplier integration.
- Predictive demand or lead-time models.
- Software-development domain adapter.
- Healthcare information-assistance domain adapter.
- More advanced multi-agent coordination.

## 17. Acceptance Criteria

The integrated MVP is accepted when:

1. A seeded supplier or inventory event can create a task.
2. The workspace displays the task's objective and triggering event.
3. Inventory calculations can be reproduced independently from backend data.
4. The system identifies affected orders and explains the risk.
5. The agent creates a visible structured plan.
6. The human can interrupt active work at a safe checkpoint.
7. The backend records the changed instruction or constraint.
8. Stale steps cannot continue without revalidation.
9. The system generates a revised plan and preserves the previous version.
10. Recommendations link to supporting records or calculations.
11. A purchase-order proposal remains pending until a valid human decision.
12. The MVP does not send a real purchase order.
13. The task timeline records agent activity and human decisions.
14. The same scenario can be run in baseline and OVERRIDE conditions.
15. Results and failure cases can be shown to evaluators.

## 18. Evaluation Plan

### 18.1 Evaluation objective

The evaluation must determine whether OVERRIDE improves the quality of human-agent collaboration compared with a conventional prompt-and-wait interaction.

A successful inventory result alone does not prove that PS3 has been solved. The evaluation must measure human control, intervention quality, understanding and task outcomes.

### 18.2 Conditions

**Condition A — Conventional prompt-and-wait baseline**

The participant submits a task, receives an agent response or proposed result, and uses further prompts to ask for changes. The workflow does not include OVERRIDE's persistent shared plan, runtime interruption controls or structured intervention state.

**Condition B — OVERRIDE**

The participant uses the shared workspace, visible structured plan, progress monitoring, runtime interruption, redirect, evidence and approval mechanisms.

Document the exact baseline implementation. Do not deliberately weaken the baseline to make OVERRIDE look better.

### 18.3 Experimental fairness

- Use the same initial inventory dataset.
- Use the same task objectives.
- Keep available domain tools comparable.
- Use the same model where practical.
- Document any differences in model, tools or execution conditions.
- Give participants consistent instructions.
- Counterbalance task or condition order where practical to reduce learning effects.
- Use a pre-defined scoring rubric.
- Record failed as well as successful runs.

If the sample is small, report descriptive results and treat them as pilot evidence. Do not claim statistical significance without an appropriate analysis.

### 18.4 Suggested tasks

1. Identify orders affected by a supplier delay.
2. Explain why a specific order is at risk.
3. Resolve an allocation task with competing priorities.
4. Change a priority while the agent is executing.
5. Detect and respond to incomplete or conflicting inventory information.
6. Review and decide on a simulated purchase-order proposal.

### 18.5 Metrics and definitions

| Metric | Operational definition |
|---|---|
| Task completion rate | Proportion of tasks reaching the predefined correct terminal outcome |
| Task correctness | Number of required facts, calculations and decisions that match the reference answer |
| Task completion time | Time from task start to correct terminal outcome |
| Agent action errors | Incorrect, unsupported, duplicate, stale or policy-violating actions |
| Intervention success | Whether the system correctly incorporates a human change before affected work continues |
| Recovery time | Time from intervention to a valid revised plan |
| Human intervention effort | Number and type of user actions, clarification turns and time spent steering |
| Perceived control | Participant assessment of whether they understood and could change or stop the agent's work |
| User understanding | Participant ability to explain the agent's current objective, status and main recommendation |
| Calibrated trust / reliance | Whether participants appropriately accept, verify or reject recommendations in light of their correctness and evidence |

Do not assume that fewer interventions are always better. A necessary clarification can prevent an incorrect action. Classify interventions as necessary, corrective, avoidable or ineffective where the data permits.

Do not treat higher reported trust as automatically positive. Appropriate trust means reliance is aligned with demonstrated system capability.

### 18.6 Data collection

Collect:
- Task start and finish timestamps.
- Task and step status transitions.
- Plan versions.
- Model-generated proposals.
- Tool calls and results.
- Human interventions.
- Approval decisions.
- Calculation correctness.
- Errors and blocked states.
- Post-task user feedback.

Use a consistent short questionnaire for perceived control, understanding, effort and trust. Prefer established instruments where the team's methodology and time permit. Clearly label custom questions as custom questions.

### 18.7 Reporting

The final report should state:
- Number of participants.
- Number of task runs.
- Participant recruitment and relevant experience.
- Task descriptions.
- Baseline implementation.
- Experimental procedure.
- Exact metrics and scoring rules.
- Summary statistics.
- Failures and edge cases.
- Limitations and possible confounders.
- Whether observed differences are descriptive or statistically supported.

Do not fabricate percentages, participant counts or results.

## 19. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| OVERRIDE becomes a chatbot plus inventory dashboard | Make task state, live plan control and intervention the primary experience |
| PS2 consumes all development time | Keep inventory as a small domain adapter with one strong scenario |
| LLM invents inventory facts | Use deterministic domain services as source of truth |
| Controls are only visual | Test backend state transitions for every control |
| Agent ignores human changes | Version plans and invalidate stale dependent steps |
| Approval can be bypassed | Enforce approval in the backend |
| Agent appears confident despite missing data | Show uncertainty and ask targeted questions |
| Novelty is overstated | Compare honestly with existing systems and define a measurable project contribution |
| Evaluation is weak | Predefine baseline, tasks, metrics and reporting |
| Integration is delayed | Agree on API contracts and build with mock data in parallel |

## 20. Definition of Success

OVERRIDE succeeds as a RESURRECT project when it demonstrates a working human-agent collaboration model in which:

- The agent's multi-step work is visible.
- The human can meaningfully intervene during execution.
- The backend respects human instructions and permissions.
- The task context and plan remain coherent after intervention.
- Inventory recommendations are grounded in deterministic records and calculations.
- Consequential proposals require human authorisation.
- The team produces a transparent comparison against conventional prompt-and-wait interaction.

The goal is not maximum autonomy. The goal is useful autonomy under meaningful human control.

## 21. Research References

The following sources informed the product direction. They are references to study, not systems to reproduce.

1. Yang and Weng, **ResearStudio: A Human-Intervenable Framework for Building Controllable Deep-Research Agents**, EMNLP 2025 System Demonstrations.  
   https://aclanthology.org/2025.emnlp-demos.69/

2. Mozannar et al., **Magentic-UI: Towards Human-in-the-loop Agentic Systems**, 2025.  
   https://arxiv.org/abs/2507.22358

3. **OpenAgents Documentation — Overview**, current documentation.  
   https://openagents.org/docs/en/getting-started/overview

4. **OpenHands — Agent Server and SDK Architecture**.  
   https://github.com/OpenHands/OpenHands

5. **HumanLayer Documentation**.  
   https://docs.humanlayer.com/

6. Nguyen et al., **On Controllability in Agentic AI: A Survey**, Minds and Machines, 2026.  
   https://doi.org/10.1007/s11023-026-09783-y

7. Microsoft Research, **Magentic-UI: An Experimental Human-Centered Web Agent**.  
   https://www.microsoft.com/en-us/research/blog/magentic-ui-an-experimental-human-centered-web-agent/
