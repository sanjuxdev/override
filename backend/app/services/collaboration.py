from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any
import uuid

from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.db.models import (
    AgentActivity,
    AgentQuestion,
    AgentRun,
    Approval,
    Customer,
    CustomerOrder,
    PlanVersion,
    Shipment,
    Task,
    TaskConstraint,
    TaskEvent,
)
from app.errors import DomainError
from app.schemas.constraints import ActiveConstraint, ConstraintSpec
from app.schemas.tasks import ControlAction, TaskMode, TaskStatus
from app.services.agent.tools import INVESTIGATION_TOOLS, build_question_choices
from app.services.events import append_event, event_bus, serialize_event
from app.services.inventory import (
    load_affected_orders,
    load_inventory_availability,
    load_shipment,
    load_transfer_lanes,
)
from app.services.planning import generate_plan_result

_constraint_adapter = TypeAdapter(ConstraintSpec)


class StaleRunError(Exception):
    """Raised when a superseded or cancelled run attempts to write task output."""


ALLOWED_STATUS_TRANSITIONS: dict[str, set[str]] = {
    "active": {"active", "awaiting_human", "paused", "failed", "cancelled"},
    "paused": {"active", "cancelled"},
    "awaiting_human": {"active", "awaiting_approval", "cancelled"},
    "awaiting_approval": {"active", "executing", "cancelled"},
    "executing": {"completed", "awaiting_human"},
    "failed": {"active"},
    "completed": set(),
    "cancelled": set(),
}


def validate_transition(from_status: str, to_status: str) -> None:
    if to_status not in ALLOWED_STATUS_TRANSITIONS.get(from_status, set()):
        raise DomainError(
            409,
            "invalid_transition",
            f"Cannot transition task from '{from_status}' to '{to_status}'.",
        )


def validate_constraint_spec(c_type: str, params: dict[str, Any]) -> dict[str, Any]:
    try:
        parsed = _constraint_adapter.validate_python({"type": c_type, "params": params})
    except Exception as exc:
        raise DomainError(400, "validation_error", f"Invalid constraint: {exc}") from exc
    return parsed.params.model_dump()


async def validate_constraint_references(
    session: AsyncSession, c_type: str, params: dict[str, Any]
) -> None:
    """Ensure referenced operational IDs exist in the database."""
    if c_type == "reserve_stock":
        if await session.get(Customer, params["customer_id"]) is None:
            raise DomainError(400, "validation_error", f"Unknown customer_id '{params['customer_id']}'.")
        from app.db.models import Product, Warehouse

        if await session.get(Product, params["product_id"]) is None:
            raise DomainError(400, "validation_error", f"Unknown product_id '{params['product_id']}'.")
        if await session.get(Warehouse, params["warehouse_id"]) is None:
            raise DomainError(400, "validation_error", f"Unknown warehouse_id '{params['warehouse_id']}'.")
    elif c_type == "allow_transfer":
        from app.db.models import Warehouse

        for key in ("from_warehouse_id", "to_warehouse_id"):
            if await session.get(Warehouse, params[key]) is None:
                raise DomainError(400, "validation_error", f"Unknown warehouse '{params[key]}'.")
    elif c_type == "exclude_warehouse":
        from app.db.models import Warehouse

        if await session.get(Warehouse, params["warehouse_id"]) is None:
            raise DomainError(400, "validation_error", f"Unknown warehouse_id '{params['warehouse_id']}'.")
    elif c_type == "customer_priority":
        if await session.get(Customer, params["customer_id"]) is None:
            raise DomainError(400, "validation_error", f"Unknown customer_id '{params['customer_id']}'.")


async def lock_task_for_update(session: AsyncSession, task_id: str) -> Task:
    stmt = select(Task).where(Task.id == task_id).with_for_update()
    task = (await session.execute(stmt)).scalar_one_or_none()
    if task is None:
        raise DomainError(404, "not_found", f"Task '{task_id}' not found.")
    return task


async def commit_run_output(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    task_id: str,
    run_id: str,
    base_revision: int,
    write_fn: Callable[[AsyncSession, Task], Awaitable[list[dict[str, Any]]]],
) -> None:
    """Single guarded write path for all agent run outputs (Rule C6)."""
    events_to_publish: list[dict[str, Any]] = []
    stale = False

    async with session_factory() as session:
        async with session.begin():
            task = await lock_task_for_update(session, task_id)
            if task.active_run_id != run_id or task.revision != base_revision:
                stale_ev = await append_event(
                    session,
                    task_id=task_id,
                    event_type="stale_result.discarded",
                    actor="system",
                    actor_id=None,
                    revision=task.revision,
                    run_id=run_id,
                    payload={"run_id": run_id, "attempted_base_revision": base_revision},
                )
                events_to_publish.append(stale_ev)
                stale = True
            else:
                events_to_publish = await write_fn(session, task)

    event_bus.publish_many(task_id, events_to_publish)
    if stale:
        raise StaleRunError(f"Run {run_id} is stale (base_revision={base_revision}).")


