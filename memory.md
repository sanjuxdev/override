# Project Memory & Progress Log

> Continuously updated log of conversations, decisions, architecture understanding, implementation status, and progress.

---

## Session 1 — 2026-11-27 15:38 IST

### User Request
1. Create `memory.md` to continuously track conversations, status, progress, and decisions.
2. Understand all documents present in `override-docs-v2/docs/`.
3. Build the core backend and its phases.
4. After each phase is completed, record phase completion and a short summary in `phases-submission-report.md`.

### Current Status
- **Phase:** Initialization & Documentation Review
- **Workspace:** `/Users/rishis/Desktop/override`
- **Next:** Read and digest all 12 documentation files in `override-docs-v2/docs/`.

### Phase 0 Completed — 2026-11-27 15:40 IST
- Created `.gitignore`, `backend/.env.example`, `backend/pyproject.toml`.
- Implemented `app/config.py`, `app/errors.py`, `app/db/session.py`, `app/db/models.py` (`Profile`), `app/auth.py` (Supabase JWT verification + `profiles` role lookup + `require_role`), `app/main.py` (`GET /api/v1/health`, `GET /api/v1/me`, CORS, error handlers).
- Installed dependencies with `uv` into `backend/.venv` (including `aiosqlite` for local async SQLite testing).
- Verified `tests/test_auth.py`: 5/5 tests passed.
- **Next:** Phase 1 (Operational data: `schema.sql`, SQLAlchemy models, S1/S2 seed, `GET /operations/snapshot`, `POST /admin/reset-demo`).

### Phase 1 Completed — 2026-11-27 15:43 IST
- Created `backend/db/schema.sql` (all 20 operational & task tables, constraints, indexes, and RLS enabled on every table).
- Created `backend/db/apply_schema.py` and expanded `app/db/models.py` with all SQLAlchemy 2 async models (portable across Postgres `asyncpg` and SQLite `aiosqlite` for tests).
- Created `backend/db/seed.py` with idempotent S1 (Bengaluru) and S2 (Chennai) scenario loaders.
- Implemented `GET /api/v1/operations/snapshot` (`app/api/operations.py`) and `POST /api/v1/admin/reset-demo` (`app/api/admin.py`, restricted to `operations_manager`).
- Verified `tests/test_phase1_operations.py`: all 8/8 tests passed.
- **Next:** Phase 2 (Inventory service, constraint schemas, canonical hashing, deterministic planning service, and S1/S2 planner tests).

### Phase 2 Completed — 2026-11-27 15:46 IST
- Created `app/services/hashing.py` (`canonical_json`, `hash_payload` with SHA-256).
- Created `app/schemas/constraints.py` (discriminated union for all 5 constraint types).
- Created `app/services/inventory.py` (pure functions + async DB loaders) and `GET /api/v1/inventory/availability`.
- Updated `app/api/operations.py` to reuse `services/inventory.py` (single availability source).
- Created `app/services/planning.py` (`generate_plan_result` with `max_coverage`, `min_cost`, deduplication, relaxations, and `actions_for_option`).
- Verified `tests/test_phase2_planning.py`: all 14/14 tests passed (including every expected figure in S1 and S2, plus edge constraints).
- **Next:** Phase 3 (Collaboration engine, event log + SSE, runner, stale-write guard `commit_run_output`, 7 agent tools, scripted agent, interventions, plan versions, questions, control, what-if).

