# OVERRIDE

**A human-agent collaboration platform for intelligent logistics operations.**

OVERRIDE lets an operations manager and an AI agent work on the same evolving logistics task alongside an interactive 7-destination operations platform. The manager can interrupt the agent while it is working, change constraints, reject recommendations, compare alternatives, inspect simulated multi-modal parcels (`road`/`truck`, `rail`, `air`, `sea`/`maritime`) across an interactive Logistics Control Map, and approve consequential actions.

> **Project status:** Core backend implemented and verified (`26/26 pytest` passing in `override/backend/`). Showcase backend extensions (M1) and 7-destination React frontend (M3–M7) are tracked in [docs/PROJECT_STATUS.md](PROJECT_STATUS.md) and [docs/ROADMAP.md](ROADMAP.md).

## Problem statements

| Role | Statement | What it contributes |
|---|---|---|
| Core | **PS3: Human-Agent Interaction** | *How* the human and the agent collaborate: a shared task, real interruption, plan versions, transparency, approval. |
| Supporting | **PS2: Inventory Intelligence** | *What* is operationally feasible: availability, shortages, allocation, transfers, what-if calculations. |
| Domain | **Logistics and supply chain** | *Where* it is applied: shipment disruptions across three warehouses and 4-mode simulated parcel tracking (`road`/`rail`/`air`/`sea`). |

OVERRIDE is not an inventory dashboard with a chatbot attached. The inventory engine and 7-destination operational control shell make the collaboration model demonstrable on a real operational problem.

## Core innovation

Conventional agents are prompt-and-wait: the human submits a request, waits, reads the answer, and re-prompts if anything changes. OVERRIDE replaces the conversation with a **shared task state**:

- **Real interruption.** A human intervention cancels the agent's in-flight work, records the change, and starts a new run from the preserved task context. It is not a queued chat message.
- **Constraints as data.** Human instructions become structured constraints stored in the database. The planner reads them from the database on every run, so the language model cannot drop them.
- **Versioned plans.** Every replan produces a new plan version with a diff against the previous one.
- **Deterministic numbers.** All quantities and costs come from backend services, never from model text.
- **Confirm before apply.** Typed instructions become a draft the manager confirms. A misread message never cancels good work.
- **Grounded prose.** The agent's explanation is checked: a figure that is not in the tool results replaces it with a template.
- **Approval gate.** Only the execution service can change operational records, and only with a valid human approval bound to a hash of the exact actions shown.

The exact mechanics are in [AGENT_INTERACTION_MODEL.md](AGENT_INTERACTION_MODEL.md).

## 7-Destination Platform & Primary Workflow

- **WORKSPACE:** Operations Overview (`/overview`, post-login landing) · Human-Agent Workspace (`/workspace`, `/workspace/:taskId` — P0 12-component collaboration hub)
- **OPERATIONS:** Logistics Control Map (`/logistics/map` — all simulated parcels across `road`/`truck`, `rail`, `air`, `sea`/`maritime`, parcel ID lookup/highlighting, and parcel creation) · Inventory & Warehouses (`/inventory`) · Shipments & Orders (`/shipments`, `/orders` tabs)
- **CONTROL & GOVERNANCE:** Approvals & Decisions (`/approvals`) · Activity & Audit Trail (`/activity`) · Bottom Settings supporting drawer

Primary disruption scenario (`S1`):
1. Shipment `SHP-1001` (150 units) to the Bengaluru warehouse is delayed. Four customer orders (200 units) depend on it.
2. The manager creates a task. The agent starts investigating the shipment, the affected orders and stock at Bengaluru, Mysuru and Chennai.
3. **While the agent is working**, the manager reserves 100 units for a contractual customer (through the form, or typed and confirmed on a draft card). The agent's current run is superseded and a new run starts with the reservation in force.
4. The agent reports that no plan can satisfy the reservation from Bengaluru stock alone and asks the manager how to proceed.
5. The manager allows a Mysuru to Bengaluru transfer with a transport budget of ₹4,800.
6. The agent presents two compliant options and states what full coverage would cost beyond the budget.
7. The manager selects an option and approves it. The simulated operational state is updated and the decision is recorded.