def compute_plan_changes(
    prev_plan: PlanVersion | None,
    new_result: dict[str, Any],
    active_constraints: list[TaskConstraint],
) -> dict[str, Any] | None:
    if prev_plan is None:
        return None
    prev_cids = set(prev_plan.constraint_ids or [])
    curr_cids = {c.id for c in active_constraints}
    prev_opts = {o["option_id"]: o for o in prev_plan.result.get("options", [])}
    curr_opts = {o["option_id"]: o for o in new_result.get("options", [])}

    def order_outcomes(plan_res: dict[str, Any]) -> dict[str, str]:
        opts = plan_res.get("options", [])
        if not opts:
            return {}
        primary = opts[0]
        outcomes: dict[str, str] = {}
        for a in primary.get("allocations", []):
            outcomes[a["order_id"]] = "on_time" if a.get("on_time") else "allocated"
        for u in primary.get("unfulfilled", []):
            outcomes[u["order_id"]] = "delayed"
        return outcomes

    prev_orders = order_outcomes(prev_plan.result)
    curr_orders = order_outcomes(new_result)
    order_diffs = []
    for oid in sorted(set(prev_orders) | set(curr_orders)):
        b = prev_orders.get(oid, "unfulfilled")
        a = curr_orders.get(oid, "unfulfilled")
        if b != a:
            order_diffs.append({"order_id": oid, "before": b, "after": a})

    return {
        "constraints_added": sorted(curr_cids - prev_cids),
        "constraints_removed": sorted(prev_cids - curr_cids),
        "options_added": sorted(set(curr_opts) - set(prev_opts)),
        "options_removed": sorted(set(prev_opts) - set(curr_opts)),
        "orders": order_diffs,
    }


async def build_run_context(session: AsyncSession, task_id: str) -> dict[str, Any]:
    """Load complete task context from the database (section 11 of interaction model)."""
    task = await session.get(Task, task_id)
    if task is None:
        raise DomainError(404, "not_found", f"Task '{task_id}' not found.")

    constraints = (
        await session.execute(
            select(TaskConstraint)
            .where(TaskConstraint.task_id == task_id, TaskConstraint.status == "active")
            .order_by(TaskConstraint.created_at)
        )
    ).scalars().all()

    completed_activities = (
        await session.execute(
            select(AgentActivity)
            .where(AgentActivity.task_id == task_id, AgentActivity.status == "completed")
            .order_by(AgentActivity.started_at)
        )
    ).scalars().all()

    findings_by_tool: dict[str, AgentActivity] = {}
    for act in completed_activities:
        findings_by_tool[act.tool] = act

    missing_investigation = [t for t in INVESTIGATION_TOOLS if t not in findings_by_tool]

    current_plan = (
        await session.execute(
            select(PlanVersion)
            .where(PlanVersion.task_id == task_id, PlanVersion.status == "current")
        )
    ).scalar_one_or_none()

    questions = (
        await session.execute(
            select(AgentQuestion)
            .where(AgentQuestion.task_id == task_id)
            .order_by(AgentQuestion.created_at)
        )
    ).scalars().all()

    events = (
        await session.execute(
            select(TaskEvent).where(TaskEvent.task_id == task_id).order_by(TaskEvent.seq)
        )
    ).scalars().all()

    return {
        "task": task,
        "constraints": constraints,
        "findings_by_tool": findings_by_tool,
        "missing_investigation_tools": missing_investigation,
        "reused_activity_ids": [a.id for a in findings_by_tool.values()],
        "current_plan": current_plan,
        "questions": questions,
        "events": events,
    }