### Phase 3 Completed — 2026-11-27 15:50 IST
- Implemented `app/schemas/tasks.py`, `app/services/events.py` (append-only `task_events` + in-process `EventBus`), `app/services/agent/tools.py` (7 tools + backend-generated question choices).
- Implemented `app/services/collaboration.py`: status transition table, `commit_run_output` stale-write guard (`StaleRunError`), `build_run_context`, all interventions (constraint add/update/remove, question answer, option reject), `control_task` (pause/resume/cancel/retry), `evaluate_what_if`, and `compute_plan_changes`.
- Implemented `app/services/agent/scripted.py` and `app/services/runner.py` (`AgentRunner`, `fail_orphaned_runs`).
- Implemented `app/api/tasks.py` and `app/api/events.py` (SSE with `Last-Event-ID` / `after_seq` replay and `: ping` keepalive).
- Verified `tests/test_phase3_collaboration.py`: all 18/18 tests passed (including live interruption mid-run, findings reuse, `StaleRunError`, pause/resume/cancel, restart recovery, and `ALLOW_SCRIPTED_AGENT=false` guard).
- **Next:** Phase 4 (Explanation number check, provider-agnostic LLM interface, orchestrator, prompts, and instruction interpreter for `/constraints/parse` and `/messages`).

### Phase 4 Completed — 2026-11-27 15:56 IST
- Implemented `app/services/agent/explanation_check.py` (numeric grounding guard with Indian/standard number grouping).
- Implemented `app/services/agent/llm.py` (`LLMClient` protocol + `OpenAICompatibleLLMClient`), `app/services/agent/prompts.py`, `app/services/agent/orchestrator.py` (max 12 tool calls, 1 retry, `publish_plan` compliance gate, explanation guard + `explanation.rejected` event + template fallback).
- Implemented `app/services/agent/interpreter.py` (`parse_instruction_to_drafts` read-only with `services/inventory.py` feasibility) and wired `POST /api/v1/tasks/{id}/constraints/parse` and `POST /api/v1/tasks/{id}/messages` (baseline modes).
- Verified `tests/test_phase4_llm_and_interpreter.py`: all 21/21 tests passed.
- **Next:** Phase 5 (Option selection, payload-hash binding, approval/rejection, transactional execution service with revalidation & rollback).

### Phase 5 Completed — 2026-11-27 15:57 IST
- Implemented `app/services/execution.py` (`select_plan_option` with `payload_hash` and `expected_state_change`, and `decide_approval` with role check, revision check, payload-hash recomputation check, inventory row locking, revalidation, atomic execution of all 3 action types, `ActionExecution` audit rows, and rollback + replan on revalidation failure).
- Implemented `app/api/approvals.py` (`POST /api/v1/approvals/{id}/decision`) and `POST /api/v1/tasks/{id}/plans/{version}/select` in `app/api/tasks.py`.
- Verified `tests/test_phase5_execution.py`: all 23/23 tests passed (exact S1 post-approval inventory & orders, viewer role forbidden, constraint-change invalidation, payload-hash mismatch `409`, revalidation failure `422` + rollback + replan).
- **Next:** Phase 7 backend (metrics, export, baseline mode tests, and `backend/scripts/compare.py`).

### Phase 7 (Backend) Completed — 2026-11-27 16:06 IST
- Implemented `app/services/metrics.py` (`compute_task_metrics` and `export_task_record`) and wired `GET /api/v1/tasks/{id}/metrics` and `GET /api/v1/tasks/{id}/export`.
- Implemented `backend/scripts/compare.py` (API-only comparison harness writing per-run JSONs and `results.csv`).
- Fixed `app/auth.py` read-only `rollback()` so `get_current_user` does not hold open a deferred read transaction before write endpoints.
- Verified the full backend test suite (`pytest -v`): **24 passed, 0 failed**.
- **Current State:** All core backend phases (0, 1, 2, 3, 4, 5, 7-backend) are complete and tested. Phase 6 (Frontend workspace) and live Supabase/LLM wiring are pending.

### Phase 8 (Backend E2E & Hardening) Completed — 2026-11-27 16:14 IST
- Added `tests/test_phase8_hardening_and_e2e.py` covering `GET /inventory/availability`, `GET /tasks`, `GET /tasks/{id}/plans/{version}`, constraint `PATCH`/`DELETE`, `POST /plans/{version}/reject`, `POST /approvals/{id}/decision` (`reject` -> replan), and full **S2 (Chennai)** end-to-end execution matching `DATA_MODEL.md` section 8.
- Created `phases-report.md` and updated `override-docs-v2/docs/PROJECT_STATUS.md`.
- Verified full backend suite (`pytest -v`): **26 passed, 0 failed**.

