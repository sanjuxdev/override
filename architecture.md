# OVERRIDE — System Architecture

**Architecture principle:** One collaboration engine, one initial domain adapter.  
**Core:** PS3 — Human-Agent Interaction  
**Supporting domain:** PS2 — Inventory Intelligence  
**Architecture style:** Modular monolith with explicit internal service boundaries  
**Version:** 1.0

---

## 1. Architectural Overview

OVERRIDE is divided into two major functional systems:

### A. PS3 Collaboration Engine

Responsible for how humans and AI agents work together.

It owns:
- Task lifecycle.
- Shared task context.
- Structured plans and plan versions.
- Agent orchestration.
- Runtime execution control.
- Human interventions.
- Autonomy and permission policies.
- Approval workflows.
- Evidence presentation.
- Audit history.

### B. PS2 Inventory Domain Adapter

Responsible for inventory-specific information and operations.

It owns:
- Inventory records.
- Customer orders.
- Supplier delivery events.
- Inventory calculations.
- Order-risk rules.
- Allocation simulations.
- Purchase-order proposals.

The PS3 engine must consume PS2 through defined service interfaces. It should not directly query inventory database tables or embed inventory formulas inside agent prompts.

The LLM is used for language interpretation, candidate planning and explanation. It is not the database, calculation engine or permission authority.

## 2. System Context

```mermaid
flowchart TB
    HUMAN["Inventory Planner / Operations Manager"]
    UI["OVERRIDE Workspace"]
    API["Application API"]
    CORE["PS3 Collaboration Engine"]
    LLM["LLM Provider Adapter"]
    DOMAIN["PS2 Inventory Domain Adapter"]
    DB[("Relational Database")]
    AUDIT["Audit and Task Events"]

    HUMAN <--> UI
    UI <--> API
    API <--> CORE
    CORE <--> LLM
    CORE <--> DOMAIN
    DOMAIN <--> DB
    CORE <--> DB
    CORE --> AUDIT
    DOMAIN --> AUDIT
    API --> AUDIT
```

## 3. Architectural Principles

### 3.1 Keep PS3 independent of PS2

The collaboration engine must not contain inventory-specific rules such as stock availability, supplier lead time or customer-order priority.

It should work with generic concepts:
- Task.
- Plan.
- Plan step.
- Evidence reference.
- Tool request.
- Tool result.
- Human intervention.
- Approval request.
- Policy decision.

The inventory adapter translates these concepts into its own domain operations.

### 3.2 Use a modular monolith for the MVP

Use one backend application with clearly separated modules.

Do not split the system into microservices during the initial implementation. The team is small, the demonstration scope is limited, and independent deployment would add unnecessary integration and operational work.

Keep internal modules replaceable so that a service can be extracted later if there is a measured reason.

### 3.3 Separate model reasoning from deterministic execution

Use the LLM for:
- Interpreting natural-language requests.
- Producing candidate plans.
- Identifying possible ambiguity.
- Drafting clarification questions.
- Summarising verified tool results.
- Explaining recommendations and trade-offs.

Use deterministic services for:
- Inventory calculations.
- Order-risk rules.
- Allocation validation.
- Date and quantity calculations.
- Permission checks.
- Approval enforcement.
- Task-state transitions.

### 3.4 Make execution state authoritative

The backend database and execution coordinator are the source of truth for task state.

The frontend must render state received from the backend. A local UI state change must not be treated as a successful pause, approval or cancellation until the server confirms it.

### 3.5 Design for interruption

The execution coordinator must check for pause, cancellation and intervention requests at defined safe checkpoints.

A human interruption cannot necessarily undo an external action that has already started or completed. The MVP avoids this problem by using read-only operations, calculations and simulated proposals.

## 4. Logical Architecture

