# OVERRIDE — Engineering Rules and Development Standards

**Project:** OVERRIDE  
**Core:** PS3 — Human-Agent Interaction  
**Supporting domain:** PS2 — Inventory Intelligence  
**Document purpose:** Define what the team must use, what it must avoid and how implementation decisions should be made.  
**Version:** 1.0

---

# PART A — PROJECT RULES

## 1. The Most Important Rule

**PS3 is the product. PS2 is the first demonstration domain.**

The team is not building a complete inventory application and attaching an AI chatbot.

The team is building a human-agent collaboration platform and using inventory intelligence to demonstrate how the collaboration works.

Every major feature must fit at least one of these purposes:

1. Improve human-agent interaction.
2. Make agent execution more transparent.
3. Give humans meaningful runtime control.
4. Improve uncertainty handling and evidence.
5. Enforce bounded autonomy and human approval.
6. Supply necessary inventory-domain information.
7. Support controlled evaluation.

If a feature does not serve one of these purposes, it is not an MVP priority.

## 2. Project Identity Rules

### Always preserve

- The PS3 collaboration engine must be domain-independent where reasonably practical.
- PS2 must remain a separate domain adapter.
- The agent and human share persistent task state.
- The user can see what the agent plans to do and what it actually did.
- Human interventions must affect backend execution.
- Important recommendations must have supporting evidence.
- Consequential actions must follow explicit approval policies.
- The system must preserve history and explain changes.
- The team must evaluate the interaction model, not just the inventory result.

### Never allow

- The inventory dashboard to become the entire product.
- Chat to become the only human-agent interaction mechanism.
- Human oversight to be limited to a final approve/reject screen.
- A human-control button to be only a frontend animation.
- The LLM to become the source of truth for operational data.
- The system to continue executing a stale plan after a human changes its constraints.
- The project documentation to claim capabilities that the implementation does not have.

---

# PART B — WHAT TO USE

## 3. Product and Interaction Model

### Use a persistent collaboration workspace

A task must have a persistent identity and stored state.

The user should be able to leave the workspace, return later and understand:
- What the task is.
- Why it was started.
- What the agent has completed.
- What is happening now.
- What is pending.
- Which decisions have been made.
- What still needs human input.

### Use structured plans

Represent a plan as structured data, not only a paragraph in chat.

Each plan step should contain:
- Step identifier.
- Title.
- Purpose.
- Status.
- Action type.
- Dependencies.
- Input information.
- Evidence references.
- Approval requirement.
- Result summary.

Allow eligible steps to be edited, rejected or replaced.

### Use explicit execution states

Task states and plan-step states must be stored and validated.

Do not infer task status from the latest chat message.

### Use mixed-initiative interaction

Both human and agent should be able to initiate useful interaction.

The agent may:
- Start a task when a configured inventory event occurs.
- Ask a clarification question.
- Report an important change.
- Request a decision.
- Identify a blocked action.

The human may:
- Submit a task.
- Change the objective.
- Interrupt execution.
- Change constraints.
- Take control.
- Approve or reject a proposal.

The agent should not interrupt the human for information that is already available and reliable.

### Use visible but useful activity

Show:
- The current action.
- The reason for the action.
- The source of important information.
- The result.
- The next planned step.
- Any failure or blocked condition.

Do not stream meaningless status messages merely to make the interface look active.

## 4. Human-Control Rules

The following controls must be implemented as real backend operations.

| Control | Required backend behaviour |
|---|---|
| Pause | Stop starting new steps at the next safe checkpoint |
| Resume | Continue from the latest valid checkpoint |
| Interrupt | Signal the execution coordinator to stop or yield control |
| Redirect | Persist the human's updated instruction and re-evaluate the plan |
| Change constraint | Update shared task state and invalidate affected steps |
| Edit step | Validate the edit and create a plan revision |
| Reject step | Mark the step rejected and prevent execution |
| Cancel | Prevent new steps from starting and record cancellation |
| Approve | Validate actor and policy before recording approval |
| Reject approval | Record rejection and prevent the proposed action |

### Important distinction

Pause is not rollback.

