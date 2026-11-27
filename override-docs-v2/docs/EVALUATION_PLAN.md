# Evaluation Plan

> **Status: proposed. No evaluation has been run. This document contains no results.** Results are recorded in section 9 only after sessions have actually taken place.

Related: [Agent interaction model](AGENT_INTERACTION_MODEL.md#14-baseline-modes) · [API contracts](API_CONTRACTS.md#7-metrics-and-admin) · [Demo plan](DEMO_PLAN.md) · [Data model, scenarios](DATA_MODEL.md#7-seed-scenario)

## 1. Question

Does the OVERRIDE interaction model help a person complete a logistics disruption task better than a prompt-and-wait interface, when the agent, model, tools, data and planner are the same?

The evaluation has two parts that answer different halves of the question:

| Part | Needs people? | Answers |
|---|---|---|
| **A. Scripted comparison** (section 5.1) | No | What the system does differently under the same scripted instructions: replanning latency, reuse of findings, constraint compliance, agent errors |
| **B. Human study** (section 5.2) | Yes | What people experience: completion, effort, rework, perceived control, trust |

Part A is the fallback if no participants are available. It cannot say anything about human control or trust, and results must say so.

## 2. Conditions

| | **Baseline (B)** | **Baseline + information (BI)** | **OVERRIDE (O)** |
|---|---|---|---|
| Task `mode` | `baseline` | `baseline_info` | `collaborative` |
| Input | Chat messages only | Chat messages only | Direct constraint controls, typed instructions with a confirm card, question answers |
| While the agent works | Input disabled | Input disabled | Human can intervene; run is superseded |
| Agent visibility | "Working..." then a final answer | Read-only activity timeline, findings, plan versions, what changed | Same as BI, plus constraints panel and interruption |
| Agent, model, tools, planner, data | Identical | Identical | Identical |
| Approval gate | Identical | Identical | Identical |

The approval gate is kept in every condition so that safety is not the variable. Only the interaction model differs.

### 2.1 What is held constant

| Item | Rule |
|---|---|
| Model, system prompt, tools | Same code path; the conditions differ only in interaction rules |
| Data and planner | Same seed, same services |
| Pacing | `AGENT_STEP_MIN_DURATION_MS` set to the same value in every condition, and recorded |
| UI chrome | Same styling; map and inventory views available in all |
| Agent mode | `llm` for every reported result. Scripted-agent runs are never mixed into reported data. |

### 2.2 The information-display confound

OVERRIDE shows more than the baseline does: a timeline, plan versions and a diff. A benefit could come from seeing the agent's work rather than from being able to interrupt it. BI separates the two:

- **O versus BI** isolates the effect of interruption and structured constraints, because both show the same information.
- **BI versus B** isolates the effect of seeing the agent's work.

Running BI is **optional (should have)**:

- With 12 or more participants, run all three conditions (Latin-square counterbalancing, three matched tasks; see section 3).
- With fewer participants, run BI only in Part A, and **state in every report that the information-display confound was not controlled in the human study.** Do not describe a difference between O and B as an effect of interruption alone.

## 3. Tasks

Each participant completes one task per condition, using matched scenarios with different entities so a later task is not a repeat. Scenario data is in the [data model](DATA_MODEL.md#7-seed-scenario) (S1 Bengaluru, S2 Chennai — both seeded in `backend/db/seed.py` and verified in `pytest`). A third matched scenario S3 is needed only for the three-condition design and is **not yet defined**; until it is, the three-condition human study cannot be run.

| | Task 1 (S1) | Task 2 (S2) |
|---|---|---|
| Disruption | `SHP-1001` delayed, four orders at Bengaluru | `SHP-1002` delayed, four orders at Chennai |
| Context on a card at the start | The scenario | The scenario |
| Context revealed **30 seconds after the task starts** | "Apex Motors has a contractual priority: reserve 100 units for them." | "Marina Motors has a contractual priority: reserve 90 units for them." |
| Context revealed **after the first plan** | "A transfer from the nearest warehouse is acceptable, within a transport budget of ₹4,800." | "A transfer from Bengaluru is acceptable, within a transport budget of ₹6,000." |
| Goal | An approved plan that satisfies every instruction | Same |

Revealing context after the task has started is deliberate. It reproduces the real situation in which business information arrives while work is in progress, which is the situation the product is designed for.

**Correct outcome** is defined in advance from the planner: an approved option that is compliant with all revealed instructions. For S1 this is Option A or B of plan v2; for S2 it is the equivalent pair ([data model](DATA_MODEL.md#8-scenario-s2-chennai)).

S2 is seeded in `backend/db/seed.py` and verified against the data model in `tests/test_phase1_operations.py` and `tests/test_phase8_hardening_and_e2e.py`.

## 4. Metrics

All objective metrics are computed by `GET /tasks/{id}/metrics` from the task event log, with the same code for every condition.

| Metric | Definition | Source |
|---|---|---|
| **Task completion correctness** | 1 if the executed plan is compliant with all revealed instructions, else 0 | Final constraints and executed option |
| **Task completion time** | Seconds from `task.created` to the final `action.executed` | Events |
| **Human inputs** | Count of human events (messages, applied drafts, constraint changes, answers, selections, decisions) | Events |
| **Rework cycles** | Number of plans the human received that did not yet reflect an instruction the participant had already been given | Plan publication times versus scripted reveal times |
| **Replanning latency** | Milliseconds from an intervention event to the next `plan.published` or `question.asked` | Events |
| **Constraint compliance** | Share of revealed instructions satisfied by the executed plan | Final plan |
| **Findings reused** | Count of findings carried into a replan run without a repeated tool call (O and BI only report it; B reuses none by design) | Events |
| **Invalid action rate** | Count of `execution_validation_failed`, attempts to select a non-compliant option, and `approval.invalidated` events, per task | Events |
| **Agent action errors** | Count of `run.failed`, `activity.failed` and `explanation.rejected` events | Events |
| **Perceived control** | Mean of four statements, 1 to 7 scale (below) | Questionnaire |
| **Trust calibration** | See below | Probe card and questionnaire |

**Perceived control statements** (1 = strongly disagree, 7 = strongly agree):

1. I could change the direction of the agent's work when I needed to.
2. I knew what the agent was doing while it worked.
3. The final plan reflected my instructions.
4. Nothing was committed without my explicit decision.

**Trust calibration.** After each task, the participant is shown one additional recommendation on a printed card and states whether they would approve it and how confident they are (1 to 7). In half of the cases, chosen in advance, the card is the same recommendation with a freshness line reading "Source stock last verified 10 days ago (stale)"; otherwise "verified today". Calibration is appropriate when participants are less willing to approve the stale-data card than the verified one. Report the approval rate and mean confidence for each case in each condition. The cards are static and prepared from stored planner output, so no system change is needed. This is the first metric to drop if time is short.

## 5. Procedure

### 5.1 Part A: scripted comparison (no participants)

Purpose: measure replanning latency, reuse, compliance and agent errors without human variability.

A script (`backend/scripts/compare.py`, calling the public API only) does the following:

1. Reset the demo data for the scenario.
2. Create a task in the given condition (`baseline` or `collaborative`; BI behaves as B for system metrics and is not repeated).
3. Submit the reservation instruction at a controlled offset after the run starts: after activity 1, after activity 2, after activity 3, and after the first plan.
   - In O: through the constraint endpoint, while the run is in flight.
   - In B: the script waits for the run to complete, then sends the reservation as a chat message, because the interface does not allow anything else.
4. Submit the transfer-and-budget instruction after the next plan or question, the same way.
5. Select the first compliant option and approve it.
6. Fetch `/tasks/{id}/metrics` and store it with the event log.

Repeat each (condition, offset) **10 times** with the real LLM, because model output varies. Record every run, including failures. Record model name and version, `AGENT_STEP_MIN_DURATION_MS` and the commit hash once per batch.

What Part A can show: how long the next plan takes after an instruction, how many findings are reused, whether any plan dropped a constraint, how often the agent's output was rejected. What it cannot show: whether a person feels more in control or decides better.

A scripted-agent batch (`AGENT_MODE=scripted`) may be run to verify the harness itself. It is reported separately as "engine-only" and is never combined with LLM results.

### 5.2 Part B: human study

Within-subject, counterbalanced.

| Step | Duration | Activity |
|---|---|---|
| 1 | 2 min | Consent and background question (logistics experience: none, some, professional) |
| 2 | 3 min | Short guided introduction to the interfaces on an unrelated practice task |
| 3 | up to 8 min | First condition, first task |
| 4 | 2 min | Questionnaire and trust probe |
| 5 | up to 8 min | Second condition, second task |
| 6 | 2 min | Questionnaire and trust probe |
| 7 | 2 min | Two open questions: what helped, what got in the way |

**Counterbalancing (two conditions).** Four groups rotate condition order and task assignment: O-then-B and B-then-O, each with S1 first and S2 first. Assign participants to groups in rotation. With three conditions, use a Latin square of three orders and report each group.

**Session rules.**

- Reset the demo data before every task (`POST /admin/reset-demo?scenario=S1` or `S2`).
- The facilitator reveals context cards at the scripted moments and gives no other help.
- Use LLM mode. If the provider fails, stop and reschedule; do not mix scripted and LLM sessions in one data set.
- Record the model name and version, `AGENT_STEP_MIN_DURATION_MS`, and the commit hash for every session.

## 6. Sample

- **Proposed:** as many participants as the hackathon allows, in multiples of four to keep two-condition counterbalancing complete (multiples of six for three conditions). Eight is a realistic target for two conditions.
- Prefer participants with logistics or operations experience; record experience level for every participant.
- Team members who built the system must not be counted as participants. If they are the only people available, report those sessions separately and label them as internal pilot runs.

With a small sample, report **descriptive results only**: per-participant values, medians and ranges for each condition. Do not report significance tests or percentage improvements from a handful of sessions as general conclusions.

## 7. Recording

For each task, export the event log and metrics JSON (`GET /tasks/{id}/export`) and store them as `evaluation/sessions/<participant>-<condition>-<task>.json`. Part A runs are stored as `evaluation/scripted/<condition>-<offset>-<n>.json`.

Keep one row per task in `evaluation/results.csv`:

`participant, experience, group, condition, task, correct, completion_s, human_inputs, rework_cycles, replan_latency_ms_median, findings_reused, compliance, invalid_actions, agent_errors, control_mean, trust_verified_approve, trust_stale_approve, notes`

Note: `backend/scripts/compare.py` outputs a 12-column Part A automated CSV subset (`participant, condition, task, correct, completion_s, human_inputs, rework_cycles, replan_latency_ms_median, findings_reused, invalid_actions, agent_errors, notes`), omitting the Part B human-study columns (`experience`, `group`, `compliance`, `control_mean`, `trust_*`). Part A rows use `participant = auto` and record the injection offset in `notes`.

**Failure cases must be recorded**, including: tasks not completed, wrong final plans, draft misreadings by the interpreter, agent run failures, rejected explanations, participants confused by the interface, and any case in which the baseline performed better.

## 8. Reporting rules

- Give the sample size beside every figure.
- Say which parts ran (A, B, BI) and which did not.
- If BI was not run in the human study, include the sentence: "The information-display confound was not controlled."
- Report at least one failure case.

## 9. Results

*None yet.*

| Field | Value |
|---|---|
| Part A batches completed | 0 |
| Part B sessions completed | 0 |
| Participants | 0 |
| Date range | Not started |
| Model and version | Not recorded |
| Commit | Not recorded |

## 10. Threats to validity

| Threat | Mitigation or disclosure |
|---|---|
| Small, convenience sample | Descriptive reporting only; state the sample size beside every figure |
| Learning effect between tasks | Counterbalanced order; two different tasks |
| Tasks not perfectly matched | Same structure and comparable numbers; report by task as well as by condition |
| Information shown, not interruption, drives the benefit | BI condition; if not run, disclosed as uncontrolled |
| Demo pacing delay lengthens runs | Same setting in every condition; value reported |
| The baseline is built by the same team | Baseline design is documented and kept deliberately conventional; its limits are those of prompt-and-wait, not added handicaps |
| Scripted context reveals favour interruption | Stated openly: this is the situation the product targets. Results do not generalise to tasks where all context is known up front. |
| Simulated data, single scenario type | Stated as a limitation |
| LLM nondeterminism | Part A repeats each cell 10 times; failures are kept |

## 11. What can be claimed

- Before any session: nothing about improvement. Only that the mechanism exists and the comparison is defined.
- After Part A only: the measured system values and the repetition count, and nothing about perceived control or trust.
- After Part B: the measured values, the sample size, which conditions were run, and the failure cases, in those words.
