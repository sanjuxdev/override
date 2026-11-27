import asyncio
from datetime import datetime, timezone
from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.db.models import (
    AgentActivity,
    AgentQuestion,
    AgentRun,
    PlanVersion,
    Shipment,
    Task,
    TaskConstraint,
)
from app.services.agent.tools import (
    INVESTIGATION_TOOLS,
    build_question_choices,
    tool_generate_plan_options,
    tool_get_affected_orders,
    tool_get_inventory_availability,
    tool_get_shipment,
    tool_get_transfer_lanes,
)
from app.services.collaboration import (
    build_run_context,
    commit_run_output,
    compute_plan_changes,
)
from app.services.events import append_event


def render_template_explanation(plan_result: dict[str, Any]) -> str:
    """Deterministic explanation template built strictly from planner output."""
    options = plan_result.get("options", [])
    if not plan_result.get("has_compliant_option"):
        violations = options[0].get("violations", []) if options else []
        if violations:
            return (
                f"No compliant plan exists under the current constraints: "
                f"{violations[0]['message']} Please choose how to proceed."
            )
        return "No compliant plan exists under the current constraints."

    primary = options[0]
    m = primary["metrics"]
    total_orders = plan_result["demand"]["orders"]
    parts = [
        f"Option {primary['option_id']} covers {m['orders_on_time']} of {total_orders} orders on time "
        f"at a transfer cost of ₹{int(m['total_cost']):,}."
    ]
    if len(options) > 1:
        alt = options[1]
        am = alt["metrics"]
        parts.append(
            f"Option {alt['option_id']} covers {am['orders_on_time']} of {total_orders} orders "
            f"at ₹{int(am['total_cost']):,}."
        )
    for rel in plan_result.get("relaxations", []):
        parts.append(
            f"Full on-time coverage requires ₹{int(rel['required_value']):,} "
            f"(₹{int(rel['required_value'] - rel['current_value']):,} above current budget)."
        )
    return " ".join(parts)