async def create_task(
    session: AsyncSession,
    *,
    title: str,
    goal: str,
    subject_shipment_id: str,
    mode: TaskMode,
    user_id: str,
    settings: Settings,
) -> tuple[Task, AgentRun, list[dict[str, Any]]]:
    shipment = await session.get(Shipment, subject_shipment_id)
    if shipment is None:
        raise DomainError(404, "not_found", f"Shipment '{subject_shipment_id}' not found.")

    agent_mode = settings.agent_mode
    if agent_mode == "scripted" and not settings.allow_scripted_agent:
        raise DomainError(
            500,
            "internal_error",
            "Scripted agent mode is disabled (ALLOW_SCRIPTED_AGENT=false).",
        )

    now = datetime.now(timezone.utc)
    task_id = str(uuid.uuid4())
    run_id = str(uuid.uuid4())

    task = Task(
        id=task_id,
        title=title,
        goal=goal,
        subject_shipment_id=subject_shipment_id,
        mode=mode.value,
        status=TaskStatus.active.value,
        revision=1,
        active_run_id=run_id,
        investigation_complete=False,
        created_by=user_id,
        created_at=now,
        updated_at=now,
    )
    run = AgentRun(
        id=run_id,
        task_id=task_id,
        kind="investigate",
        base_revision=1,
        status="running",
        trigger={"event_type": "task.created"},
        agent_mode=agent_mode,
        started_at=now,
    )
    session.add(task)
    await session.flush()
    session.add(run)
    await session.flush()

    ev1 = await append_event(
        session,
        task_id=task_id,
        event_type="task.created",
        actor="human",
        actor_id=user_id,
        revision=1,
        run_id=None,
        payload={"title": title, "goal": goal, "mode": mode.value},
    )
    ev2 = await append_event(
        session,
        task_id=task_id,
        event_type="run.started",
        actor="system",
        actor_id=None,
        revision=1,
        run_id=run_id,
        payload={
            "run_id": run_id,
            "kind": "investigate",
            "base_revision": 1,
            "agent_mode": agent_mode,
            "reused_activity_ids": [],
        },
    )
    return task, run, [ev1, ev2]


async def _supersede_and_start_next_run(
    session: AsyncSession,
    *,
    task: Task,
    reason_event_type: str,
    reason_seq: int,
    settings: Settings,
) -> tuple[str | None, str, str | None, list[dict[str, Any]]]:
    """Steps 4-7 of section 5.1: supersede active run, invalidate dependents, create next run."""
    now = datetime.now(timezone.utc)
    events: list[dict[str, Any]] = []
    superseded_run_id: str | None = None
    invalidated_approval_id: str | None = None

    if task.active_run_id is not None:
        old_run = await session.get(AgentRun, task.active_run_id)
        if old_run is not None and old_run.status == "running":
            superseded_run_id = old_run.id
            old_run.status = "superseded"
            old_run.ended_at = now
            events.append(
                await append_event(
                    session,
                    task_id=task.id,
                    event_type="run.superseded",
                    actor="system",
                    actor_id=None,
                    revision=task.revision,
                    run_id=old_run.id,
                    payload={
                        "run_id": old_run.id,
                        "reason": reason_event_type,
                        "by_event_seq": reason_seq,
                    },
                )
            )
            running_acts = (
                await session.execute(
                    select(AgentActivity).where(
                        AgentActivity.run_id == old_run.id,
                        AgentActivity.status == "running",
                    )
                )
            ).scalars().all()
            for act in running_acts:
                act.status = "discarded"
                act.ended_at = now
                events.append(
                    await append_event(
                        session,
                        task_id=task.id,
                        event_type="activity.discarded",
                        actor="system",
                        actor_id=None,
                        revision=task.revision,
                        run_id=old_run.id,
                        payload={"activity_id": act.id, "reason": reason_event_type},
                    )
                )

    pending_approvals = (
        await session.execute(
            select(Approval).where(Approval.task_id == task.id, Approval.status == "pending")
        )
    ).scalars().all()
    for ap in pending_approvals:
        ap.status = "invalidated"
        invalidated_approval_id = ap.id
        events.append(
            await append_event(
                session,
                task_id=task.id,
                event_type="approval.invalidated",
                actor="system",
                actor_id=None,
                revision=task.revision,
                run_id=None,
                payload={"approval_id": ap.id, "reason": reason_event_type},
            )
        )

    open_questions = (
        await session.execute(
            select(AgentQuestion).where(
                AgentQuestion.task_id == task.id, AgentQuestion.status == "open"
            )
        )
    ).scalars().all()
    for q in open_questions:
        q.status = "superseded"
        events.append(
            await append_event(
                session,
                task_id=task.id,
                event_type="question.superseded",
                actor="system",
                actor_id=None,
                revision=task.revision,
                run_id=None,
                payload={"question_id": q.id, "answer": None},
            )
        )

    # Determine reused findings and run kind
    completed_acts = (
        await session.execute(
            select(AgentActivity)
            .where(AgentActivity.task_id == task.id, AgentActivity.status == "completed")
            .order_by(AgentActivity.started_at)
        )
    ).scalars().all()
    completed_tools = {a.tool for a in completed_acts}
    reused_ids = [a.id for a in completed_acts if a.tool in INVESTIGATION_TOOLS]
    if all(t in completed_tools for t in INVESTIGATION_TOOLS):
        task.investigation_complete = True
    kind = "replan" if task.investigation_complete else "investigate"

    agent_mode = settings.agent_mode
    if agent_mode == "scripted" and not settings.allow_scripted_agent:
        raise DomainError(
            500,
            "internal_error",
            "Scripted agent mode is disabled (ALLOW_SCRIPTED_AGENT=false).",
        )

    new_run_id = str(uuid.uuid4())
    new_run = AgentRun(
        id=new_run_id,
        task_id=task.id,
        kind=kind,
        base_revision=task.revision,
        status="running",
        trigger={"event_type": reason_event_type, "event_seq": reason_seq},
        agent_mode=agent_mode,
        started_at=now,
    )
    session.add(new_run)
    task.active_run_id = new_run_id
    task.status = TaskStatus.active.value
    task.updated_at = now
    await session.flush()

    events.append(
        await append_event(
            session,
            task_id=task.id,
            event_type="run.started",
            actor="system",
            actor_id=None,
            revision=task.revision,
            run_id=new_run_id,
            payload={
                "run_id": new_run_id,
                "kind": kind,
                "base_revision": task.revision,
                "agent_mode": agent_mode,
                "reused_activity_ids": reused_ids,
            },
        )
    )
    return superseded_run_id, new_run_id, invalidated_approval_id, events