If an operation has already completed, a pause or cancellation cannot automatically undo it. The MVP should therefore avoid real external side effects.

A control is not complete until:
1. The API accepts or rejects the request.
2. The backend updates the task state.
3. The execution coordinator respects the new state.
4. The result is visible to the user.
5. An audit event is recorded.

## 5. Agent Behaviour Rules

### Use bounded autonomy

The agent may perform only actions allowed by the current policy.

| Category | Examples | Default handling |
|---|---|---|
| Read-only | Read inventory and order records | Autonomous |
| Deterministic analysis | Calculate availability and order exposure | Autonomous |
| Reversible proposal | Generate a recovery plan | Autonomous proposal |
| Ambiguous business choice | Resolve competing priorities | Ask human |
| Sensitive decision | Change protected allocations | Explicit instruction or approval |
| Consequential external action | Issue purchase order or send supplier communication | Disabled in MVP |

The policy engine must evaluate the action before execution.

### Use clarification when it matters

Ask the human when:
- The task objective is ambiguous.
- Required information is missing.
- Two constraints conflict.
- The user's instruction changes a business priority.
- An important assumption cannot be verified.

Do not ask questions that can be answered safely from existing structured records.

### Use bounded retries

- Retry transient failures only.
- Set a maximum retry count.
- Preserve the original error.
- Do not repeatedly retry an invalid input.
- Do not retry a consequential action without checking whether it already occurred.
- Escalate to a human when the failure cannot be resolved safely.

### Use safe handoffs

When the agent needs a human decision:
1. Stop the affected step.
2. Save the current task state.
3. Explain the decision required.
4. Show relevant evidence.
5. Record the human's decision.
6. Resume only after validating the resulting state.

## 6. LLM Rules

### Use the LLM for

- Natural-language task interpretation.
- Clarification-question generation.
- Candidate plan generation.
- Interpreting human redirects into structured constraints.
- Summarising verified inventory results.
- Explaining recommendations and alternatives.
- Producing concise user-facing rationale.

### Do not use the LLM for

- Authoritative inventory calculations.
- Database writes.
- Direct access to unrestricted SQL.
- Permission decisions.
- Approval decisions.
- Unrestricted execution of tools.
- Deciding that an action succeeded without a confirmed tool result.
- Inventing missing values.
- Replacing deterministic business rules with unverified natural-language reasoning.

### Validate model output

Every structured model response must be checked before use.

Validate:
- Required fields.
- Data types.
- Allowed enum values.
- Identifier references.
- Numeric bounds.
- Date formats.
- Tool names.
- Tool arguments.
- Task and plan version references.

Reject invalid output and either retry safely or request clarification.

### Keep model output separate from verified facts

A model-generated explanation is not itself evidence.

The system must retain the underlying calculation result or source record that supports a factual claim.

### Do not expose hidden chain-of-thought

Display:
- Concise rationale.
- Evidence references.
- Relevant calculations.
- Chosen constraints.
- Alternatives considered.
- Unresolved uncertainty.
- Execution history.

Do not make private internal model reasoning a product feature.

## 7. Inventory Data Rules

### Use explicit definitions

Before writing inventory calculations, define:
- On-hand stock.
- Allocated stock.
- Reserved stock.
- Incoming quantity.
- Available-now quantity.
- Projected availability.
- Order priority.
- Supplier expected arrival date.
- Requested delivery date / CRD.

### Use one documented formula

An illustrative simplified formula is:

```text
available_now =
    on_hand
    - allocated
    - reserved_not_already_in_allocated
```

An illustrative projected-availability formula is:

```text
projected_available(date) =
    available_now
    + eligible_incoming_by(date)
```

The team must define the business meaning of each field before using the formula. Do not double-count reservations or allocated quantities. Incoming stock must be included only when it is eligible under the chosen rule.

### Use deterministic domain services

Inventory calculations must be implemented as ordinary backend functions with tests.

For the same records and rules, the calculation should return the same result.

### Use traceable risk explanations

An order-risk result should include:
- Order identifier.
- SKU.
- Required quantity.
- Relevant stock availability.
- Supplier delivery timing where applicable.
- Requested date.
- Priority.
- Risk rule.
- Evidence references.

