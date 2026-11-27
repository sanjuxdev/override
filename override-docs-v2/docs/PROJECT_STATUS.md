# Project Status

Living document. Update it at the end of every phase. Mark an item done only after its acceptance criteria in the [implementation plan](IMPLEMENTATION_PLAN.md) have been verified in the repository.

**Last updated:** 2026-11-27
**Overall state:** Core backend implemented and verified (26/26 pytest passing against async SQLite + fake LLM). Frontend, live Supabase Postgres/Auth, and live LLM rehearsal pending.

## Summary

| Area | State |
|---|---|
| Documentation set | Complete (revision 2) |
| Backend | Core phases 0–5, 7-backend implemented and tested (26/26 pytest) |
| Frontend | Not started (Phase 6) |
| Database schema and seed | Implemented (`schema.sql`, `apply_schema.py`, `seed.py` for S1 & S2); awaiting live Supabase connection |
| Evaluation | Metrics, export, and `compare.py` implemented; no live LLM evaluation run yet |

## Completed

| Item | Verified by |
|---|---|
| README and eleven documents in `docs/` | Cross-checked for consistent terms, figures and links on 2026-11-27 |
| Technology stack agreed: FastAPI, React, Supabase | Team decision |
| Revision 2 of the documents: draft-and-confirm for typed text, payload-hash approvals, explanation check as must-have, baseline-plus-information condition, scripted comparison script, scenario S2 defined, scripted agent off by default, frontend design rules | Compared against an independent second plan; decisions D-008 to D-014 below |

## In progress

*Nothing.*

## Blocked

*Nothing. See "Open questions" for decisions that will block later phases.*

## Pending: demo-critical

| Phase | Item | State |
|---|---|---|
| 0 | Repository, backend and frontend skeletons | Pending |
| 0 | Supabase project, Auth user, token verification | Pending |
| 1 | `schema.sql` for all tables, RLS enabled | Pending |
| 1 | Seed scenarios S1 and S2 and demo reset | Pending |
| 1 | S2 planner results verified by tests (hand-worked in the data model) | Pending |
| 1 | `GET /operations/snapshot` | Pending |
| 2 | Inventory service with tests | Pending |
| 2 | Planning service matching all expected results | Pending |
| 3 | Event log and SSE stream with replay | Pending |
| 3 | Task state machine and revisions | Pending |
| 3 | Runner, run guard, scripted agent | Pending |
| 3 | Interventions that supersede runs; findings reuse | Pending |
| 3 | Plan versions with changes; agent questions | Pending |
| 4 | LLM orchestrator and instruction interpreter (draft endpoint) | Pending |
| 4 | Explanation number check | Pending |
| 5 | Approval, invalidation, execution | Pending |
| 6 | Workspace: map, inventory, timeline, constraints, plan, question, approval | Pending |
| 7 | Baseline and baseline-plus-information modes, metrics endpoint | Pending |
| 7 | Scripted comparison script | Pending |
| 8 | Rehearsals and evaluation sessions | Pending |

## Pending: can be postponed

Vehicle animation · `customer_priority` and `exclude_warehouse` controls in the UI · what-if drawer · constraint editing · pause and resume · viewer role · trust probe cards · baseline-plus-information in the human study · semantic explanation check.

## Dependencies

| Item | Needs |
|---|---|
| Phase 4 | An LLM provider account, model choice and API key |
| Phase 0 | A Supabase project |
| Phase 6 map | A MapLibre style URL with acceptable usage terms |
| Phase 6 fonts and icons | IBM Plex (open licence) and `lucide-react` |
| Deployment (if not local) | A backend host that supports one long-lived process and SSE |
| Evaluation | Participants who did not build the system |

## Known limitations (by design)

- All operational data and all executed actions are simulated.
- One product, single-product orders, no partial fulfilment.
- One backend worker; the event bus is in-process.
- One human editor per task; concurrent human edits are rejected by revision check, not merged.
- The plan is recalculated in full after each change. Only investigation findings are reused.
- Cancelling an LLM call stops waiting for it; the provider may still complete it.
- A backend restart fails the active run; the human retries.
- Desktop layout only.
- The scripted agent is a labelled fallback and test tool; its runs are not evaluation data.
- The information-display confound is uncontrolled in the human study unless the baseline-plus-information condition is run (needs about 12 participants and a third matched scenario, not yet defined).
- Typed instructions need one extra click (Apply) before they take effect.

## Technical risks

| Risk | Effect on the PS3 core | Mitigation |
|---|---|---|
| Stale-write guard implemented incorrectly or bypassed | An old run overwrites a newer plan; interruption is not trustworthy | Single write function; dedicated test that forces a late write |
| Agent finishes before the human can interrupt | The key demo moment is not visible | Activity pacing; rehearsal; interruption also works after the plan |
| Interpreter misreads an instruction | A wrong constraint is applied | Validation; typed text is only a draft that the human confirms; "From your message" with undo; direct controls as the primary path |
| LLM outage or latency during the demo | Workflow stalls | Scripted mode on the same engine |
| LLM states figures not from tools | Loss of trust | Figures rendered from structured data; prompt rule; optional number check |
| More than one worker or a serverless host | Events are lost; cancellation fails | Documented single-worker rule; local demo |
| Supabase pooler mode incompatible with `asyncpg` | Connection errors | Use direct or session-mode connection |
| Time spent on the map and visuals | The collaboration engine is unfinished | Phase order; "never drop" list |
| Schema drift between backend and frontend | Wrong data shown silently | Generated TypeScript types |
| Thin AI contribution: the planner does the real work and the model mostly orders tools, writes prose and drafts constraints | Judges ask what the AI actually does | Prepared answer: the model decides which evidence to gather, reads typed context into structured constraints, explains trade-offs under a number check, and asks when no option fits. The comparison script measures what that adds. |
| Evaluation never run | No evidence of improvement | Comparison script needs no participants; reporting rules in the evaluation plan |
| Generated-template look | Interface reads as an AI product | Banned-pattern list and review checklist in the design document |

## Open questions

| # | Question | Needed by |
|---|---|---|
| Q1 | Which LLM provider and model? | Phase 4 |
| Q2 | Local demo only, or hosted? If hosted, where does the backend run? | Phase 8 |
| Q3 | Are the scenario figures (stock, orders, ₹40 per unit, ₹4,800 budget) acceptable? | Phase 1 |
| Q4 | Is the rule "transfers are evaluated only on lanes the human allows" acceptable? | Phase 2 |
| Q5 | How much time and how many people are available? This decides what is postponed. | Now |
| Q6 | Who can take part in evaluation sessions? | Phase 8 |
| Q7 | Is a light theme acceptable? | Phase 6 |
| Q8 | Is a third matched scenario (S3) wanted so the three-condition human study can run? | Phase 8 |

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
| 2026-11-27 | D-015: Frontend design rules: banned-pattern list, two radii, 4px grid, Lucide icons, no brand green, muted text `#5C616B` | Avoids a generic generated look; the lighter grey fails AA contrast |
| 2026-11-27 | Dependency `lucide-react` | One consistent monochrome icon set (rule C10) |
| 2026-11-27 | Dev dependency `aiosqlite` | Enables async SQLAlchemy integration tests without requiring Docker or a live Postgres instance |

*Add new rows below. Record every new dependency here with a one-line justification.*