def _constraint_dict(c: TaskConstraint) -> dict[str, Any]:
    return {
        "id": c.id,
        "type": c.type,
        "params": c.params,
        "status": c.status,
        "source": c.source,
        "source_text": c.source_text,
        "added_at_revision": c.added_at_revision,
        "removed_at_revision": c.removed_at_revision,
    }


async def add_constraint_intervention(
    session: AsyncSession,
    *,
    task_id: str,
    expected_revision: int,
    c_type: str,
    params: dict[str, Any],
    source: str,
    source_text: str | None,
    user_id: str,
    settings: Settings,
    allow_in_baseline: bool = False,
) -> dict[str, Any]:
    validated_params = validate_constraint_spec(c_type, params)
    await validate_constraint_references(session, c_type, validated_params)

    task = await lock_task_for_update(session, task_id)
    if task.mode != TaskMode.collaborative.value and not allow_in_baseline:
        raise DomainError(
            409,
            "invalid_transition",
            "Direct constraint endpoints are disabled in baseline modes.",
        )
    validate_transition(task.status, TaskStatus.active.value)

    if task.revision != expected_revision:
        raise DomainError(
            409,
            "revision_conflict",
            "Task was changed.",
            {"current_revision": task.revision},
        )

    now = datetime.now(timezone.utc)
    task.revision += 1
    events: list[dict[str, Any]] = []

    # At most one active transport_budget per task
    if c_type == "transport_budget":
        existing_budgets = (
            await session.execute(
                select(TaskConstraint).where(
                    TaskConstraint.task_id == task_id,
                    TaskConstraint.type == "transport_budget",
                    TaskConstraint.status == "active",
                )
            )
        ).scalars().all()
        for old_b in existing_budgets:
            old_b.status = "removed"
            old_b.removed_at_revision = task.revision
            events.append(
                await append_event(
                    session,
                    task_id=task_id,
                    event_type="constraint.removed",
                    actor="human",
                    actor_id=user_id,
                    revision=task.revision,
                    run_id=None,
                    payload={"constraint": _constraint_dict(old_b)},
                )
            )

    cid = str(uuid.uuid4())
    constraint = TaskConstraint(
        id=cid,
        task_id=task_id,
        type=c_type,
        params=validated_params,
        status="active",
        source=source,
        source_text=source_text,
        added_at_revision=task.revision,
        created_by=user_id,
        created_at=now,
    )
    session.add(constraint)
    await session.flush()

    ev_added = await append_event(
        session,
        task_id=task_id,
        event_type="constraint.added",
        actor="human",
        actor_id=user_id,
        revision=task.revision,
        run_id=None,
        payload={"constraint": _constraint_dict(constraint)},
    )
    events.append(ev_added)

    sup_id, new_run_id, inv_ap_id, sup_events = await _supersede_and_start_next_run(
        session,
        task=task,
        reason_event_type="constraint.added",
        reason_seq=ev_added["seq"],
        settings=settings,
    )
    events.extend(sup_events)

    return {
        "revision": task.revision,
        "constraint_id": cid,
        "superseded_run_id": sup_id,
        "new_run_id": new_run_id,
        "invalidated_approval_id": inv_ap_id,
        "events": events,
    }


