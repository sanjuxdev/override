# OVERRIDE

**A human-agent collaboration platform for intelligent logistics operations.**

OVERRIDE lets an operations manager and an AI agent work on the same evolving logistics task. The manager can interrupt the agent while it is working, change constraints, reject recommendations, compare alternatives and approve consequential actions. The agent investigates operational data, runs deterministic inventory calculations through tools, explains its findings and asks for human judgement when it needs it.

> **Revision 2.** This set merges the strongest parts of two independent plans; see the decision log in [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md).
>
> **Project status: documentation only.** No application code exists yet. Everything in this repository describes the intended system. See [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md).

## Problem statements

| Role | Statement | What it contributes |
|---|---|---|
| Core | **PS3: Human-Agent Interaction** | *How* the human and the agent collaborate: a shared task, real interruption, plan versions, transparency, approval. |
| Supporting | **PS2: Inventory Intelligence** | *What* is operationally feasible: availability, shortages, allocation, transfers, what-if calculations. |
| Domain | **Logistics and supply chain** | *Where* it is applied: shipment disruptions across three warehouses. |

OVERRIDE is not an inventory dashboard with a chatbot attached. The inventory engine exists to make the collaboration model demonstrable on a real operational problem.

## Core innovation

Conventional agents are prompt-and-wait: the human submits a request, waits, reads the answer, and re-prompts if anything changes. OVERRIDE replaces the conversation with a **shared task state**:

- **Real interruption.** A human intervention cancels the agent's in-flight work, records the change, and starts a new run from the preserved task context. It is not a queued chat message.
- **Constraints as data.** Human instructions become structured constraints stored in the database. The planner reads them from the database on every run, so the language model cannot drop them.
- **Versioned plans.** Every replan produces a new plan version with a diff against the previous one.
- **Deterministic numbers.** All quantities and costs come from backend services, never from model text.
- **Confirm before apply.** Typed instructions become a draft the manager confirms. A misread message never cancels good work.
- **Grounded prose.** The agent's explanation is checked: a figure that is not in the tool results replaces it with a template.
- **Approval gate.** Only the execution service can change operational records, and only with a valid human approval bound to a hash of the exact actions shown.

The exact mechanics are in [docs/AGENT_INTERACTION_MODEL.md](docs/AGENT_INTERACTION_MODEL.md).

## Primary workflow

1. Shipment `SHP-1001` (150 units) to the Bengaluru warehouse is delayed. Four customer orders (200 units) depend on it.
2. The manager creates a task. The agent starts investigating the shipment, the affected orders and stock at Bengaluru, Mysuru and Chennai.
3. **While the agent is working**, the manager reserves 100 units for a contractual customer (through the form, or typed and confirmed on a draft card). The agent's current run is superseded and a new run starts with the reservation in force.
4. The agent reports that no plan can satisfy the reservation from Bengaluru stock alone and asks the manager how to proceed.
5. The manager allows a Mysuru to Bengaluru transfer with a transport budget of ₹4,800.
6. The agent presents two compliant options and states what full coverage would cost beyond the budget.
7. The manager selects an option and approves it. The simulated operational state is updated and the decision is recorded.