Avoid returning only a generic label such as `HIGH RISK`.

### Use reproducible synthetic data

Every scenario must have:
- A defined starting state.
- Known inventory records.
- Known orders.
- Known supplier events.
- Expected calculation outputs.
- Expected affected orders.
- Expected result after human intervention.

Use synthetic data consistently. Do not combine invented values with live operational data without clearly marking the source.

## 8. Evidence and Uncertainty Rules

Every important recommendation must identify its basis.

Use these classifications:

| Classification | Meaning |
|---|---|
| Verified fact | Directly retrieved from an authorised record or deterministic calculation |
| Model interpretation | An interpretation generated by the LLM from supplied information |
| Assumption | A condition used because it has not been verified |
| Estimate | An approximate value generated using a documented method |
| Unknown | Information that is unavailable |
| Conflict | Two or more sources disagree |

### Required behaviour

- Show the source of a verified fact.
- Show the calculation or rule behind a derived value.
- Label model interpretations.
- Expose assumptions.
- Ask for clarification when unknown information affects the decision.
- Report conflicting values.
- Do not hide uncertainty behind confident wording.
- Do not assign arbitrary confidence percentages.

## 9. Approval and Permission Rules

- The LLM cannot grant itself permission.
- A frontend button cannot grant permission.
- Approval must be checked on the backend.
- The actor must have the required authority.
- The approval request must identify the proposed action.
- The user must see the relevant impact and evidence.
- A final decision must be recorded with actor and timestamp.
- Duplicate approvals must not create duplicate actions.
- Rejected proposals must remain rejected unless a new proposal is created.
- A proposal must not be presented as an executed action.

In the MVP, a purchase-order proposal is simulated. No real supplier communication or procurement action is permitted.

## 10. Task History and Audit Rules

Record:
- Task creation.
- Triggering event.
- Plan creation.
- Plan changes.
- Step transitions.
- Tool requests.
- Tool results.
- Human interventions.
- Approval requests.
- Approval decisions.
- Errors.
- Retries.
- Final task outcome.

Preserve the history of important decisions.

Do not silently overwrite old plan versions.

Do not store unnecessary secrets, private data or full sensitive tool payloads in the audit log.

---

# PART C — WHAT TO AVOID

## 11. Avoid Product-Level Mistakes

Do not:
- Build a generic chatbot with a task dashboard.
- Build a normal inventory dashboard and call it human-agent collaboration.
- Treat final approval as sufficient human oversight.
- Put every capability into one crowded screen.
- Add AI-generated messages that do not represent real execution.
- Add advanced features before the main workflow works.
- Build two or three complete domains in parallel.
- Spend most development time on animations, charts or decorative elements.
- Claim that the product is production-ready.

## 12. Avoid Agent-Level Mistakes

Do not:
- Allow the LLM to execute arbitrary tools.
- Let the model decide whether approval is required.
- Continue executing with stale constraints.
- Hide model or tool errors.
- Convert a failed action into a successful-looking response.
- Retry forever.
- Automatically accept the model's own plan without validation.
- Treat every model response as verified information.
- confuse a plan step with an executed action.
- Display internal reasoning as if it were verified evidence.

## 13. Avoid Inventory-Level Mistakes

Do not:
- Perform authoritative arithmetic in the frontend.
- Ask the LLM to calculate stock availability.
- Mix on-hand, allocated, reserved and incoming quantities without clear definitions.
- Treat missing stock data as zero without an explicit rule.
- Double-count incoming or reserved quantities.
- Ignore location-specific inventory.
- Infer supplier certainty from an unverified date.
- Change order priorities without preserving the original rule.
- Recommend a purchase quantity without showing the demand and availability basis.

## 14. Avoid Architecture Overengineering

Do not introduce these by default:

- Microservices.
- Kubernetes.
- Kafka.
- Redis.
- Vector databases.
- Complex multi-agent frameworks.
- Distributed workflow engines.
- Multiple model providers.
- Unnecessary agent-memory infrastructure.

Introduce a component only when a real implementation requirement or measured limitation justifies it.

The initial modular monolith, relational database, task coordinator and SSE updates should be sufficient for the MVP.