async def update_constraint_intervention(
    session: AsyncSession,
    *,
    task_id: str,
    constraint_id: str,
    expected_revision: int,
    params: dict[str, Any],
    user_id: str,
    settings: Settings,
) -> dict[str, Any]:
    task = await lock_task_for_update(session, task_id)
    if task.mode != TaskMode.collaborative.value:
        raise DomainError(409, "invalid_transition", "Disabled in baseline modes.")
    validate_transition(task.status, TaskStatus.active.value)
    if task.revision != expected_revision:
        raise DomainError(
            409, "revision_conflict", "Task was changed.", {"current_revision": task.revision}
        )

    old_c = await session.get(TaskConstraint, constraint_id)
    if old_c is None or old_c.task_id != task_id or old_c.status != "active":
        raise DomainError(404, "not_found", f"Active constraint '{constraint_id}' not found.")

    validated_params = validate_constraint_spec(old_c.type, params)
    await validate_constraint_references(session, old_c.type, validated_params)

    task.revision += 1
    old_c.status = "removed"
    old_c.removed_at_revision = task.revision

    new_cid = str(uuid.uuid4())
    new_c = TaskConstraint(
        id=new_cid,
        task_id=task_id,
        type=old_c.type,
        params=validated_params,
        status="active",
        source="human_direct",
        source_text=None,
        added_at_revision=task.revision,
        created_by=user_id,
        created_at=datetime.now(timezone.utc),
    )
    session.add(new_c)
    await session.flush()

    ev_upd = await append_event(
        session,
        task_id=task_id,
        event_type="constraint.updated",
        actor="human",
        actor_id=user_id,
        revision=task.revision,
        run_id=None,
        payload={"constraint": _constraint_dict(new_c), "replaced_id": old_c.id},
    )
    sup_id, new_run_id, inv_ap_id, sup_events = await _supersede_and_start_next_run(
        session,
        task=task,
        reason_event_type="constraint.updated",
        reason_seq=ev_upd["seq"],
        settings=settings,
    )
    return {
        "revision": task.revision,
        "constraint_id": new_cid,
        "superseded_run_id": sup_id,
        "new_run_id": new_run_id,
        "invalidated_approval_id": inv_ap_id,
        "events": [ev_upd, *sup_events],
    }


async def remove_constraint_intervention(
    session: AsyncSession,
    *,
    task_id: str,
    constraint_id: str,
    expected_revision: int,
    user_id: str,
    settings: Settings,
) -> dict[str, Any]:
    task = await lock_task_for_update(session, task_id)
    if task.mode != TaskMode.collaborative.value:
        raise DomainError(409, "invalid_transition", "Disabled in baseline modes.")
    validate_transition(task.status, TaskStatus.active.value)
    if task.revision != expected_revision:
        raise DomainError(
            409, "revision_conflict", "Task was changed.", {"current_revision": task.revision}
        )

    old_c = await session.get(TaskConstraint, constraint_id)
    if old_c is None or old_c.task_id != task_id or old_c.status != "active":
        raise DomainError(404, "not_found", f"Active constraint '{constraint_id}' not found.")

    task.revision += 1
    old_c.status = "removed"
    old_c.removed_at_revision = task.revision
    await session.flush()

    ev_rem = await append_event(
        session,
        task_id=task_id,
        event_type="constraint.removed",
        actor="human",
        actor_id=user_id,
        revision=task.revision,
        run_id=None,
        payload={"constraint": _constraint_dict(old_c)},
    )
    sup_id, new_run_id, inv_ap_id, sup_events = await _supersede_and_start_next_run(
        session,
        task=task,
        reason_event_type="constraint.removed",
        reason_seq=ev_rem["seq"],
        settings=settings,
    )
    return {
        "revision": task.revision,
        "constraint_id": constraint_id,
        "superseded_run_id": sup_id,
        "new_run_id": new_run_id,
        "invalidated_approval_id": inv_ap_id,
        "events": [ev_rem, *sup_events],
    }