```mermaid
flowchart TB
    subgraph FRONTEND["Frontend — Member 3"]
        WORKSPACE["Collaboration Workspace"]
        TASKUI["Task and Plan Views"]
        CONTROLS["Intervention Controls"]
        EVIDENCEUI["Evidence and Approval Views"]
        TIMELINE["Activity Timeline"]
    end

    subgraph API["Application API"]
        ROUTES["REST Endpoints"]
        STREAM["SSE Updates"]
        AUTH["Actor and Request Validation"]
    end

    subgraph PS3["PS3 Collaboration Engine — Member 1"]
        TASK["Task Manager"]
        STATE["Shared Task State"]
        PLAN["Plan Manager"]
        EXEC["Execution Coordinator"]
        INTERVENE["Intervention Manager"]
        POLICY["Autonomy and Policy Engine"]
        APPROVE["Approval Service"]
        EXPLAIN["Evidence and Explanation Service"]
        AUDIT["Audit Service"]
    end

    subgraph AI["LLM Adapter"]
        MODEL["Provider-Neutral Model Interface"]
        VALIDATE["Structured Output Validation"]
    end

    subgraph PS2["PS2 Inventory Adapter — Member 2"]
        EVENT["Supplier Event Service"]
        INVENTORY["Inventory Position Service"]
        ORDERS["Order and Risk Service"]
        ALLOCATION["Allocation Simulation"]
        PROPOSALS["Purchase-Order Proposal Service"]
    end

    DB[("Relational Database")]

    FRONTEND --> API
    API --> PS3
    EXEC <--> AI
    EXEC <--> PS2
    PS3 <--> DB
    PS2 <--> DB
    PS3 --> STREAM
```

## 5. Module Responsibilities

### 5.1 Frontend

The frontend is responsible for:
- Rendering the task workspace.
- Displaying plans and step statuses.
- Collecting human instructions and interventions.
- Showing evidence.
- Displaying approval requests.
- Presenting the activity timeline.
- Subscribing to backend updates.

It does not:
- Calculate authoritative inventory availability.
- Decide whether a user can approve an action.
- Directly execute domain actions.
- Assume that a button click means a backend transition succeeded.

### 5.2 Application API

Responsibilities:
- Validate incoming request schemas.
- Identify the actor.
- Check access to the task.
- Route requests to the appropriate service.
- Return confirmed task and plan state.
- Stream relevant state changes.
- Handle validation and permission errors consistently.

### 5.3 Task Manager

Responsibilities:
- Create and retrieve tasks.
- Set initial context and objective.
- Manage lifecycle transitions.
- Track current plan version.
- Coordinate task start, pause, resume and cancellation.
- Persist checkpoints.

### 5.4 Shared Task State

Stores the current state needed to continue a task:
- Objective.
- Initial request.
- Relevant domain identifiers.
- Human constraints.
- Current plan version.
- Current execution step.
- Task status.
- Pending questions.
- Pending approvals.
- Last safe checkpoint.

The conversation transcript is not the sole representation of task state.

### 5.5 Plan Manager

Stores structured plans and their versions.

Each plan step should have:
- `step_id`
- `title`
- `purpose`
- `status`
- `action_type`
- `input_schema`
- `dependencies`
- `evidence_refs`
- `risk_class`
- `approval_requirement`
- `result_summary`
- `created_at`
- `updated_at`

Plan steps must use typed inputs and outputs. Do not execute arbitrary natural-language instructions directly as tool arguments.

The plan manager must:
- Create plan versions.
- Validate dependencies.
- Mark affected steps stale when constraints change.
- Preserve old versions.
- Produce a concise plan diff.

### 5.6 Execution Coordinator

The execution coordinator controls the actual sequence of permitted steps.

Recommended execution sequence:

1. Load the task and current plan.
2. Confirm the task is eligible to run.
3. Check for pending pause or cancellation requests.
4. Select the next ready step.
5. Validate dependencies and current constraints.
6. Request a policy decision.
7. Validate the tool input.
8. Invoke the permitted domain service.
9. Store the result and evidence references.
10. Update task and plan state.
11. Publish a task event.
12. Check for new interventions before selecting the next step.

