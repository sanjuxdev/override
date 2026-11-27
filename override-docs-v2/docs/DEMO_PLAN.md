# Demo Plan

A judge-facing demonstration of about six minutes. Every step is something the system must actually do. Nothing is mocked for the demo, with one labelled exception: if the language model is unavailable, the scripted agent can run in its place, and its label is on screen (section 7).

Related: [Data model: seed scenario](DATA_MODEL.md#7-seed-scenario) · [Design](DESIGN.md) · Evaluation plan (`override/override-docs-v2/docs/EVALUATION_PLAN.md`)

## 1. Before the demo

| Check | Detail |
|---|---|
| Reset | `POST /api/v1/admin/reset-demo` |
| Agent mode | `llm`. Confirm one full run works. Keep `scripted` ready as the labelled fallback (it starts only with `ALLOW_SCRIPTED_AGENT=true` in the demo environment file). |
| Pacing | The demo environment file sets `AGENT_STEP_MIN_DURATION_MS` (the default is 0) so each activity is visible for one to two seconds. Say it is demo pacing if asked. |
| Windows | Tab 1: baseline task page (`/workspace/:id`). Tab 2: OVERRIDE platform starting at `/overview` with 7-destination sidebar (`/overview`, `/workspace`, `/logistics/map`, `/inventory`, `/shipments` & `/orders`, `/approvals`, `/activity`) + Settings drawer. Both signed in as the operations manager. |
| Screen | Browser at 100% zoom, 1440px wide or more |
| Backup | A screen recording of a complete successful run, used only if the venue network fails, and announced as a recording if used |

## 2. Sequence

| # | Time | Presenter does | System does | On screen | Requirement shown |
|---|---|---|---|---|---|
| 1 | 0:00 | Signs in (lands on `/overview`), opens `/logistics/map` to frame the problem: `SHP-1001` (150 units to Bengaluru) is delayed, four orders depend on it, and parcels across all 4 transport modes (`Road / Truck`, `Rail`, `Air`, `Sea / Maritime`) are tracked with permanent `"Simulated data"` / `"Simulated positions"` labels. Looks up an existing parcel ID (e.g., `PCL-4001`) and adds a new parcel (`PCL-4099`) to show immediate map highlighting and panning. | `/overview` KPI snapshot + `/logistics/map` 4-mode markers + `POST /api/v1/parcels` immediate highlight | Glassmorphic `/overview`, 4-mode map with 3D assets, highlighted parcel card | Domain context & 4-mode map |
| 2 | 0:40 | **Baseline.** Sends: "Investigate the delay of SHP-1001 and recommend a plan." Points out the disabled input. | Agent runs to completion | "Working..." then a plan that gives Bengaluru's 50 units to Kaveri Retail and leaves Apex Motors short | Prompt-and-wait limitation |
| 3 | 1:20 | Says: "Apex is our contractual customer. I knew that the whole time, and I could not say it until now." Sends the reservation as a second message; does not wait for the result. | Second full cycle starts | Input disabled again | Rework cycle |
| 4 | 1:40 | **Switches to OVERRIDE.** Creates the same task. | Run 1 starts | Activity timeline filling: shipment retrieved, affected orders retrieved, checking inventory | Shared task, visible agent work |
| 5 | 2:00 | **Interrupts while the agent is working.** Adds constraint: reserve 100 units for Apex Motors at Bengaluru. | Revision 2. Run 1 superseded, its running activity discarded. Run 2 starts and reuses the earlier findings. | Intervention row in the human colour; run 1 struck through "Superseded"; run 2 "Reused from run 1" | **Real interruption; context preserved** |
| 6 | 2:30 | Reads the result aloud | Plan v1: reservation unmet by 50. Agent opens a question with choices built from data. | Question card: Mysuru lane (160 available, ₹40 per unit, 1 day), Chennai lane (40 available, ₹90 per unit, 2 days), wait for shipment | **Agent asks instead of guessing**; deterministic figures |
| 7 | 3:00 | Answers: Mysuru to Bengaluru, budget ₹4,800 | Revision 3. Replan. Plan v2 published. | Options A and B side by side; compliance rows; "What changed" from v1 | Constraint update; plan versioning |
| 8 | 3:30 | Explains the trade-off. Points to the relaxation line. | | "Full on-time coverage needs ₹6,000 (₹1,200 over your budget)". Option A: three of four orders on time. Option B: ₹2,000, one order on time. | **Transparency; the human decides the trade-off** |
| 9 | 4:00 | Opens the evidence for Option A | | Findings behind the figures; facts versus assumptions; "Simulated data" | Trust and evidence |
| 10 | 4:20 | Selects Option A | Approval request created | Approval dialog: one transfer, three allocations, one reschedule; before and after inventory | Recommendation is not yet an action |
| 11 | 4:40 | Approves | Execution service revalidates and applies in one transaction | Mysuru available 160 to 40; Bengaluru 50 to 0; lane turns solid on the map; three orders allocated, one delayed to Day 5; executed record with approver and time | **Human-in-the-loop control; audit** |
| 12 | 5:10 | Opens `/activity` & `/approvals` in the Governance section (plus task event timeline) | | Global audit trail, approval decision log, every intervention, run, and plan version in order | Auditability & governance |
| 13 | 5:30 | Closes with the relationship and the evaluation status | | Slide or README section | PS3, PS2, measurement |

## 3. Optional steps (only if time allows)

**Typed instruction.** At step 5, instead of the form, type "Reserve 100 units for Apex Motors, they have a contract." The draft card shows the structured constraint, the resolved warehouse and the feasibility line (100 requested, 50 available). The running agent is untouched until **Interrupt and apply** is pressed. This shows that the model reads the text but the human decides what takes effect.

**Invalidated approval.** Before step 11, add a small constraint change while the approval dialog is open. The dialog reports that the approval is no longer valid. This shows that an approval is bound to the exact plan the human saw.

## 4. What to say about how it works

Keep to statements the implementation supports:

- "When I change a constraint, the backend records it, marks the running agent work as superseded, and cancels it. Anything that old run tries to write afterwards is rejected by the database guard."
- "The agent did not start again. The shipment and order findings were reused. The plan itself was recalculated, and the screen shows what changed."
- "My constraints are rows in the database. The planner reads them directly, so the language model cannot forget one."
- "Every number on this screen comes from the inventory and planning services. The model writes the explanation, not the figures."
- "The agent has no tool that changes operational data. Only the execution service does, and only with my approval."
- "If I type an instruction, the system shows me how it read it. Nothing changes until I press Apply."
- "My approval is bound to a hash of the exact actions on the dialog. If they change, it will not execute."
- "If the agent's explanation mentions a figure that is not in the tool results, the system replaces it with a template and says so."

Do not say: "nothing is mocked" while the scripted agent is running, "real-time", "live tracking", "the AI optimises", "the agent only recomputes the affected parts", or any improvement figure that has not been measured.

## 5. How PS3 and PS2 appear together

| Moment | PS2 contribution | PS3 contribution |
|---|---|---|
| Step 6 | Availability and shortage calculation shows the reservation cannot be met | The agent asks the human rather than choosing |
| Step 7 | Budget caps the transfer at 120 units | The answer becomes constraints in the shared task |
| Step 8 | Options and the ₹6,000 relaxation are computed | The human sees the trade-off and decides |
| Step 11 | Stock and budget are revalidated | Nothing changes without approval |

## 6. Closing statement on evaluation

State what is true at the time of the demo. If no sessions have been run: "We have built a baseline with the same agent, data and planner, and defined the metrics and a scripted comparison. We have not yet collected results." If sessions have been run: give the sample size first, then the measured values, then one failure case.

## 7. Recovery

| Problem | Action |
|---|---|
| LLM provider slow or unavailable | Restart with `AGENT_MODE=scripted` and `ALLOW_SCRIPTED_AGENT=true`, reset, continue. Say so: the label "Scripted agent" is on screen. |
| Agent finishes before the interruption | Interrupt anyway from `awaiting_human`. The run is not superseded in this case, so describe it accurately, or reset and repeat step 4. |
| Draft card misreads the text | Press **Edit** or use the direct constraint control. Nothing was applied, so no run was lost. Mention that both paths produce the same structured constraint. |
| Event stream disconnects | Refresh the page. State is rebuilt from the database and the event log. |
| Anything else | Reset and restart from step 4. A reset takes a few seconds. |

## 8. Rehearsal checklist

- [ ] Three consecutive clean runs in LLM mode
- [ ] One clean run in scripted mode
- [ ] The interruption in step 5 performed successfully by the person presenting
- [ ] Final inventory figures match the data model
- [ ] Timing under six minutes
- [ ] Backup recording made from the current build