async def answer_question_intervention(
    session: AsyncSession,
    *,
    task_id: str,
    question_id: str,
    expected_revision: int,
    choice_id: str,
    extra_constraints: list[ConstraintSpec],
    note: str | None,
    user_id: str,
    settings: Settings,
) -> dict[str, Any]:
    task = await lock_task_for_update(session, task_id)
    validate_transition(task.status, TaskStatus.active.value)
    if task.revision != expected_revision:
        raise DomainError(
            409, "revision_conflict", "Task was changed.", {"current_revision": task.revision}
        )

    q = await session.get(AgentQuestion, question_id)
    if q is None or q.task_id != task_id or q.status != "open":
        raise DomainError(404, "not_found", f"Open question '{question_id}' not found.")

    choice = next((c for c in q.choices if c["id"] == choice_id), None)
    if choice is None:
        raise DomainError(400, "validation_error", f"Unknown choice_id '{choice_id}'.")

    now = datetime.now(timezone.utc)
    task.revision += 1
    q.status = "answered"
    q.answered_by = user_id
    q.answered_at = now
    q.answer = {"choice_id": choice_id, "note": note}

    events: list[dict[str, Any]] = []
    created_cids: list[str] = []

    all_specs: list[tuple[str, dict[str, Any]]] = [
        (ac["type"], ac["params"]) for ac in choice.get("adds_constraints", [])
    ] + [(ec.type, ec.params.model_dump()) for ec in extra_constraints]

    for c_type, c_params in all_specs:
        validated = validate_constraint_spec(c_type, c_params)
        await validate_constraint_references(session, c_type, validated)
        if c_type == "transport_budget":
            old_budgets = (
                await session.execute(
                    select(TaskConstraint).where(
                        TaskConstraint.task_id == task_id,
                        TaskConstraint.type == "transport_budget",
                        TaskConstraint.status == "active",
                    )
                )
            ).scalars().all()
            for ob in old_budgets:
                ob.status = "removed"
                ob.removed_at_revision = task.revision
        cid = str(uuid.uuid4())
        tc = TaskConstraint(
            id=cid,
            task_id=task_id,
            type=c_type,
            params=validated,
            status="active",
            source="question_answer",
            source_text=note,
            added_at_revision=task.revision,
            created_by=user_id,
            created_at=now,
        )
        session.add(tc)
        created_cids.append(cid)
        await session.flush()
        events.append(
            await append_event(
                session,
                task_id=task_id,
                event_type="constraint.added",
                actor="human",
                actor_id=user_id,
                revision=task.revision,
                run_id=None,
                payload={"constraint": _constraint_dict(tc)},
            )
        )

    ev_ans = await append_event(
        session,
        task_id=task_id,
        event_type="question.answered",
        actor="human",
        actor_id=user_id,
        revision=task.revision,
        run_id=None,
        payload={"question_id": q.id, "answer": q.answer},
    )
    events.append(ev_ans)

    sup_id, new_run_id, inv_ap_id, sup_events = await _supersede_and_start_next_run(
        session,
        task=task,
        reason_event_type="question.answered",
        reason_seq=ev_ans["seq"],
        settings=settings,
    )
    events.extend(sup_events)

    return {
        "revision": task.revision,
        "constraint_ids": created_cids,
        "superseded_run_id": sup_id,
        "new_run_id": new_run_id,
        "invalidated_approval_id": inv_ap_id,
        "events": events,
    }


async def reject_option_intervention(
    session: AsyncSession,
    *,
    task_id: str,
    version: int,
    expected_revision: int,
    option_id: str,
    reason: str,
    user_id: str,
    settings: Settings,
) -> dict[str, Any]:
    task = await lock_task_for_update(session, task_id)
    validate_transition(task.status, TaskStatus.active.value)
    if task.revision != expected_revision:
        raise DomainError(
            409, "revision_conflict", "Task was changed.", {"current_revision": task.revision}
        )

    pv = (
        await session.execute(
            select(PlanVersion).where(
                PlanVersion.task_id == task_id,
                PlanVersion.version == version,
                PlanVersion.status == "current",
            )
        )
    ).scalar_one_or_none()
    if pv is None:
        raise DomainError(404, "not_found", f"Current plan version {version} not found.")

    opt_ids = [o["option_id"] for o in pv.result.get("options", [])]
    if option_id not in opt_ids:
        raise DomainError(422, "option_not_selectable", f"Option '{option_id}' not in plan v{version}.")

    now = datetime.now(timezone.utc)
    task.revision += 1
    rejected = list(pv.rejected_options or [])
    rejected.append(
        {
            "option_id": option_id,
            "reason": reason,
            "by": user_id,
            "at": now.isoformat().replace("+00:00", "Z"),
        }
    )
    pv.rejected_options = rejected

    ev_rej = await append_event(
        session,
        task_id=task_id,
        event_type="plan.option_rejected",
        actor="human",
        actor_id=user_id,
        revision=task.revision,
        run_id=None,
        payload={"version": version, "option_id": option_id, "reason": reason},
    )
    sup_id, new_run_id, inv_ap_id, sup_events = await _supersede_and_start_next_run(
        session,
        task=task,
        reason_event_type="plan.option_rejected",
        reason_seq=ev_rej["seq"],
        settings=settings,
    )
    return {
        "revision": task.revision,
        "superseded_run_id": sup_id,
        "new_run_id": new_run_id,
        "invalidated_approval_id": inv_ap_id,
        "events": [ev_rej, *sup_events],
    }