The coordinator must not rely on the frontend to enforce execution order or safety.

### 5.7 Intervention Manager

Accepts human commands such as:
- Pause.
- Resume.
- Cancel.
- Redirect.
- Change a task constraint.
- Edit or reject an eligible plan step.
- Ask for an explanation.

For a material intervention:

1. Authenticate and authorise the actor.
2. Record the requested intervention.
3. Update task constraints or the selected plan step.
4. Increment the task or plan version.
5. Signal the execution coordinator.
6. Prevent affected stale steps from starting.
7. Recalculate affected domain results.
8. Create a new plan revision.
9. Publish a plan-change event.

A human intervention must not be silently appended to the chat transcript while execution continues with old assumptions.

### 5.8 Autonomy and Policy Engine

The policy engine evaluates:
- Action type.
- Action consequence.
- Actor permissions.
- Task state.
- Data sufficiency.
- Approval requirements.
- Relevant constraints.

Example initial policy:

| Action | Policy |
|---|---|
| Read inventory | Allow |
| Read customer orders | Allow |
| Calculate availability | Allow |
| Identify order risk | Allow |
| Generate a recovery proposal | Allow as proposal |
| Resolve unclear business priority | Request human input |
| Prepare purchase-order proposal | Allow as draft |
| Create real purchase order | Block in MVP |
| Send supplier communication | Block in MVP |

The LLM may suggest a tool call, but the policy engine decides whether it is permitted.

If policy evaluation fails or cannot determine the permission state, the system must not execute the consequential action.

### 5.9 Approval Service

Responsibilities:
- Create approval requests.
- Store the proposed action and its impact.
- Identify the authorised reviewer.
- Accept approve, reject or request-changes decisions.
- Validate the actor.
- Enforce one final decision per approval request.
- Record the decision and timestamp.
- Return the confirmed decision to the execution coordinator.

The MVP records simulated purchase-order approval only.

### 5.10 Evidence and Explanation Service

Collects and formats:
- Source inventory records.
- Supplier delivery records.
- Customer-order records.
- Calculation results.
- Rule identifiers.
- Plan-step outcomes.
- Assumptions.
- Missing or conflicting information.

The explanation service should produce concise, user-facing rationale that can be checked against evidence.

It must not expose hidden chain-of-thought. A user needs evidence, calculations, decisions and a clear explanation of the outcome—not private internal model reasoning.

## 6. LLM Integration

Use a provider-neutral interface so the application does not depend on one model provider.

Suggested operations:

```python
class AgentModel:
    async def interpret_task(self, request, context):
        ...

    async def generate_plan(self, task_context):
        ...

    async def interpret_intervention(self, intervention, task_context):
        ...

    async def explain_result(self, verified_results):
        ...

    async def generate_clarification(self, missing_information):
        ...
```

The exact interface can change during implementation, but the LLM boundary must remain explicit.

### LLM output requirements

- Require structured output where the system expects structured data.
- Validate output with Pydantic schemas.
- Reject unknown tool names.
- Reject invalid parameters.
- Check referenced task and plan identifiers.
- Treat model output as untrusted input.
- Record model and prompt version where practical.
- Handle malformed or unavailable model responses.
- Limit tool iterations and retries.

### LLM must never

- Directly query or modify database tables.
- Calculate authoritative stock availability.
- Decide its own permissions.
- Approve its own high-impact action.
- Execute arbitrary SQL or shell commands.
- Invent tool results.
- Claim a successful operation without a confirmed result.

## 7. PS2 Inventory Domain Adapter

### 7.1 Inventory Position Service

Responsible for retrieving item balances and calculating availability.

Example response:

```json
{
  "sku": "SKU-001",
  "location_id": "LOC-01",
  "on_hand": 500,
  "allocated": 200,
  "reserved_not_in_allocated": 0,
  "incoming": 100,
  "available_now": 300,
  "calculation_version": "inventory-position-v1",
  "evidence_refs": [
    "inventory-balance-001",
    "allocation-summary-001"
  ]
}
```