async def execute_run_activity(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    task_id: str,
    run_id: str,
    base_revision: int,
    tool_name: str,
    tool_input: dict[str, Any],
    label: str,
    step_delay_ms: int,
    fn: Any,
) -> tuple[str, dict[str, Any], str]:
    """Record activity.started, optionally sleep, run tool, and commit activity.completed via run guard."""
    activity_id = str(uuid.uuid4())

    async def _start(session: AsyncSession, task: Task) -> list[dict[str, Any]]:
        act = AgentActivity(
            id=activity_id,
            run_id=run_id,
            task_id=task_id,
            tool=tool_name,
            input=tool_input,
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        session.add(act)
        await session.flush()
        ev = await append_event(
            session,
            task_id=task_id,
            event_type="activity.started",
            actor="agent",
            actor_id=None,
            revision=task.revision,
            run_id=run_id,
            payload={
                "activity_id": activity_id,
                "tool": tool_name,
                "input": tool_input,
                "label": label,
            },
        )
        return [ev]

    await commit_run_output(
        session_factory,
        task_id=task_id,
        run_id=run_id,
        base_revision=base_revision,
        write_fn=_start,
    )

    if step_delay_ms > 0:
        await asyncio.sleep(step_delay_ms / 1000.0)

    async with session_factory() as read_session:
        result, summary = await fn(read_session)

    async def _complete(session: AsyncSession, task: Task) -> list[dict[str, Any]]:
        act = await session.get(AgentActivity, activity_id)
        if act is not None:
            act.status = "completed"
            act.result = result
            act.summary = summary
            act.ended_at = datetime.now(timezone.utc)
        ev = await append_event(
            session,
            task_id=task_id,
            event_type="activity.completed",
            actor="agent",
            actor_id=None,
            revision=task.revision,
            run_id=run_id,
            payload={
                "activity_id": activity_id,
                "summary": summary,
                "result": result,
            },
        )
        return [ev]

    await commit_run_output(
        session_factory,
        task_id=task_id,
        run_id=run_id,
        base_revision=base_revision,
        write_fn=_complete,
    )
    return activity_id, result, summary


async def finalize_plan_or_question(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    task_id: str,
    run_id: str,
    base_revision: int,
    plan_result: dict[str, Any],
    explanation: str,
    explanation_source: str,
    question_prompt: str | None = None,
    stale_hours: int = 24,
) -> None:
    """Persist PlanVersion (and AgentQuestion if non-compliant), mark run completed & task awaiting_human."""
    async def _write(session: AsyncSession, task: Task) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        events: list[dict[str, Any]] = []

        # Mark investigation complete if all 4 investigation tools have completed findings
        done_tools = set(
            (
                await session.execute(
                    select(AgentActivity.tool).where(
                        AgentActivity.task_id == task_id,
                        AgentActivity.status == "completed",
                    )
                )
            )
            .scalars()
            .all()
        )
        if all(t in done_tools for t in INVESTIGATION_TOOLS):
            task.investigation_complete = True

        # Supersede previous current plan version
        prev_pv = (
            await session.execute(
                select(PlanVersion).where(
                    PlanVersion.task_id == task_id, PlanVersion.status == "current"
                )
            )
        ).scalar_one_or_none()

        max_ver = (
            await session.execute(
                select(func.coalesce(func.max(PlanVersion.version), 0)).where(
                    PlanVersion.task_id == task_id
                )
            )
        ).scalar_one()
        next_ver = int(max_ver) + 1

        active_constraints = (
            (
                await session.execute(
                    select(TaskConstraint)
                    .where(
                        TaskConstraint.task_id == task_id,
                        TaskConstraint.status == "active",
                    )
                    .order_by(TaskConstraint.created_at)
                )
            )
            .scalars()
            .all()
        )
        changes = compute_plan_changes(prev_pv, plan_result, active_constraints)

        if prev_pv is not None:
            prev_pv.status = "superseded"

        pv = PlanVersion(
            id=str(uuid.uuid4()),
            task_id=task_id,
            version=next_ver,
            task_revision=task.revision,
            run_id=run_id,
            constraint_ids=[c.id for c in active_constraints],
            result=plan_result,
            explanation=explanation,
            explanation_source=explanation_source,
            changes=changes,
            rejected_options=[],
            status="current",
            created_at=now,
        )
        session.add(pv)

        has_compliant = bool(plan_result.get("has_compliant_option"))
        if not has_compliant:
            choices = await build_question_choices(
                session, task.subject_shipment_id, stale_hours=stale_hours
            )
            prompt_text = question_prompt or explanation
            q = AgentQuestion(
                id=str(uuid.uuid4()),
                task_id=task_id,
                run_id=run_id,
                kind="no_compliant_option",
                prompt=prompt_text,
                choices=choices,
                status="open",
                created_at=now,
            )
            session.add(q)
            await session.flush()
            events.append(
                await append_event(
                    session,
                    task_id=task_id,
                    event_type="question.asked",
                    actor="agent",
                    actor_id=None,
                    revision=task.revision,
                    run_id=run_id,
                    payload={
                        "question": {
                            "id": q.id,
                            "kind": q.kind,
                            "prompt": q.prompt,
                            "choices": q.choices,
                            "status": q.status,
                        }
                    },
                )
            )

        events.append(
            await append_event(
                session,
                task_id=task_id,
                event_type="plan.published",
                actor="agent",
                actor_id=None,
                revision=task.revision,
                run_id=run_id,
                payload={
                    "version": next_ver,
                    "has_compliant_option": has_compliant,
                    "option_ids": [o["option_id"] for o in plan_result.get("options", [])],
                },
            )
        )

        run = await session.get(AgentRun, run_id)
        if run is not None:
            run.status = "completed"
            run.ended_at = now
        old_status = task.status
        task.active_run_id = None
        task.status = "awaiting_human"
        task.updated_at = now

        events.append(
            await append_event(
                session,
                task_id=task_id,
                event_type="run.completed",
                actor="system",
                actor_id=None,
                revision=task.revision,
                run_id=run_id,
                payload={"run_id": run_id, "reason": "completed"},
            )
        )
        events.append(
            await append_event(
                session,
                task_id=task_id,
                event_type="task.status_changed",
                actor="system",
                actor_id=None,
                revision=task.revision,
                run_id=run_id,
                payload={"from": old_status, "to": "awaiting_human", "reason": "run_completed"},
            )
        )
        return events

    await commit_run_output(
        session_factory,
        task_id=task_id,
        run_id=run_id,
        base_revision=base_revision,
        write_fn=_write,
    )


async def run_scripted_agent(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    task_id: str,
    run_id: str,
    settings: Settings,
) -> None:
    """Deterministic scripted agent for tests and labelled demo fallback."""
    if not settings.allow_scripted_agent:
        raise RuntimeError("Scripted agent cannot run when ALLOW_SCRIPTED_AGENT=false.")

    async with session_factory() as session:
        ctx = await build_run_context(session, task_id)
        run = await session.get(AgentRun, run_id)
        if run is None:
            return
        base_revision = run.base_revision
        task: Task = ctx["task"]
        shipment = await session.get(Shipment, task.subject_shipment_id)
        if shipment is None:
            raise RuntimeError(f"Shipment {task.subject_shipment_id} not found.")
        product_id = shipment.product_id
        dest_wh = shipment.destination_warehouse_id
        missing_tools: list[str] = ctx["missing_investigation_tools"]
        evidence_ids: list[str] = list(ctx["reused_activity_ids"])

    delay_ms = settings.agent_step_min_duration_ms
    stale_hours = settings.stale_inventory_hours

    if run.kind == "investigate":
        for tool_name in missing_tools:
            if tool_name == "get_shipment":
                aid, _, _ = await execute_run_activity(
                    session_factory,
                    task_id=task_id,
                    run_id=run_id,
                    base_revision=base_revision,
                    tool_name="get_shipment",
                    tool_input={"shipment_id": task.subject_shipment_id},
                    label=f"Checking shipment {task.subject_shipment_id}",
                    step_delay_ms=delay_ms,
                    fn=lambda s: tool_get_shipment(s, task.subject_shipment_id),
                )
                evidence_ids.append(aid)
            elif tool_name == "get_affected_orders":
                aid, _, _ = await execute_run_activity(
                    session_factory,
                    task_id=task_id,
                    run_id=run_id,
                    base_revision=base_revision,
                    tool_name="get_affected_orders",
                    tool_input={"shipment_id": task.subject_shipment_id},
                    label=f"Finding orders affected by {task.subject_shipment_id}",
                    step_delay_ms=delay_ms,
                    fn=lambda s: tool_get_affected_orders(s, task.subject_shipment_id),
                )
                evidence_ids.append(aid)
            elif tool_name == "get_inventory_availability":
                aid, _, _ = await execute_run_activity(
                    session_factory,
                    task_id=task_id,
                    run_id=run_id,
                    base_revision=base_revision,
                    tool_name="get_inventory_availability",
                    tool_input={"product_id": product_id},
                    label=f"Checking inventory availability for {product_id}",
                    step_delay_ms=delay_ms,
                    fn=lambda s: tool_get_inventory_availability(
                        s, product_id, stale_hours=stale_hours
                    ),
                )
                evidence_ids.append(aid)
            elif tool_name == "get_transfer_lanes":
                aid, _, _ = await execute_run_activity(
                    session_factory,
                    task_id=task_id,
                    run_id=run_id,
                    base_revision=base_revision,
                    tool_name="get_transfer_lanes",
                    tool_input={"to_warehouse_id": dest_wh},
                    label=f"Checking transfer lanes into {dest_wh}",
                    step_delay_ms=delay_ms,
                    fn=lambda s: tool_get_transfer_lanes(
                        s, dest_wh, product_id, stale_hours=stale_hours
                    ),
                )
                evidence_ids.append(aid)

    plan_aid, plan_result, _ = await execute_run_activity(
        session_factory,
        task_id=task_id,
        run_id=run_id,
        base_revision=base_revision,
        tool_name="generate_plan_options",
        tool_input={},
        label="Computing plan options against active constraints",
        step_delay_ms=delay_ms,
        fn=lambda s: tool_generate_plan_options(
            s, task_id, evidence_ids, stale_hours=stale_hours
        ),
    )

    explanation = render_template_explanation(plan_result)
    await finalize_plan_or_question(
        session_factory,
        task_id=task_id,
        run_id=run_id,
        base_revision=base_revision,
        plan_result=plan_result,
        explanation=explanation,
        explanation_source="template",
        stale_hours=stale_hours,
    )