async def control_task(
    session: AsyncSession,
    *,
    task_id: str,
    expected_revision: int,
    action: ControlAction,
    user_id: str,
    settings: Settings,
) -> dict[str, Any]:
    task = await lock_task_for_update(session, task_id)
    if task.revision != expected_revision:
        raise DomainError(
            409, "revision_conflict", "Task was changed.", {"current_revision": task.revision}
        )

    now = datetime.now(timezone.utc)
    events: list[dict[str, Any]] = []
    cancelled_run_id: str | None = None
    new_run_id: str | None = None
    old_status = task.status

    if action == ControlAction.pause:
        validate_transition(old_status, TaskStatus.paused.value)
        if task.active_run_id:
            run = await session.get(AgentRun, task.active_run_id)
            if run and run.status == "running":
                cancelled_run_id = run.id
                run.status = "cancelled"
                run.ended_at = now
                events.append(
                    await append_event(
                        session,
                        task_id=task_id,
                        event_type="run.cancelled",
                        actor="system",
                        actor_id=None,
                        revision=task.revision,
                        run_id=run.id,
                        payload={"run_id": run.id, "reason": "paused"},
                    )
                )
                acts = (
                    await session.execute(
                        select(AgentActivity).where(
                            AgentActivity.run_id == run.id, AgentActivity.status == "running"
                        )
                    )
                ).scalars().all()
                for act in acts:
                    act.status = "discarded"
                    act.ended_at = now
                    events.append(
                        await append_event(
                            session,
                            task_id=task_id,
                            event_type="activity.discarded",
                            actor="system",
                            actor_id=None,
                            revision=task.revision,
                            run_id=run.id,
                            payload={"activity_id": act.id, "reason": "paused"},
                        )
                    )
        task.active_run_id = None
        task.status = TaskStatus.paused.value
        task.updated_at = now
        events.append(
            await append_event(
                session,
                task_id=task_id,
                event_type="task.status_changed",
                actor="human",
                actor_id=user_id,
                revision=task.revision,
                run_id=None,
                payload={"from": old_status, "to": task.status, "reason": "pause"},
            )
        )

    elif action in (ControlAction.resume, ControlAction.retry):
        if action == ControlAction.resume and old_status != TaskStatus.paused.value:
            raise DomainError(409, "invalid_transition", f"Cannot resume from '{old_status}'.")
        if action == ControlAction.retry and old_status != TaskStatus.failed.value:
            raise DomainError(409, "invalid_transition", f"Cannot retry from '{old_status}'.")
        validate_transition(old_status, TaskStatus.active.value)
        _, new_run_id, _, sup_events = await _supersede_and_start_next_run(
            session,
            task=task,
            reason_event_type=f"control.{action.value}",
            reason_seq=0,
            settings=settings,
        )
        events.extend(sup_events)

    elif action == ControlAction.cancel:
        validate_transition(old_status, TaskStatus.cancelled.value)
        if task.active_run_id:
            run = await session.get(AgentRun, task.active_run_id)
            if run and run.status == "running":
                cancelled_run_id = run.id
                run.status = "cancelled"
                run.ended_at = now
                events.append(
                    await append_event(
                        session,
                        task_id=task_id,
                        event_type="run.cancelled",
                        actor="system",
                        actor_id=None,
                        revision=task.revision,
                        run_id=run.id,
                        payload={"run_id": run.id, "reason": "task_cancelled"},
                    )
                )
        pending_aps = (
            await session.execute(
                select(Approval).where(Approval.task_id == task_id, Approval.status == "pending")
            )
        ).scalars().all()
        for ap in pending_aps:
            ap.status = "invalidated"
            events.append(
                await append_event(
                    session,
                    task_id=task_id,
                    event_type="approval.invalidated",
                    actor="system",
                    actor_id=None,
                    revision=task.revision,
                    run_id=None,
                    payload={"approval_id": ap.id, "reason": "task_cancelled"},
                )
            )
        task.active_run_id = None
        task.status = TaskStatus.cancelled.value
        task.updated_at = now
        events.append(
            await append_event(
                session,
                task_id=task_id,
                event_type="task.status_changed",
                actor="human",
                actor_id=user_id,
                revision=task.revision,
                run_id=None,
                payload={"from": old_status, "to": task.status, "reason": "cancel"},
            )
        )

    return {
        "status": task.status,
        "revision": task.revision,
        "new_run_id": new_run_id,
        "cancelled_run_id": cancelled_run_id,
        "events": events,
    }