These values are illustrative schema examples, not real inventory data.

### 7.2 Supplier Event Service

Responsible for:
- Storing supplier delivery events.
- Recording expected and revised arrival dates.
- Linking events to delivery records.
- Publishing a domain event when a delivery delay is recorded.

Example event:

```json
{
  "event_type": "supplier_delivery_delayed",
  "event_id": "EVT-001",
  "supplier_id": "SUP-001",
  "delivery_id": "DEL-001",
  "previous_expected_date": "2026-12-04",
  "revised_expected_date": "2026-12-09",
  "source": "seeded_scenario"
}
```

### 7.3 Order and Risk Service

Responsible for:
- Retrieving customer orders.
- Checking requested quantities.
- Checking allocations.
- Evaluating delivery-date exposure.
- Returning explicit reasons for risk classification.

Risk outputs should include:
- Order ID.
- Affected SKU.
- Required quantity.
- Relevant available quantity.
- Requested delivery date.
- Expected supply date if known.
- Risk classification.
- Rule identifier.
- Evidence references.

### 7.4 Allocation Simulation Service

Responsible for:
- Applying documented allocation rules.
- Simulating alternative allocations.
- Respecting protected-order constraints.
- Comparing effects on affected orders.
- Returning calculation details and trade-offs.

It must never silently override a human-provided priority constraint.

### 7.5 Purchase-Order Proposal Service

Responsible for:
- Preparing a proposal.
- Recording supplier, items, quantities and expected costs if present in the dataset.
- Showing the reason for the proposal.
- Linking supporting evidence.
- Returning a pending proposal.

The MVP must not transmit the purchase order to a supplier or create a real external procurement commitment.

## 8. Runtime Workflows

### 8.1 Supplier event initiates a task

```mermaid
sequenceDiagram
    participant S as Supplier Event Service
    participant T as Task Manager
    participant E as Execution Coordinator
    participant I as Inventory Adapter
    participant P as Policy Engine
    participant U as Workspace

    S->>T: Supplier delivery delay event
    T->>T: Create persistent task
    T->>E: Start task
    E->>I: Retrieve stock and affected orders
    I-->>E: Structured facts and calculations
    E->>P: Check next action
    P-->>E: Read-only investigation permitted
    E->>E: Generate structured recovery plan
    E-->>U: Publish task, plan and evidence
```

### 8.2 Human redirects the agent

```mermaid
sequenceDiagram
    participant H as Human
    participant API as Application API
    participant M as Intervention Manager
    participant E as Execution Coordinator
    participant P as Plan Manager
    participant I as Inventory Adapter
    participant U as Workspace

    H->>API: Change order-priority constraint
    API->>M: Submit intervention
    M->>M: Validate actor and task version
    M->>P: Record new plan revision
    M->>E: Signal pause / revalidation
    E->>E: Stop stale dependent steps
    E->>I: Recalculate alternatives
    I-->>E: Updated deterministic results
    E->>P: Save revised plan
    E-->>U: Publish plan diff and explanation
```

### 8.3 Purchase-order approval

```mermaid
sequenceDiagram
    participant E as Execution Coordinator
    participant P as Policy Engine
    participant A as Approval Service
    participant H as Human
    participant DB as Database

    E->>P: Request purchase-order action
    P-->>E: Draft permitted; real execution blocked in MVP
    E->>A: Create approval request
    A->>DB: Save pending proposal
    A-->>H: Present proposal and evidence
    H->>A: Approve / reject / request changes
    A->>P: Validate actor and decision
    P-->>A: Decision permitted
    A->>DB: Record decision
    A-->>E: Return confirmed decision
    Note over E: No real purchase order is sent
```

## 9. Task State and Execution Semantics

### Task states

