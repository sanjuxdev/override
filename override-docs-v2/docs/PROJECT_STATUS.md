# Project Status

Living document. Update it at the end of every milestone. Mark an item done only after its acceptance criteria in the [roadmap](ROADMAP.md) (or historical [implementation plan](IMPLEMENTATION_PLAN.md)) have been verified in the repository.

**Last updated:** 2026-11-27
**Overall state:** Core backend (Phases 0–5, 7-backend) implemented and verified (`26/26 pytest` passing). Milestone M2 documentation alignment, design-system mapping, roadmap, and Figma specs complete. Milestone M1 (backend `parcels` & global governance extensions) and Milestones M3–M7 + E2E (7-destination React showcase & Playwright verification) tracked below.

## Summary

| Area | State |
|---|---|
| Documentation & specs (`DOCS_VERIFICATION.md`) | Aligned across all 8 shared `frontend-building/` & `override-docs-v2/docs/` files (`diff -rq` 0 diffs) + 4 extra docs + `ROADMAP.md`, `DESIGN_SYSTEM_MAPPING.md`, `FIGMA_SPECS.md` |
| Core Backend (Phases 0–5, 7-backend) | **Completed & verified** (`26/26 pytest` passing against async SQLite + fake LLM; live Supabase Postgres/Auth ready via `.env`) |
| Showcase Backend Extensions (M1) | In progress (`parcels` across 4 modes, `GET /approvals`, `GET /activity`, `GET /settings`) |
| Showcase Frontend (M3–M6) | Planned (`override/frontend/`, 7-destination shell, P0 workspace, P1 4-mode map, P2 governance, worst-case resilience) |
| Database schema & seed | Core 20 tables + S1/S2 seed implemented (`schema.sql`, `apply_schema.py`, `seed.py`); `parcels` additive schema in M1 |
| Evaluation | Metrics, export, and `compare.py` implemented; no live LLM evaluation session run yet |

## Completed (Verified)

| Phase / Item | Verified by |
|---|---|
| Phase 0: Backend skeleton, config, error format, CORS, `GET /health`, Auth (`GET /me`, JWT + `profiles` role guard) | `override/backend/app/` + `tests/test_phase0_auth.py` |
| Phase 1: `schema.sql` (20 tables, RLS enabled), SQLAlchemy models, S1 & S2 seed + `POST /api/v1/admin/reset-demo`, `GET /operations/snapshot` | `override/backend/db/` + `tests/test_phase1_operations.py` |
| Phase 2: Deterministic inventory & planning services (`availability`, `affected_orders`, S1 & S2 planner outputs, relaxations, `actions_for_option`, SHA-256 `hashing.py`) | `tests/test_phase2_planning.py` |
| Phase 3: Event log & SSE replay (`Last-Event-ID`), task state machine & revisions, asyncio runner, `commit_run_output` (`StaleRunError`), scripted agent, interventions, findings reuse, plan versions + diffs, questions, control, what-if, option rejection | `tests/test_phase3_collaboration.py`, `tests/test_phase3_interruption.py` |
| Phase 4: `OpenAICompatibleLLMClient` (`httpx`), orchestrator loop (12-tool limit, retry), read-only `POST /constraints/parse` interpreter, explanation numeric check | `tests/test_phase4_llm_and_interpreter.py` |
| Phase 5: Select, invalidation, `POST /approvals/{id}/decision`, transactional `execution.py` + `payload_hash` check + revalidation rollback | `tests/test_phase5_approval_execution.py` |
| Phase 7 (backend): `baseline` & `baseline_info` (`POST /tasks/{id}/messages`), `GET /tasks/{id}/metrics`, `GET /tasks/{id}/export`, `scripts/compare.py` | `tests/test_phase7_baseline_and_metrics.py`, `tests/test_phase8_hardening_and_e2e.py` |
| **Milestone M2**: Full doc/backend alignment (`19` backend discrepancies fixed, `diff -rq` 0 diffs on 8 shared files), `DESIGN.md` R6/R7 updates, `DOCS_VERIFICATION.md`, `DESIGN_SYSTEM_MAPPING.md`, `ROADMAP.md`, `FIGMA_SPECS.md` | Cross-checked directly against `override/backend/` (`DOCS_VERIFICATION.md`) |

## Active & Planned Milestones (Showcase Build — see [ROADMAP.md](ROADMAP.md))