async def evaluate_what_if(
    session: AsyncSession,
    *,
    task_id: str,
    add: list[ConstraintSpec],
    remove_constraint_ids: list[str],
    stale_hours: int = 24,
) -> dict[str, Any]:
    task = await session.get(Task, task_id)
    if task is None:
        raise DomainError(404, "not_found", f"Task '{task_id}' not found.")

    shipment = await load_shipment(session, task.subject_shipment_id)
    if shipment is None:
        raise DomainError(404, "not_found", "Subject shipment not found.")

    from datetime import timedelta

    day0 = shipment.original_eta - timedelta(days=1)
    inventory = await load_inventory_availability(
        session, product_id=shipment.product_id, stale_hours=stale_hours
    )
    orders = await load_affected_orders(session, shipment.id)
    lanes = await load_transfer_lanes(session, to_warehouse_id=shipment.destination_warehouse_id)

    c_rows = (
        await session.execute(
            select(TaskConstraint).where(
                TaskConstraint.task_id == task_id, TaskConstraint.status == "active"
            )
        )
    ).scalars().all()
    remove_set = set(remove_constraint_ids)
    active = [
        ActiveConstraint(
            id=c.id,
            type=c.type,  # type: ignore[arg-type]
            params=c.params,
            status=c.status,
            source=c.source,
            source_text=c.source_text,
            added_at_revision=c.added_at_revision,
        )
        for c in c_rows
        if c.id not in remove_set
    ]
    for idx, spec in enumerate(add):
        if spec.type == "transport_budget":
            active = [c for c in active if c.type != "transport_budget"]
        active.append(
            ActiveConstraint(
                id=f"whatif-{idx}",
                type=spec.type,
                params=spec.params.model_dump(),
            )
        )

    result = generate_plan_result(
        day0=day0,
        shipment=shipment,
        inventory=inventory,
        orders=orders,
        lanes=lanes,
        constraints=active,
    )
    return {"based_on_revision": task.revision, "result": result}


async def get_task_detail(session: AsyncSession, task_id: str) -> dict[str, Any]:
    task = await session.get(Task, task_id)
    if task is None:
        raise DomainError(404, "not_found", f"Task '{task_id}' not found.")

    constraints = (
        await session.execute(
            select(TaskConstraint)
            .where(TaskConstraint.task_id == task_id)
            .order_by(TaskConstraint.created_at)
        )
    ).scalars().all()

    active_run = await session.get(AgentRun, task.active_run_id) if task.active_run_id else None

    completed_acts = (
        await session.execute(
            select(AgentActivity)
            .where(AgentActivity.task_id == task_id, AgentActivity.status == "completed")
            .order_by(AgentActivity.started_at)
        )
    ).scalars().all()

    plan_versions = (
        await session.execute(
            select(PlanVersion)
            .where(PlanVersion.task_id == task_id)
            .order_by(PlanVersion.version)
        )
    ).scalars().all()

    current_pv = next((p for p in plan_versions if p.status == "current"), None)

    open_q = (
        await session.execute(
            select(AgentQuestion).where(
                AgentQuestion.task_id == task_id, AgentQuestion.status == "open"
            )
        )
    ).scalar_one_or_none()

    pending_ap = (
        await session.execute(
            select(Approval).where(Approval.task_id == task_id, Approval.status == "pending")
        )
    ).scalar_one_or_none()

    last_ev = (
        await session.execute(
            select(TaskEvent)
            .where(TaskEvent.task_id == task_id)
            .order_by(TaskEvent.seq.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    def _pv_dict(p: PlanVersion) -> dict[str, Any]:
        return {
            "id": p.id,
            "version": p.version,
            "status": p.status,
            "task_revision": p.task_revision,
            "constraint_ids": p.constraint_ids,
            "explanation": p.explanation,
            "explanation_source": p.explanation_source,
            "changes": p.changes,
            "rejected_options": p.rejected_options,
            "result": p.result,
        }

    return {
        "id": task.id,
        "title": task.title,
        "goal": task.goal,
        "subject_shipment_id": task.subject_shipment_id,
        "mode": task.mode,
        "status": task.status,
        "revision": task.revision,
        "agent_mode": active_run.agent_mode if active_run else None,
        "active_run": (
            {
                "id": active_run.id,
                "kind": active_run.kind,
                "base_revision": active_run.base_revision,
                "status": active_run.status,
                "agent_mode": active_run.agent_mode,
            }
            if active_run
            else None
        ),
        "constraints": [_constraint_dict(c) for c in constraints],
        "findings": [
            {
                "activity_id": a.id,
                "tool": a.tool,
                "summary": a.summary,
                "run_id": a.run_id,
                "result": a.result,
                "reused": task.active_run_id is not None and a.run_id != task.active_run_id,
            }
            for a in completed_acts
        ],
        "current_plan": _pv_dict(current_pv) if current_pv else None,
        "plan_versions": [
            {"version": p.version, "status": p.status, "task_revision": p.task_revision}
            for p in plan_versions
        ],
        "open_question": (
            {
                "id": open_q.id,
                "kind": open_q.kind,
                "prompt": open_q.prompt,
                "choices": open_q.choices,
                "status": open_q.status,
            }
            if open_q
            else None
        ),
        "pending_approval": (
            {
                "id": pending_ap.id,
                "status": pending_ap.status,
                "plan_version_id": pending_ap.plan_version_id,
                "option_id": pending_ap.option_id,
                "task_revision": pending_ap.task_revision,
                "payload_hash": pending_ap.payload_hash,
                "proposed_actions": pending_ap.proposed_actions,
            }
            if pending_ap
            else None
        ),
        "last_event_seq": last_ev.seq if last_ev else 0,
    }