- `queued`
- `planning`
- `running`
- `waiting_for_input`
- `awaiting_approval`
- `paused`
- `blocked`
- `completed`
- `failed`
- `cancelled`

### Plan-step states

- `proposed`
- `ready`
- `running`
- `awaiting_input`
- `awaiting_approval`
- `blocked`
- `completed`
- `rejected`
- `failed`
- `cancelled`
- `stale`

### Important transition rules

- A completed step cannot return to ready just because the user redirects a later step.
- If an intervention changes an input to a dependent step, that dependent step becomes stale.
- A stale step cannot execute until it has been revalidated or replaced.
- A task cannot move from awaiting approval to continued execution until a valid decision is recorded.
- A failed step must retain its failure result and may only retry under a bounded retry policy.
- A cancelled task must not start new steps.
- A pause request must stop new steps at the next safe checkpoint.
- A completed external side effect cannot be undone by changing a task state to cancelled.

## 10. Interruption and Concurrency

A user can submit an intervention while a tool operation is in progress.

The system must:
1. Persist the intervention request.
2. Mark the task as requiring an interruption.
3. Prevent new dependent steps from starting.
4. Wait for the current operation to finish or reach a supported cancellation point.
5. Re-check the task and plan versions.
6. Replan affected steps.
7. Resume only when permitted.

Use task and plan version numbers to prevent stale writes.

Recommended fields:
- `task_version`
- `current_plan_version`
- `intervention_version`
- `step_execution_id`

Use optimistic concurrency or equivalent locking for plan updates.

The MVP does not need distributed locks or a complex workflow engine. A database-backed task coordinator is sufficient.

## 11. Data Model

The following is a conceptual model. The implementation can adjust table names and relationships as long as the ownership boundaries and required records are preserved.

### Collaboration tables

**`tasks`**
- `id`
- `title`
- `objective`
- `source_type`
- `source_event_id`
- `status`
- `owner_id`
- `current_plan_version`
- `task_version`
- `created_at`
- `updated_at`

**`task_constraints`**
- `id`
- `task_id`
- `constraint_key`
- `constraint_value`
- `created_by`
- `version`
- `created_at`

**`plans`**
- `id`
- `task_id`
- `version`
- `summary`
- `created_by`
- `created_at`

**`plan_steps`**
- `id`
- `plan_id`
- `step_key`
- `title`
- `purpose`
- `status`
- `action_type`
- `dependencies`
- `input_data`
- `result_summary`
- `created_at`
- `updated_at`

**`task_events`**
- `id`
- `task_id`
- `event_type`
- `actor_type`
- `actor_id`
- `event_data`
- `created_at`

**`interventions`**
- `id`
- `task_id`
- `actor_id`
- `intervention_type`
- `payload`
- `based_on_task_version`
- `created_at`

**`approval_requests`**
- `id`
- `task_id`
- `action_type`
- `proposal_data`
- `status`
- `required_role`
- `created_at`

**`approval_decisions`**
- `id`
- `approval_request_id`
- `actor_id`
- `decision`
- `reason`
- `created_at`

**`evidence_records`**
- `id`
- `task_id`
- `source_type`
- `source_id`
- `description`
- `data_snapshot`
- `created_at`

### Inventory tables

- `inventory_items`
- `inventory_locations`
- `inventory_balances`
- `suppliers`
- `supplier_deliveries`
- `supplier_events`
- `customer_orders`
- `order_lines`
- `allocations`
- `allocation_rules`
- `purchase_order_proposals`

Use foreign keys and constraints where practical. Do not place large, unstructured model transcripts in domain tables.

## 12. API Contract