The full scenario data and expected numbers are in [docs/DATA_MODEL.md](docs/DATA_MODEL.md#7-seed-scenario).

## Architecture overview

```mermaid
flowchart LR
  UI[React workspace] -- REST --> API[FastAPI]
  API -- SSE task events --> UI
  API --> COLLAB[Collaboration engine]
  COLLAB --> RUNNER[Agent runner]
  RUNNER --> AGENT[Agent orchestrator + LLM]
  AGENT -- read-only tools --> INV[Inventory service]
  AGENT -- read-only tools --> PLAN[Planning service]
  COLLAB --> EXEC[Execution service]
  INV --> DB[(Supabase Postgres)]
  PLAN --> DB
  COLLAB --> DB
  EXEC --> DB
```

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Technology stack

| Layer | Choice |
|---|---|
| Frontend | React + Vite + TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, MapLibre GL, Lucide icons, IBM Plex |
| Backend | FastAPI, Pydantic v2, SQLAlchemy 2 (async), single Uvicorn worker |
| Agent | Tool-calling LLM behind a provider-agnostic interface (Pydantic AI proposed), plus a scripted fallback |
| Database and auth | Supabase Postgres and Supabase Auth (email + password) |
| Live updates | Server-Sent Events from FastAPI |
| Shared types | TypeScript client generated from the FastAPI OpenAPI schema |
| Tests | pytest (backend), Playwright (demo flow), an API-only comparison script (evaluation) |

## Setup

> These are the **target** setup steps. They will work once Phase 0 of the [implementation plan](docs/IMPLEMENTATION_PLAN.md) is complete.

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env            # fill in the values below
python -m db.apply_schema       # creates tables in Supabase Postgres
python -m db.seed               # loads the simulated scenario
uvicorn app.main:app --reload --workers 1

# Frontend
cd frontend
npm install
cp .env.example .env
npm run generate:api            # TypeScript types from OpenAPI
npm run dev
```

| Backend variable | Purpose |
|---|---|
| `DATABASE_URL` | Supabase Postgres connection string |
| `SUPABASE_URL` | Project URL, used to verify access tokens |
| `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY` | Language model configuration |
| `AGENT_MODE` | `llm` or `scripted` |
| `ALLOW_SCRIPTED_AGENT` | Default `false`. Must be `true` for `scripted` to start (tests and the labelled demo fallback) |
| `AGENT_STEP_MIN_DURATION_MS` | Minimum visible duration of an agent activity (demo pacing). Default `0`; set only in the demo and evaluation environments |
| `CORS_ORIGINS` | Allowed frontend origins |

| Frontend variable | Purpose |
|---|---|
| `VITE_API_BASE_URL` | FastAPI base URL |
| `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` | Supabase Auth only |
| `VITE_MAP_STYLE_URL` | MapLibre style URL |

## Documentation

| Document | Contents |
|---|---|
| [PRD](docs/PRD.md) | Requirements, scope, acceptance criteria |
| [Architecture](docs/ARCHITECTURE.md) | Components, flows, boundaries, decisions |
| [Agent interaction model](docs/AGENT_INTERACTION_MODEL.md) | Task lifecycle, interruption, replanning, approval |
| [Data model](docs/DATA_MODEL.md) | Tables, relationships, seed scenario |
| [API contracts](docs/API_CONTRACTS.md) | Endpoints, payloads, events, errors |
| [Design](docs/DESIGN.md) | Visual and interaction design |
| [Rules](docs/RULES.md) | Development rules for the implementing agent |
| [Implementation plan](docs/IMPLEMENTATION_PLAN.md) | Phased build order with acceptance criteria |
| [Evaluation plan](docs/EVALUATION_PLAN.md) | Comparison against a prompt-and-wait baseline |
| [Demo plan](docs/DEMO_PLAN.md) | Judge-facing demonstration script |
| [Project status](docs/PROJECT_STATUS.md) | Live tracker and decision log |

## Honest limitations

- All operational data is **simulated**. There is no live GPS, fleet, ERP, WMS or TMS integration.
- Executed actions change simulated records only.
- The scripted agent is a labelled fallback and test tool; it is off by default and never part of evaluation results.
- The model's contribution is deliberately bounded: it chooses which evidence to gather, drafts constraints from typed text, explains trade-offs and asks when no option fits. The quantities come from the planner.
- Reverse logistics, multi-agent orchestration and optimisation solvers are future extensions.
- No evaluation has been run yet. No performance claims are made.
- Without the optional baseline-plus-information condition, the human study cannot separate the effect of seeing the agent's work from the effect of interrupting it.