The full scenario data and expected numbers are in [DATA_MODEL.md](DATA_MODEL.md#7-seed-scenario).

## Architecture overview

```mermaid
flowchart LR
  UI[React 7-Destination Platform] -- REST --> API[FastAPI]
  API -- SSE task events --> UI
  API --> COLLAB[Collaboration engine]
  COLLAB --> RUNNER[Agent runner]
  RUNNER --> AGENT[Agent orchestrator + OpenAICompatibleLLMClient]
  AGENT -- read-only tools --> INV[Inventory service]
  AGENT -- read-only tools --> PLAN[Planning service]
  COLLAB --> EXEC[Execution service]
  INV --> DB[(Supabase Postgres)]
  PLAN --> DB
  COLLAB --> DB
  EXEC --> DB
```

Details: [ARCHITECTURE.md](ARCHITECTURE.md).

## Technology stack

| Layer | Choice |
|---|---|
| Frontend | React + Vite + TypeScript (strict), Tailwind CSS, shadcn/ui, TanStack Query, MapLibre GL, fetch SSE client, Lucide icons, IBM Plex Sans/Mono, `motion`, `cmdk`, `sonner`, `vaul`, `@number-flow/react`, `recharts`, `three` / `@react-three/fiber` + isometric 3D SVGs, `zustand` (ephemeral UI/highlight state only) |
| Backend | FastAPI, Pydantic v2, SQLAlchemy 2 (async), single Uvicorn worker |
| Agent | `OpenAICompatibleLLMClient` over `httpx` (`LLMClient` protocol), plus a deterministic scripted fallback |
| Database and auth | Supabase Postgres (`asyncpg` / `aiosqlite` in tests) and Supabase Auth (email + password) |
| Live updates | Server-Sent Events from FastAPI (`Last-Event-ID` replay) |
| Tests | pytest (backend), Playwright (E2E suite), API-only comparison script (`scripts/compare.py`) |

## Setup

```bash
# Backend
cd override/backend
uv venv && source .venv/bin/activate   # or python -m venv .venv
uv pip install -e ".[dev]"
cp .env.example .env                   # fill in the values below
python -m db.apply_schema              # creates tables in Supabase Postgres
python -m db.seed                      # loads the simulated scenario
uvicorn app.main:app --reload --workers 1

# Backend tests (SQLite offline)
pytest

# Frontend (once M3 scaffold is complete)
cd override/frontend
npm install
cp .env.example .env
npm run dev
```

| Backend variable | Purpose |
|---|---|
| `DATABASE_URL` | Supabase Postgres connection string |
| `SUPABASE_URL` | Project URL, used to verify access tokens via JWKS |
| `SUPABASE_JWT_SECRET` | Optional HS256 JWT secret for local/test token verification |
| `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_BASE_URL` | OpenAI-compatible language model configuration (default `openai` / `gpt-4o-mini`) |
| `AGENT_MODE` | `llm` or `scripted` |
| `ALLOW_SCRIPTED_AGENT` | Default `false`. Must be `true` for `scripted` to start (tests and the labelled demo fallback) |
| `AGENT_STEP_MIN_DURATION_MS` | Minimum visible duration of an agent activity (demo pacing). Default `0` |
| `STALE_INVENTORY_HOURS` | Hours threshold before inventory is flagged `stale` (default `24`) |
| `CORS_ORIGINS` | Allowed frontend origins (default `http://localhost:5173`) |

| Frontend variable | Purpose |
|---|---|
| `VITE_API_BASE_URL` | FastAPI base URL |
| `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` | Supabase Auth only |
| `VITE_MAP_STYLE_URL` | MapLibre style URL |

## Documentation

| Document | Contents |
|---|---|
| [PRD](PRD.md) | Requirements, scope, acceptance criteria |
| [Architecture](ARCHITECTURE.md) | Components, flows, boundaries, decisions |
| [Agent interaction model](AGENT_INTERACTION_MODEL.md) | Task lifecycle, interruption, replanning, approval |
| [Data model](DATA_MODEL.md) | Tables, relationships, seed scenario (S1, S2, 4-mode parcels) |
| [API contracts](API_CONTRACTS.md) | Endpoints, payloads, events, errors |
| [Design](DESIGN.md) | Glassmorphism, 3D assets, spring motion, tokens, 7-page layout, resilience |
| [Rules](RULES.md) | Binding development rules (`C1`–`C13`) |
| [Roadmap](ROADMAP.md) | Authoritative M1–M7 + E2E showcase implementation roadmap |
| [Design System Mapping](DESIGN_SYSTEM_MAPPING.md) | 3-layer tokens, WCAG AA ratios, 47-component inventory |
| [Figma Specs](FIGMA_SPECS.md) | Figma-ready variable, Auto Layout, component & frame specs |
| [Docs Verification](DOCS_VERIFICATION.md) | Backend alignment & `diff -rq` cross-directory parity log |
| [Implementation plan](IMPLEMENTATION_PLAN.md) | Historical Phase 0–8 blueprint (superseded for frontend by `ROADMAP.md`) |
| [Evaluation plan](EVALUATION_PLAN.md) | Comparison against a prompt-and-wait baseline |
| [Demo plan](DEMO_PLAN.md) | Judge-facing demonstration script |
| [Project status](PROJECT_STATUS.md) | Live tracker and decision log |

## Honest limitations

- All operational data, parcels, and vehicle coordinates are **simulated**. There is no live GPS, fleet, ERP, WMS or TMS integration.
- Executed actions change simulated records only.
- The scripted agent is a labelled fallback and test tool; it is off by default and never part of evaluation results.
- The model's contribution is deliberately bounded: it chooses which evidence to gather, drafts constraints from typed text, explains trade-offs and asks when no option fits. The quantities come from the planner.
- Reverse logistics, multi-agent orchestration and optimisation solvers are future extensions.
- No human evaluation session has been run yet. No performance claims are made.
- Without the optional baseline-plus-information condition and a third scenario (S3), the human study cannot separate the effect of seeing the agent's work from the effect of interrupting it.