The API should be designed around persistent resources rather than temporary UI actions.

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/tasks` | Create a task |
| `GET` | `/api/tasks` | List tasks |
| `GET` | `/api/tasks/{task_id}` | Get task state |
| `POST` | `/api/tasks/{task_id}/start` | Start execution |
| `POST` | `/api/tasks/{task_id}/pause` | Request pause |
| `POST` | `/api/tasks/{task_id}/resume` | Resume task |
| `POST` | `/api/tasks/{task_id}/cancel` | Cancel task |
| `POST` | `/api/tasks/{task_id}/interventions` | Submit redirect or constraint change |
| `GET` | `/api/tasks/{task_id}/plans` | List plan versions |
| `GET` | `/api/tasks/{task_id}/plans/{version}` | Get plan version |
| `PATCH` | `/api/tasks/{task_id}/plans/{version}/steps/{step_id}` | Edit an eligible plan step |
| `GET` | `/api/tasks/{task_id}/events` | Read task timeline |
| `GET` | `/api/tasks/{task_id}/stream` | Subscribe to live updates |
| `POST` | `/api/approvals/{approval_id}/decision` | Approve, reject or request changes |
| `GET` | `/api/inventory/position` | Read inventory position |
| `GET` | `/api/orders/at-risk` | Read at-risk orders |
| `POST` | `/api/scenarios/{scenario_id}/run` | Run a seeded scenario |

### Example intervention request

```json
{
  "intervention_type": "change_constraint",
  "message": "Do not reallocate stock from the protected customer order.",
  "constraints": {
    "protected_order_ids": ["ORD-001"]
  },
  "based_on_task_version": 4
}
```

The example identifier and instruction are illustrative.

### Example task event

```json
{
  "event_id": "TE-001",
  "task_id": "TASK-001",
  "event_type": "plan_revised",
  "task_version": 5,
  "plan_version": 3,
  "summary": "Allocation alternatives recalculated after a priority change.",
  "created_at": "2026-11-27T10:30:00Z"
}
```

All API timestamps should use a documented timezone convention. Store timestamps in UTC and display them in the user's local timezone.

## 13. Live Updates

Use Server-Sent Events (SSE) initially.

SSE is sufficient for server-to-client task updates because the browser needs to receive:
- Task status changes.
- Step status changes.
- New plan versions.
- Tool results.
- Approval requests.
- Intervention acknowledgements.
- Completion and failure events.

Use normal REST requests for user actions.

Do not introduce WebSockets unless there is a concrete bidirectional streaming requirement.

The client must recover from a lost stream by fetching the current authoritative task state.

## 14. Security and Reliability

### Backend enforcement
- Validate every actor and request.
- Check task access.
- Check approval authority.
- Validate tool arguments.
- Enforce the action policy.
- Reject stale or duplicate decisions.

### Untrusted inputs
Treat these as untrusted:
- Natural-language user instructions.
- Supplier notes.
- Imported documents.
- Model-generated structured output.
- Free-text fields in inventory records.

Do not allow content in a supplier note or other data record to override system policy or tool permissions.

### Idempotency
Use idempotency keys or equivalent protections for:
- Task creation triggered by repeated events.
- Approval decisions.
- Proposal creation.
- Any operation that might otherwise be duplicated after a retry.

### Failure handling
- Use bounded retries.
- Store errors in the task timeline.
- Distinguish a failed tool call from a failed task.
- Preserve partial results.
- Require revalidation before retrying a consequential operation.

### Audit
Record:
- Actor.
- Event type.
- Relevant task and plan version.
- Tool name.
- Validated arguments or safe summary.
- Tool result reference.
- Approval decision.
- Timestamp.

Avoid recording secrets or unnecessary sensitive information.

## 15. Recommended Technology Stack

This is a practical recommendation, not an organiser requirement.

| Layer | Technology |
|---|---|
| Frontend | React + TypeScript + Vite |
| Styling | Tailwind CSS and a consistent component system |
| Backend | Python + FastAPI |
| Validation | Pydantic |
| Database | PostgreSQL; SQLite is acceptable for an early local prototype |
| Live updates | Server-Sent Events |
| Agent orchestration | Explicit Python task coordinator and state machine |
| LLM | Provider-neutral adapter |
| Backend tests | Pytest |
| Frontend tests | Vitest and appropriate component-testing tools |
| Packaging | Docker Compose if useful for reproducibility |

Do not select a framework only because it is popular. Keep the implementation understandable to all team members.

## 16. Repository Structure

```text
override/
├── README.md
├── docs/
│   ├── prd.md
│   ├── architecture.md
│   ├── rules.md
│   └── design.md
├── frontend/
│   └── src/
│       ├── app/
│       ├── components/
│       ├── features/
│       │   ├── workspace/
│       │   ├── tasks/
│       │   ├── plans/
│       │   ├── interventions/
│       │   ├── evidence/
│       │   ├── approvals/
│       │   ├── inventory/
│       │   └── evaluation/
│       ├── hooks/
│       ├── services/
│       └── types/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── collaboration/
│   │   ├── orchestration/
│   │   ├── plans/
│   │   ├── policies/
│   │   ├── llm/
│   │   ├── inventory/
│   │   ├── approvals/
│   │   ├── evidence/
│   │   ├── audit/
│   │   ├── db/
│   │   └── schemas/
│   └── tests/
├── data/
│   └── seed/
├── scripts/
└── docker-compose.yml
```

## 17. Implementation Sequence

### Phase 1 — Contracts and domain scenario
- Confirm official PS2 and PS3 requirement wording.
- Define one supplier-delay scenario.
- Define expected calculations and order-risk results.
- Agree on task, plan, event and tool schemas.
- Agree on API payloads.

### Phase 2 — Foundations
- Create the database.
- Add seeded inventory, supplier and order records.
- Implement deterministic inventory services.
- Implement task and plan persistence.
- Create frontend mock data and workspace shell.

### Phase 3 — Collaboration engine
- Implement task lifecycle.
- Implement plan generation and storage.
- Implement the execution coordinator.
- Add task event history.
- Add SSE updates.

### Phase 4 — Human control
- Implement pause and resume.
- Implement interruption and redirect.
- Implement plan versioning.
- Implement stale-step invalidation.
- Test backend control semantics before UI polish.

### Phase 5 — Domain integration
- Connect inventory services to the execution coordinator.
- Implement risk analysis.
- Implement allocation simulation.
- Implement purchase-order proposals.

### Phase 6 — Policy and evidence
- Implement autonomy rules.
- Implement approval enforcement.
- Attach evidence to results.
- Handle uncertainty and missing information.

### Phase 7 — Evaluation
- Implement baseline mode.
- Define repeatable tasks and scoring.
- Run tests in both conditions.
- Record failures and outcomes.
- Prepare the final demonstration.

## 18. Architecture Acceptance Tests

The architecture is considered implemented when:

- A domain event can create a persistent collaboration task.
- The task's plan and state survive a browser refresh.
- A pause request prevents new steps from starting after the next safe checkpoint.
- A redirect is persisted and changes task constraints.
- Stale steps cannot execute without revalidation.
- Every plan revision is inspectable.
- Inventory calculations pass independent unit tests.
- The LLM cannot directly execute an unapproved action.
- The purchase-order proposal remains pending until a valid human decision.
- Duplicate approval requests cannot create duplicate decisions.
- Every intervention and approval appears in the timeline.
- A disconnected frontend can recover by fetching authoritative backend state.

## 19. Architectural Research References

1. OpenHands architecture and SDK boundaries:  
   https://github.com/OpenHands/OpenHands

2. OpenAgents architecture and workspace concepts:  
   https://openagents.org/docs/en/getting-started/overview

3. ResearStudio collaborative-workshop and plan-as-document approach:  
   https://aclanthology.org/2025.emnlp-demos.69/

4. Magentic-UI human-agent interaction mechanisms:  
   https://arxiv.org/abs/2507.22358

5. HumanLayer documentation:  
   https://docs.humanlayer.com/

6. Nguyen et al., *On Controllability in Agentic AI: A Survey*:  
   https://doi.org/10.1007/s11023-026-09783-y