| Milestone | Scope | Dependencies | State |
|---|---|---|---|
| **M1** | Runtime provisioning (`uv`/Python 3.12, Node 22, Playwright) + `parcels` schema/seed/APIs (`GET/POST /parcels`, `GET /parcels/{id}`, `truck->road`, `maritime->sea`) + `GET /approvals`, `GET /activity`, `GET /settings` + pytest | none | In progress |
| **M2** | Docs alignment (`frontend-building/` & `override-docs-v2/docs/`), `DESIGN.md` R6/R7 updates, `DOCS_VERIFICATION.md`, `DESIGN_SYSTEM_MAPPING.md`, `ROADMAP.md`, `FIGMA_SPECS.md` | none | **Completed** |
| **M3** | Frontend scaffold (`override/frontend/`), tokens, 3D logistics assets, Auth (`/signin` -> `/overview`), 7-destination sidebar + Settings drawer, `/overview` | M1, M2 | Planned |
| **M4 (P0)** | `/workspace` & `/workspace/:taskId` (fetch SSE `Last-Event-ID` + all 12 integrated workspace components + baseline modes) | M1, M3 | Planned |
| **M5 (P1)** | `/logistics/map` (MapLibre GL, 4 modes, parcel ID lookup/add/highlight, `"Simulated positions"`/`"Simulated data"`), `/inventory`, `/shipments` & `/orders` tabs | M1, M3 | Planned |
| **M6 (P2)** | `/approvals`, `/activity`, full written skeleton/empty/error states & worst-case stress fixture verification | M1, M3 | Planned |
| **E2E Track** | Opaque-box Playwright suite (Tiers 1–4) + `TEST_INFRA.md` + `TEST_READY.md` | M1, M3 | Planned |
| **M7** | Final Milestone: sequential Playwright Tiers 1–4 pass + Tier 5 adversarial hardening | M4, M5, M6, E2E | Planned |

## Pending: Optional / Post-Showcase

Vehicle animation along lanes (beyond simulated position updates) · baseline-plus-information in a human participant study · Scenario S3 definition · semantic (word-form) explanation check beyond numeric match.

## Dependencies

| Item | Needs |
|---|---|
| Live LLM mode | An OpenAI-compatible LLM provider API key (`LLM_API_KEY`) and model choice |
| Live Supabase mode | A Supabase project (`DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_JWT_SECRET`) |
| MapLibre map | A free OSM-based MapLibre vector/raster style URL (`VITE_MAP_STYLE_URL`) |
| Fonts and icons | IBM Plex Sans & IBM Plex Mono (open licence) and `lucide-react` |
| Deployment (if not local) | A backend host that supports one long-lived process and SSE |
| Evaluation (Part B) | External participants who did not build the system |

## Known limitations (by design)

- All operational data, parcel coordinates, vehicle positions, and executed actions are **simulated**.
- One product (`CU-450` in S1, `PV-220` in S2), single-product orders, no partial fulfilment.
- One backend worker; the event bus is in-process.
- One human editor per task; concurrent human edits are rejected by `expected_revision` check (`409`), not merged.
- The plan is recalculated in full after each change. Only investigation findings are reused.
- Cancelling an LLM call stops waiting for it; the provider may still complete it.
- A backend restart fails the active run; the human retries.
- The scripted agent is a labelled fallback and test tool; its runs are excluded from evaluation data.
- The information-display confound is uncontrolled in the human study unless the `baseline_info` condition is run with a third matched scenario (S3, not yet defined).
- Typed instructions need one extra click (**Apply**) before they take effect.

## Technical risks

| Risk | Effect | Mitigation |
|---|---|---|
| Stale-write guard bypassed | An old run overwrites a newer plan | Single `commit_run_output` write function; verified in `test_phase3_interruption.py` |
| Agent finishes before the human can interrupt | Key demo moment missed | Activity pacing (`AGENT_STEP_MIN_DURATION_MS`); rehearsal; interruption also works after plan |
| Interpreter misreads an instruction | Wrong constraint applied | Validation; draft-and-confirm card; `"From your message"` with Undo; direct controls |
| LLM outage or latency during showcase | Workflow stalls | Labelled `scripted` fallback on the same engine |
| LLM states figures not from tools | Loss of trust | Figures rendered from structured planner output; `explanation_check.py` numeric guard |
| More than one worker or serverless host | SSE events lost; cancellation fails | Single-worker rule; local demo setup |
| Supabase pooler mode incompatible with `asyncpg` | Prepared-statement errors | `statement_cache_size=0` configured in `app/db/session.py` |
| Schema drift between backend and frontend | Wrong data rendered silently | `src/api/types.ts` aligned with FastAPI OpenAPI schema |
| Low contrast on frosted glass surfaces | Unreadable badges or muted labels | Numerically verified WCAG AA tokens (`--human-ink`, `--warn-ink`, `#5C616B` on `--glass-bg*`) + solid fallbacks |

