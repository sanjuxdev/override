# Development Rules

These rules are binding for anyone implementing OVERRIDE, including AI coding agents. Where a rule conflicts with convenience, the rule applies.

Related: [Architecture](ARCHITECTURE.md) · [Agent interaction model](AGENT_INTERACTION_MODEL.md) · [Implementation plan](IMPLEMENTATION_PLAN.md)

## 1. Critical rules

| # | Rule | How it is enforced |
|---|---|---|
| C1 | **The LLM never produces inventory quantities, costs or dates.** | Figures in the UI are rendered from planner and inventory output only. Model prose is displayed as commentary, and the explanation guard replaces any prose containing a figure not in the run's results. |
| C2 | **The LLM never executes a consequential action.** | No tool writes operational data. Only `services/execution.py` does, and only with an approved approval. |
| C3 | **Approval is never bypassed.** | `execute()` takes an approval id, checks `status = 'approved'`, the approver's role, the task revision and the recomputed payload hash inside its transaction. There is no other code path to operational writes. |
| C4 | **Human constraints are never discarded during replanning.** | The planner loads active constraints from the database. The tool `generate_plan_options` has no constraint parameters. |
| C5 | **Interruption is real.** | An intervention commits a revision change, supersedes the run, and cancels its coroutine. Queuing a message behind a running agent is forbidden in collaborative mode. |
| C6 | **Stale results never overwrite newer state.** | Every run write goes through `commit_run_output`, which checks `active_run_id` and `revision` under a row lock. |
| C7 | **Simulated data is never presented as live.** | The "Simulated data" label is permanent. No copy mentions live tracking or real integrations. |
| C8 | **The agent never selects a non-compliant option or resolves a constraint conflict itself.** | The backend refuses `publish_plan` without a compliant option and refuses selection of non-compliant options. |
| C9 | **No duplicate implementations.** | One availability function, one planner, one task-state writer. Search before adding. |
| C10 | **No unnecessary dependencies and no speculative features.** | A new dependency needs a one-line justification in [PROJECT_STATUS.md](PROJECT_STATUS.md#decision-log). |
| C11 | **Documentation never claims more than the code does.** | Features are marked implemented only after verification. |
| C12 | **Typed text never changes a task by itself.** | The interpreter returns a draft; only an explicit human Apply calls the constraint endpoint. Parse is read-only. |
| C13 | **The scripted agent never runs unless enabled, and never appears in reported evaluation data.** | `ALLOW_SCRIPTED_AGENT` defaults to false; `agent_mode` is recorded per run and labelled in the UI. |

## 2. Technology

**Use:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 async with `asyncpg`, pytest; React with TypeScript (strict), Vite, Tailwind CSS, shadcn/ui, TanStack Query, MapLibre GL, a fetch-based SSE client, `lucide-react` icons, IBM Plex fonts; Supabase Postgres and Supabase Auth.

**Do not use:** Supabase client for table reads or writes in the browser; WebSockets; Redis, Celery or any queue; a second state library on the frontend; an optimisation solver; multi-agent frameworks; `localStorage` for task state; more than one Uvicorn worker; gradients, glows, glass effects, emoji or any icon set other than Lucide in the UI.

Pin dependency versions in `pyproject.toml` and `package.json`. Check each library's current documentation before using an API; do not rely on memory for library signatures.

## 3. Backend conventions

- **Layering.** Routes call services. Services call the database. Routes contain no business logic. Services do not import from `api/`.
- **Single writers.** Task tables are written only by `collaboration.py`. Operational tables are written only by `execution.py` and the seed and reset code.
- **Pure core.** `inventory.py` and `planning.py` expose pure functions over plain data structures, with thin loaders around them. They must be testable without a database.
- **Hashing.** One canonical-JSON hash function in `services/hashing.py`. Never hash payloads anywhere else.
- **Transactions.** Every state change and its events commit together. Take the task row lock (`SELECT ... FOR UPDATE`) first, always, to keep lock order consistent.
- **Async.** No blocking calls in request handlers or agent runs. All waits must be cancellable (`await`). Never catch `asyncio.CancelledError` without re-raising it.
- **Validation.** All request bodies, tool inputs, tool outputs and LLM structured outputs are Pydantic models. Constraint `params` are validated per type by a discriminated union.
- **Errors.** Raise typed domain errors; one exception handler maps them to the [error format](API_CONTRACTS.md#1-conventions). Never return a `200` with an error inside.
- **Naming.** `snake_case` in Python and in JSON. Statuses and event types are string enums defined once in `schemas/`.
- **Logging.** Structured logs with `task_id`, `run_id`, `revision`. Never log tokens or keys.
- **Configuration.** Environment variables through one `config.py` settings object.

## 4. Agent conventions

- The orchestrator is the only code that talks to the LLM provider, through the interface in `agent/llm.py`.
- Every tool call is recorded as an activity before it runs and completed through `commit_run_output` after.
- Tool results given to the model are the same structured objects stored as findings. Do not paraphrase them in code.
- The system prompt states: use tools for every figure; never state a number that is not in a tool result; never choose between options; ask when no compliant option exists; mention stale data.
- Model output that references an unknown id, option or constraint is rejected.
- Scripted mode and LLM mode share the runner, guards, tools and events. Only the decision of "which tool next" and the prose differ.
- Limit a run to 12 tool calls. Exceeding it fails the run.
- Interpreter output is a draft. Neither the interpreter nor the orchestrator applies it.
- Explanation guard: every figure in model prose must appear in the run's tool results; otherwise use the template and record `explanation.rejected`.
- The scripted agent is for tests and the labelled demo fallback. It starts only with `ALLOW_SCRIPTED_AGENT=true`.

## 5. Frontend conventions

- **Structure.** Feature folders under `src/features/`. Components are small and single-purpose. No component file over roughly 200 lines.
- **Server state.** TanStack Query for REST. The SSE stream appends to the timeline and invalidates queries as defined in [API contracts](API_CONTRACTS.md#6-task-events). No copies of server state in component state.
- **Types.** Generated from OpenAPI (`npm run generate:api`). Do not hand-write API types.
- **No client-side business logic.** The frontend does not compute availability, cost, compliance or diffs. It renders what the API returns.
- **Revisions.** Every mutating call sends the `revision` from the latest task state. On `409 revision_conflict`, refetch and show "The task changed. Review and try again."
- **Design.** Follow [DESIGN.md](DESIGN.md). Use the tokens; do not introduce colours, fonts or icon sets. Binding rules:
  - Flat surfaces and 1px borders. No gradients, no shadows except on dialogs, no emoji.
  - Spacing only from the 4px scale: 4, 8, 12, 16, 24, 32. No arbitrary values.
  - Two radii only: 8px (controls, badges, option and question cards) and 12px (dialogs, drawers). Panels and rows have none.
  - Lucide icons at 1.75px stroke, monochrome, never the only signal.
  - Ids, quantities, costs and timestamps in IBM Plex Mono with tabular numbers. Key figures 24px/600; metadata 12px muted.
  - Primary actions at least 40px high; dense row controls at least 32px.
  - Panels are separated by hairlines. Bordered cards only for things the user acts on.
  - Every panel has skeleton, empty and error states with written text. No spinner-only loading.
  - Fixtures use realistic text, including the long-text stress fixture. No placeholder strings.
  - Run the [DESIGN.md checklist](DESIGN.md#15-review-checklist-for-every-screen) before marking a screen done.
- **Accessibility.** Semantic HTML, labelled controls, keyboard access, focus management in dialogs, live regions for the timeline.

## 6. Security

- Verify the Supabase access token on every request (signature, expiry, audience). Read the role from `profiles`, not from the client.
- Enable Row Level Security on every table. Add no policies for `anon` or `authenticated`.
- The database credential and LLM key exist only in the backend environment. Never prefix them with `VITE_`.
- Restrict CORS to configured origins.
- Use parameterised queries only.
- Treat all human text sent to the model as untrusted. It can only result in validated constraint objects; it cannot change tools, permissions or approvals.
- `POST /admin/reset-demo` requires `operations_manager`.

## 7. Testing

| Area | Required tests |
|---|---|
| Inventory | Availability formula; affected orders; staleness flag |
| Planning | Every expected result in the [seed scenario](DATA_MODEL.md#7-seed-scenario); each constraint type; no compliant option case; relaxation value |
| Collaboration | Every allowed and disallowed status transition; revision conflict; constraint replacement |
| Interruption | Intervention during a run supersedes it; a late write from the old run raises `StaleRunError` and changes nothing; findings are reused; no duplicate plan versions |
| Draft and confirm | Parse changes no state and supersedes nothing; apply supersedes the run; a stale draft returns `409`; an ambiguous text yields no draft |
| Explanation guard | An invented figure is rejected; correct figures pass; template fallback; event recorded |
| Approval | Invalidated on revision change; role check; revalidation failure applies nothing; a hash mismatch returns `409`; the same actions always give the same hash |
| Execution | Final inventory state matches the data model; all actions in one transaction; rollback on failure |
| API | Auth required; error format |
| End to end | The primary workflow in scripted mode (Playwright) |
| Comparison script | Runs end to end in scripted engine-only mode and writes a CSV |

Interruption tests use scripted mode with `AGENT_STEP_MIN_DURATION_MS=0` and explicit async checkpoints, so they are deterministic. Tests must not call a real LLM.

## 8. Documentation

- Update [PROJECT_STATUS.md](PROJECT_STATUS.md) at the end of each phase: what was verified, what is not done.
- If implementation must differ from a document, change the document in the same commit and record the decision.
- Use the terms defined in the [interaction model](AGENT_INTERACTION_MODEL.md#1-concepts) exactly. Do not introduce synonyms for task, run, activity, constraint, plan version, option or approval.
- Label every capability as implemented, simulated, planned or future.

## 9. Working method

- Build in the order of the [implementation plan](IMPLEMENTATION_PLAN.md). Do not start a phase before the previous phase's acceptance criteria pass.
- Prefer finishing the primary workflow over starting anything marked "should have".
- When a requirement is unclear, record the assumption in the status document instead of inventing behaviour silently.
- Do not run destructive database commands against anything other than the project's own simulated data.