## 15. Avoid Weak Evaluation

Do not:
- Compare different tasks between the baseline and OVERRIDE conditions.
- Give one condition better source data.
- Hide failures.
- Report improvement percentages before testing.
- Report a participant count that was not actually tested.
- Claim that fewer interventions automatically means better performance.
- Treat higher trust ratings as proof of better calibration.
- Confuse task completion with task correctness.
- Claim statistical significance from descriptive results.
- Change metrics after seeing the results without documenting the change.

---

# PART D — ENGINEERING STANDARDS

## 16. Backend Standards

- Use typed request and response schemas.
- Keep API handlers thin.
- Put business logic in services.
- Keep database access behind clear repository or service boundaries.
- Separate collaboration code from inventory code.
- Use explicit exceptions and error responses.
- Log useful task context without exposing secrets.
- Make task and approval endpoints idempotent where needed.
- Use transactions for related state changes.
- Validate plan dependencies before execution.
- Verify state and permissions before every consequential operation.

## 17. Frontend Standards

- Use TypeScript.
- Keep UI components separate from business logic.
- Use a shared API client.
- Represent task and step states using explicit types.
- Do not invent local state after failed API requests.
- Show loading, success, blocked and error states.
- Confirm destructive actions.
- Keep keyboard navigation functional.
- Display status text as well as colour.
- Avoid repeated polling when a reliable event stream is available.
- Recover from a disconnected stream by fetching current task state.

## 18. API and Contract Standards

- Agree on schemas before parallel development.
- Keep the same field names across frontend and backend.
- Use stable identifiers.
- Use ISO-formatted timestamps.
- Document enum values.
- Reject unknown action types.
- Use explicit error codes or response structures.
- Version material plan changes.
- Communicate breaking API changes before merging.

Do not use unstructured strings where a typed field or enum is practical.

## 19. Git and Collaboration Standards

- Keep `main` stable.
- Use feature branches.
- Make commits that describe one logical change.
- Avoid committing secrets or environment files.
- Review cross-module API changes.
- Resolve conflicts with the owning module's developer.
- Do not merge code that breaks the main scenario.
- Keep the README and documentation aligned with the implemented system.

Suggested branch naming:

```text
feat/collaboration-task-state
feat/inventory-risk-engine
feat/override-workspace
fix/approval-state-validation
test/inventory-calculations
```

## 20. Testing Standards

### Unit tests

Test deterministic functions independently:
- Inventory position.
- Projected availability.
- Order-risk rules.
- Allocation alternatives.
- State transitions.
- Policy decisions.
- Approval validation.

### Integration tests

Test:
- Supplier event to task creation.
- Task execution through inventory services.
- Pause and resume.
- Human intervention and replanning.
- Approval workflow.
- Audit event generation.

### Frontend tests

Test:
- Task-state rendering.
- Plan updates.
- Pause/resume interactions.
- Intervention submission.
- Evidence display.
- Approval request display.
- Error and reconnect handling.

### End-to-end tests

Run the complete supplier-delay scenario from event initiation to final approval decision.

A feature is not finished merely because its screen renders.

## 21. Definition of Done

A feature is considered complete only when:

1. The feature has a clear purpose connected to the PRD.
2. Its data contract is documented.
3. Its backend behaviour is implemented where required.
4. Inputs and outputs are validated.
5. Permission and failure behaviour are defined.
6. It handles interruption or stale state where relevant.
7. Its UI reflects authoritative backend state.
8. It has appropriate tests.
9. Its audit behaviour is defined.
10. It is integrated into the main scenario.
11. Documentation matches the actual implementation.

## 22. Final Decision Rule

When the team disagrees about a technical or product decision, use this priority order:

1. Does it satisfy the PS3 interaction requirements?
2. Does it preserve human authority and backend enforcement?
3. Does it maintain inventory-data correctness?
4. Does it improve evidence and uncertainty handling?
5. Can the three-member team implement and test it reliably?
6. Does it support the evaluation plan?
7. Is the additional complexity justified?

Prefer the simpler implementation that satisfies these requirements and can be demonstrated reliably.
