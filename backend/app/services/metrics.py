from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.db.models import AgentRun, PlanVersion, Task, TaskEvent
from app.errors import DomainError
from app.services.collaboration import get_task_detail
from app.services.events import serialize_event

HUMAN_INPUT_EVENTS = {
    "message.human",
    "constraint.added",
    "constraint.updated",
    "constraint.removed",
    "question.answered",
    "plan.option_selected",
    "plan.option_rejected",
    "approval.approved",
    "approval.rejected",
}

INTERVENTION_EVENTS = {
    "constraint.added",
    "constraint.updated",
    "constraint.removed",
    "question.answered",
    "plan.option_rejected",
    "message.human",
}


async def compute_task_metrics(session: AsyncSession, task_id: str) -> dict[str, Any]:
    task = await session.get(Task, task_id)
    if task is None:
        raise DomainError(404, "not_found", f"Task '{task_id}' not found.")

    events = (
        (
            await session.execute(
                select(TaskEvent).where(TaskEvent.task_id == task_id).order_by(TaskEvent.seq)
            )
        )
        .scalars()
        .all()
    )
    runs = (
        (
            await session.execute(
                select(AgentRun).where(AgentRun.task_id == task_id).order_by(AgentRun.started_at)
            )
        )
        .scalars()
        .all()
    )
    current_pv = (
        await session.execute(
            select(PlanVersion).where(
                PlanVersion.task_id == task_id, PlanVersion.status == "current"
            )
        )
    ).scalar_one_or_none()

    created_ev = next((e for e in events if e.type == "task.created"), None)
    last_exec_ev = next(
        (e for e in reversed(events) if e.type == "action.executed"), None
    )
    completion_seconds: float | None = None
    if created_ev and last_exec_ev:
        completion_seconds = round(
            (last_exec_ev.created_at - created_ev.created_at).total_seconds(), 2
        )

    human_inputs = sum(1 for e in events if e.type in HUMAN_INPUT_EVENTS)
    interventions_during_run = sum(1 for e in events if e.type == "run.superseded")
    stale_results_discarded = sum(1 for e in events if e.type == "stale_result.discarded")
    explanations_rejected = sum(1 for e in events if e.type == "explanation.rejected")
    invalid_action_attempts = sum(
        1 for e in events if e.type in ("approval.invalidated", "action.failed")
    )

    findings_reused = 0
    for e in events:
        if e.type == "run.started":
            reused = e.payload.get("reused_activity_ids") or []
            findings_reused += len(reused)

    # Replanning latency: ms from each intervention event to the next plan.published or question.asked
    replanning_latency_ms: list[int] = []
    pending_intervention_ts = None
    for e in events:
        if e.type in INTERVENTION_EVENTS:
            pending_intervention_ts = e.created_at
        elif e.type in ("plan.published", "question.asked") and pending_intervention_ts is not None:
            ms = int((e.created_at - pending_intervention_ts).total_seconds() * 1000)
            replanning_latency_ms.append(max(0, ms))
            pending_intervention_ts = None

    # Rework cycles: completed plans published after run 1 without superseding an earlier run
    rework_cycles = sum(
        1 for r in runs[1:] if r.kind == "replan" and task.mode != "collaborative"
    )

    final_plan_compliant = bool(
        current_pv and current_pv.result.get("has_compliant_option")
    )

    return {
        "task_id": task_id,
        "mode": task.mode,
        "completed": task.status == "completed",
        "completion_seconds": completion_seconds,
        "human_inputs": human_inputs,
        "rework_cycles": rework_cycles,
        "interventions_during_run": interventions_during_run,
        "replanning_latency_ms": replanning_latency_ms,
        "final_plan_compliant": final_plan_compliant,
        "invalid_action_attempts": invalid_action_attempts,
        "stale_results_discarded": stale_results_discarded,
        "findings_reused": findings_reused,
        "explanations_rejected": explanations_rejected,
    }


async def export_task_record(
    session: AsyncSession, task_id: str, settings: Settings
) -> dict[str, Any]:
    task_detail = await get_task_detail(session, task_id)
    metrics = await compute_task_metrics(session, task_id)
    events = (
        (
            await session.execute(
                select(TaskEvent).where(TaskEvent.task_id == task_id).order_by(TaskEvent.seq)
            )
        )
        .scalars()
        .all()
    )
    return {
        "task": task_detail,
        "events": [serialize_event(ev) for ev in events],
        "metrics": metrics,
        "agent_mode": task_detail.get("agent_mode") or settings.agent_mode,
        "model": settings.llm_model,
        "step_min_duration_ms": settings.agent_step_min_duration_ms,
    }