### Supabase Live Provisioning — 2026-11-27 16:41 IST
- Connected to Supabase project **Override** (`ppoytoilfnnzsrjlswuw`, region `ap-northeast-1`, host `db.ppoytoilfnnzsrjlswuw.supabase.co`) via `supabase_mcp`.
- Applied `initial_override_schema` migration: all 20 tables created with RLS enabled.
- Seeded Scenario **S1 (Bengaluru)** into the live Supabase Postgres database.
- Created `backend/.env` pre-populated with `SUPABASE_URL=https://ppoytoilfnnzsrjlswuw.supabase.co` and `LLM_BASE_URL=https://kiraai.vn/api/v1` (awaiting user's DB password and Kira AI API key).

### Skills & Live Verification — 2026-11-27 16:47 IST
- Installed `supabase/agent-skills` (`supabase`, `supabase-postgres-best-practices`) into `.agents/skills/`.
- Verified Kira AI (`kiraai.vn`): API key is valid; exact allowed model slug is `deepseek-v4.1-flash-1017-free` (updated `backend/.env`), though the provider currently returned `provider_error` ("temporarily unavailable or undergoing maintenance").
- Verified Supabase DNS: `db.ppoytoilfnnzsrjlswuw.supabase.co` is IPv6-only (`gaierror` on local network); IPv4 poolers `aws-0-ap-northeast-1.pooler.supabase.com` / `aws-1-ap-northeast-1.pooler.supabase.com` resolve cleanly.

### Live Supabase Postgres & Auth Verified — 2026-11-27 16:54 IST
- Updated `app/db/session.py` (`_normalize_async_db_url`) to use `urllib.parse.urlsplit` + `sqlalchemy.engine.URL.create(...)` so passwords containing `@` or unprefixed `postgresql://` URIs connect cleanly with `asyncpg`.
- Verified live Supabase Postgres via SQLAlchemy async engine (`warehouses=3`, `customer_orders=4`, `profiles=0`) and Supabase Auth JWKS (`200 OK`, 1 key).

### Live Server & E2E Smoke Test — 2026-11-27 17:04 IST
- Fixed `app/db/models.py` (`UUIDType = Text().with_variant(PG_UUID(as_uuid=False), "postgresql")`) so UUID columns bind natively on Postgres while keeping SQLite test compatibility.
- Fixed `app/services/collaboration.py` (`create_task`) to `flush()` `Task` before `AgentRun` for Postgres FK ordering.
- Inserted `operations_manager` profile for `agy@gmail.com` (`4c1dd89b-d5c7-4deb-a1f1-d0b3232e25e2`) in Supabase `public.profiles`.
- Started live Uvicorn server on `http://127.0.0.1:8000`:
  - `GET /api/v1/health` → `200 OK`
  - `GET /api/v1/me` → `200 OK`
  - `GET /api/v1/operations/snapshot` → `200 OK` (`S1`)
  - `GET /api/v1/inventory/availability?product_id=CU-450` → `200 OK` (`total_available: 250`)
  - `POST /api/v1/tasks` → `201 Created`; live Kira AI (`deepseek-v4.1-flash-1017-free`) autonomously executed `get_shipment`, `get_affected_orders`, `get_inventory_availability`, `get_transfer_lanes`, and `generate_plan_options` against live Supabase Postgres.
- Re-ran `.venv/bin/pytest -q`: **26 passed**.

### Live Retry & Plan Publication Verified — 2026-11-27 17:08 IST
- Increased `httpx.AsyncClient` timeout to `90.0s` in `app/services/agent/llm.py` and added exception type to `LLMError` messages.
- Tested `POST /api/v1/tasks/{id}/control` (`action: "retry"`) on the live server against Supabase Postgres + Kira AI (`deepseek-v4.1-flash-1017-free`):
  - Reused earlier investigation findings without repeating them (`seq 15–20`).
  - Published Plan v1 (`status: awaiting_human`) in `7.5s` with `explanation_source: "llm"` (passed the numeric explanation guard).

---

### Milestone M1 Part 2 Completed — 2026-11-27 UTC
- **Schema & Seed (`backend/db/schema.sql`, `backend/app/db/models.py`, `backend/db/seed.py`):** Added `parcels` table (`CHECK` constraints on `quantity > 0`, `transport_mode IN ('road', 'rail', 'air', 'sea')`, `status IN ('in_transit', 'delayed', 'at_hub', 'delivered')`, `idx_parcels_mode_status`, RLS enabled), `Parcel` ORM model, intermediate FK-safe `session.flush()` ordering in `seed_scenario`, and S1 (`PCL-4001`..`PCL-4004`) + S2 (`PCL-5001`..`PCL-5004`) 4-mode seeded parcels restored by `POST /api/v1/admin/reset-demo`.
- **New/Extended Endpoints (`backend/app/schemas/{parcels,governance}.py`, `backend/app/api/{parcels,approvals,activity}.py`, `backend/app/main.py`):**
  - `GET /api/v1/parcels?mode=&status=&q=` (`simulated: true`, alias normalization `truck->road` / `maritime->sea`, LIKE wildcard escaping)
  - `GET /api/v1/parcels/{parcel_id}` (`404 not_found`)
  - `POST /api/v1/parcels` (`operations_manager` role gate, `409 parcel_exists`, FK validation, `201 ParcelOut`)
  - `GET /api/v1/approvals?status=&task_id=` (global approvals with `task_title`, `plan_version`, batched `expected_state_change` calculation; `POST /{approval_id}/decision` preserved)
  - `GET /api/v1/activity?task_id=&actor=&type=&limit=` (global chronological descending `task_events` joined with `Task.title`)
  - `GET /api/v1/settings` (non-secret runtime metadata & `simulated_data: true`)
- **Verification Gate (`PASS`):**
  - Reviewer (`teamwork_reviewer_m1_1`, `APPROVE`): `.venv/bin/pytest -v` -> **`32 passed in 6.85s`** (26/26 pre-existing tests untouched + 6/6 new `tests/test_phase9_parcels_and_governance.py` tests).
  - Challenger (`teamwork_challenger_m1_1`, `CONFIRM`): 127 adversarial API checks + 48 `schema.sql` DDL checks passed (LOW risk; non-blocking future hardening notes: `/` in parcel `id`, strict `int` / 32-bit `le=2147483647` on `quantity`, Postgres UUID query validation on `?task_id=`, concurrent `POST /parcels` `IntegrityError` -> `409`).
  - Forensic Auditor (`teamwork_auditor_m1_1`, `CLEAN`): zero integrity violations, `.venv/bin/pytest -v tests/test_phase9_parcels_and_governance.py` -> `6 passed in 1.30s`.


### Fixed 401 Unauthorized & Wired Real Supabase Auth — 2026-11-28 02:03 IST
- Root cause: `frontend/.env` was missing, causing `VITE_SUPABASE_ANON_KEY` to default to `'placeholder'` and auto-inject `'dev-demo-token'`, which failed backend JWT verification (`DecodeError: Not enough segments`).
- Created confirmed Supabase Auth user `override.ops@gmail.com` (`11111111-1111-4111-8111-111111111111`) with password `123456` (Supabase Auth enforces a 6-char minimum; `1234` returned `422 weak_password`) and matching `operations_manager` row in `public.profiles`.
- Created `frontend/.env` with `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, and `VITE_SUPABASE_ANON_KEY`.
- Updated `frontend/src/lib/supabase.ts`, `frontend/src/pages/SignInPage.tsx`, and `frontend/src/App.tsx` so "Dev Demo Bypass" signs into real Supabase Auth and stale `dev-demo-token` sessions are ignored.
- Verified `/api/v1/me`, `/api/v1/operations/snapshot`, and `/api/v1/tasks` all return `200 OK` with the new user's Supabase JWT.