## Decision log

| Date | Decision | Reason |
|---|---|---|
| 2026-11-27 | Stack: FastAPI, React (Vite), Supabase | Team preference; long-lived Python process suits cancellation |
| 2026-11-27 | Task state and revisions in Postgres; run guard on every agent write | Makes interruption verifiable |
| 2026-11-27 | Planner reads constraints from the database | Human constraints cannot be dropped by the model |
| 2026-11-27 | Full replan plus diff, not partial recomputation | Simpler and honest; planner is fast |
| 2026-11-27 | Collaboration engine built before the LLM agent, using a scripted agent | Proves the riskiest feature deterministically; doubles as the demo fallback |
| 2026-11-27 | SSE with an in-process bus, one worker | Smallest reliable option |
| 2026-11-27 | Browser has no table access; Supabase client used for sign-in only | Keeps one write path and protects the approval gate |
| 2026-11-27 | D-008: Typed instructions are parsed to a draft and applied only on human confirmation | A misread message must not supersede a running agent; the model never applies a constraint |
| 2026-11-27 | D-009: Approvals bound to a SHA-256 hash of the proposed actions | Shows the human approved exactly what runs |
| 2026-11-27 | D-010: Explanation number check promoted to must-have in numeric form | Cheap enforcement of rule C1 on prose |
| 2026-11-27 | D-011: Baseline-plus-information condition added (optional in the human study) | Separates the effect of seeing the agent's work from the effect of interrupting it |
| 2026-11-27 | D-012: API-only comparison script is must-have | Gives an evaluation path without participants |
| 2026-11-27 | D-013: Scripted agent off by default; `AGENT_STEP_MIN_DURATION_MS` default 0 | No hidden stand-in for the model; no artificial delay in normal use |
| 2026-11-27 | D-014: Scenario S2 (Chennai) defined with hand-checked figures | The evaluation needs a matched second task |
| 2026-11-27 | D-015: Semantic tokens (`--human` `#D9480F`, `--agent` `#1F5FBF`, `--ok` `#1E7B4D`, `--warn` `#B26A00`, `--danger` `#B3261E`), no brand green, muted text `#5C616B` | Avoids a generic generated look and preserves WCAG AA contrast |
| 2026-11-27 | **D-016:** R1–R7 Showcase Overrides: 7-destination persistent sidebar shell (`/overview` landing + `/workspace` 12 components + `/logistics/map` + `/inventory` + `/shipments`/`/orders` + `/approvals` + `/activity` + Settings drawer); layered frosted glassmorphism (`#F6F7F9` canvas, `--glass-bg*` tokens, `prefers-reduced-transparency` fallback); WCAG AA `--human-ink` (`#BD3B09`) & `--warn-ink` (`#8F5300`) badge/CTA ink tokens; 4 collision-free transport mode palettes (`road`, `rail`, `air`, `sea`); 6 domain 3D logistics assets; Apple-style critically damped springs (`prefers-reduced-motion` gated); additive `parcels` & global governance/settings APIs | Approved stakeholder showcase direction while preserving all `C1`–`C13` invariants |
| 2026-11-27 | Dependency `lucide-react` | One consistent monochrome 1.75px icon set (rule C10) |
| 2026-11-27 | Dev dependency `aiosqlite` | Enables async SQLAlchemy integration tests without requiring Docker or a live Postgres instance |
| 2026-11-27 | Frontend UI dependencies (`motion`, `cmdk`, `sonner`, `vaul`, `@number-flow/react`, `recharts`, `three` + `@react-three/fiber`, `zustand`) | Critically damped springs (`motion`), `Cmd+K` parcel lookup (`cmdk`), non-blocking toast alerts (`sonner`), mobile gesture sheets (`vaul`), tabular metric transitions (`@number-flow/react`), overview 4-mode chart (`recharts`), interactive 3D showcase assets paired with isometric SVG map markers (`three`/`@react-three/fiber`), and ephemeral UI/highlight state only (`zustand`, zero server/task state) |
| 2026-11-27 | Docs verification summary (`DOCS_VERIFICATION.md`) | Resolved 19 backend-vs-docs discrepancies across all 12 existing docs and verified 0 diffs across the 8 shared `frontend-building/` and `override-docs-v2/docs/` specs via `diff -rq` |

*Add new rows above/below as milestones complete. Record every new dependency here with a one-line justification.*
