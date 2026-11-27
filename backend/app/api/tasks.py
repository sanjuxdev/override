from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.auth import AuthenticatedUser, get_current_user, require_role
from app.config import Settings, get_settings
from app.db.models import PlanVersion, Task
from app.db.session import get_db, get_session_factory
from app.errors import DomainError
from app.schemas.tasks import (
    ConstraintCreateIn,
    ConstraintUpdateIn,
    ControlIn,
    ControlOut,
    InterventionOut,
    QuestionAnswerIn,
    RejectOptionIn,
    TaskCreateIn,
    TaskMode,
    TaskSummaryOut,
    WhatIfIn,
)
from app.services.agent.interpreter import parse_instruction_to_drafts
from app.services.agent.llm import LLMClient, get_llm_client
from app.services.collaboration import (
    add_constraint_intervention,
    answer_question_intervention,
    control_task,
    create_task,
    evaluate_what_if,
    get_task_detail,
    lock_task_for_update,
    reject_option_intervention,
    remove_constraint_intervention,
    update_constraint_intervention,
)
from app.services.events import append_event, event_bus
from app.services.execution import select_plan_option
from app.services.metrics import compute_task_metrics, export_task_record
from app.services.runner import runner
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])


def get_sf() -> async_sessionmaker[AsyncSession]:
    return get_session_factory()


def get_llm(settings: Settings = Depends(get_settings)) -> LLMClient:
    return get_llm_client(settings)


class ParseTextIn(BaseModel):
    text: str = Field(min_length=1)


class BaselineMessageIn(BaseModel):
    expected_revision: int = Field(ge=1)
    text: str = Field(min_length=1)


@router.post("", status_code=201)
async def create_task_endpoint(
    body: TaskCreateIn,
    user: AuthenticatedUser = Depends(require_role("operations_manager")),
    db: AsyncSession = Depends(get_db),
    sf: async_sessionmaker[AsyncSession] = Depends(get_sf),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    task, run, events = await create_task(
        db,
        title=body.title,
        goal=body.goal,
        subject_shipment_id=body.subject_shipment_id,
        mode=body.mode,
        user_id=user.id,
        settings=settings,
    )
    detail = await get_task_detail(db, task.id)
    await db.commit()
    event_bus.publish_many(task.id, events)
    runner.start_run(sf, task_id=task.id, run_id=run.id, settings=settings)
    return detail


@router.get("", response_model=list[TaskSummaryOut])
async def list_tasks_endpoint(
    _user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TaskSummaryOut]:
    rows = (
        await db.execute(select(Task).order_by(Task.updated_at.desc()))
    ).scalars().all()
    return [
        TaskSummaryOut(
            id=t.id,
            title=t.title,
            goal=t.goal,
            subject_shipment_id=t.subject_shipment_id,
            mode=t.mode,
            status=t.status,
            revision=t.revision,
            created_at=t.created_at,
            updated_at=t.updated_at,
        )
        for t in rows
    ]


@router.get("/{task_id}")
async def get_task_endpoint(
    task_id: str,
    _user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await get_task_detail(db, task_id)


@router.get("/{task_id}/plans/{version}")
async def get_plan_version_endpoint(
    task_id: str,
    version: int,
    _user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    pv = (
        await db.execute(
            select(PlanVersion).where(
                PlanVersion.task_id == task_id, PlanVersion.version == version
            )
        )
    ).scalar_one_or_none()
    if pv is None:
        raise DomainError(404, "not_found", f"Plan version {version} not found.")
    return {
        "id": pv.id,
        "version": pv.version,
        "status": pv.status,
        "task_revision": pv.task_revision,
        "constraint_ids": pv.constraint_ids,
        "explanation": pv.explanation,
        "explanation_source": pv.explanation_source,
        "changes": pv.changes,
        "rejected_options": pv.rejected_options,
        "result": pv.result,
    }


@router.post("/{task_id}/constraints", response_model=InterventionOut)
async def add_constraint_endpoint(
    task_id: str,
    body: ConstraintCreateIn,
    user: AuthenticatedUser = Depends(require_role("operations_manager")),
    db: AsyncSession = Depends(get_db),
    sf: async_sessionmaker[AsyncSession] = Depends(get_sf),
    settings: Settings = Depends(get_settings),
) -> InterventionOut:
    res = await add_constraint_intervention(
        db,
        task_id=task_id,
        expected_revision=body.expected_revision,
        c_type=body.type,
        params=body.params,
        source=body.source,
        source_text=body.source_text,
        user_id=user.id,
        settings=settings,
    )
    await db.commit()
    event_bus.publish_many(task_id, res["events"])
    if res["superseded_run_id"]:
        runner.cancel(res["superseded_run_id"])
    if res["new_run_id"]:
        runner.start_run(sf, task_id=task_id, run_id=res["new_run_id"], settings=settings)
    return InterventionOut(
        revision=res["revision"],
        constraint_id=res["constraint_id"],
        superseded_run_id=res["superseded_run_id"],
        new_run_id=res["new_run_id"],
        invalidated_approval_id=res["invalidated_approval_id"],
    )


@router.patch("/{task_id}/constraints/{cid}", response_model=InterventionOut)
async def update_constraint_endpoint(
    task_id: str,
    cid: str,
    body: ConstraintUpdateIn,
    user: AuthenticatedUser = Depends(require_role("operations_manager")),
    db: AsyncSession = Depends(get_db),
    sf: async_sessionmaker[AsyncSession] = Depends(get_sf),
    settings: Settings = Depends(get_settings),
) -> InterventionOut:
    res = await update_constraint_intervention(
        db,
        task_id=task_id,
        constraint_id=cid,
        expected_revision=body.expected_revision,
        params=body.params,
        user_id=user.id,
        settings=settings,
    )
    await db.commit()
    event_bus.publish_many(task_id, res["events"])
    if res["superseded_run_id"]:
        runner.cancel(res["superseded_run_id"])
    if res["new_run_id"]:
        runner.start_run(sf, task_id=task_id, run_id=res["new_run_id"], settings=settings)
    return InterventionOut(
        revision=res["revision"],
        constraint_id=res["constraint_id"],
        superseded_run_id=res["superseded_run_id"],
        new_run_id=res["new_run_id"],
        invalidated_approval_id=res["invalidated_approval_id"],
    )


@router.delete("/{task_id}/constraints/{cid}", response_model=InterventionOut)
async def delete_constraint_endpoint(
    task_id: str,
    cid: str,
    expected_revision: int = Query(ge=1),
    user: AuthenticatedUser = Depends(require_role("operations_manager")),
    db: AsyncSession = Depends(get_db),
    sf: async_sessionmaker[AsyncSession] = Depends(get_sf),
    settings: Settings = Depends(get_settings),
) -> InterventionOut:
    res = await remove_constraint_intervention(
        db,
        task_id=task_id,
        constraint_id=cid,
        expected_revision=expected_revision,
        user_id=user.id,
        settings=settings,
    )
    await db.commit()
    event_bus.publish_many(task_id, res["events"])
    if res["superseded_run_id"]:
        runner.cancel(res["superseded_run_id"])
    if res["new_run_id"]:
        runner.start_run(sf, task_id=task_id, run_id=res["new_run_id"], settings=settings)
    return InterventionOut(
        revision=res["revision"],
        constraint_id=res["constraint_id"],
        superseded_run_id=res["superseded_run_id"],
        new_run_id=res["new_run_id"],
        invalidated_approval_id=res["invalidated_approval_id"],
    )


@router.post("/{task_id}/questions/{qid}/answer", response_model=InterventionOut)
async def answer_question_endpoint(
    task_id: str,
    qid: str,
    body: QuestionAnswerIn,
    user: AuthenticatedUser = Depends(require_role("operations_manager")),
    db: AsyncSession = Depends(get_db),
    sf: async_sessionmaker[AsyncSession] = Depends(get_sf),
    settings: Settings = Depends(get_settings),
) -> InterventionOut:
    res = await answer_question_intervention(
        db,
        task_id=task_id,
        question_id=qid,
        expected_revision=body.expected_revision,
        choice_id=body.choice_id,
        extra_constraints=body.extra_constraints,
        note=body.note,
        user_id=user.id,
        settings=settings,
    )
    await db.commit()
    event_bus.publish_many(task_id, res["events"])
    if res["superseded_run_id"]:
        runner.cancel(res["superseded_run_id"])
    if res["new_run_id"]:
        runner.start_run(sf, task_id=task_id, run_id=res["new_run_id"], settings=settings)
    return InterventionOut(
        revision=res["revision"],
        constraint_ids=res["constraint_ids"],
        superseded_run_id=res["superseded_run_id"],
        new_run_id=res["new_run_id"],
        invalidated_approval_id=res["invalidated_approval_id"],
    )


@router.post("/{task_id}/control", response_model=ControlOut)
async def control_task_endpoint(
    task_id: str,
    body: ControlIn,
    user: AuthenticatedUser = Depends(require_role("operations_manager")),
    db: AsyncSession = Depends(get_db),
    sf: async_sessionmaker[AsyncSession] = Depends(get_sf),
    settings: Settings = Depends(get_settings),
) -> ControlOut:
    res = await control_task(
        db,
        task_id=task_id,
        expected_revision=body.expected_revision,
        action=body.action,
        user_id=user.id,
        settings=settings,
    )
    await db.commit()
    event_bus.publish_many(task_id, res["events"])
    if res["cancelled_run_id"]:
        runner.cancel(res["cancelled_run_id"])
    if res["new_run_id"]:
        runner.start_run(sf, task_id=task_id, run_id=res["new_run_id"], settings=settings)
    return ControlOut(
        status=res["status"],
        revision=res["revision"],
        new_run_id=res["new_run_id"],
    )


@router.post("/{task_id}/scenarios/evaluate")
async def evaluate_what_if_endpoint(
    task_id: str,
    body: WhatIfIn,
    _user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    return await evaluate_what_if(
        db,
        task_id=task_id,
        add=body.add,
        remove_constraint_ids=body.remove_constraint_ids,
        stale_hours=settings.stale_inventory_hours,
    )


class SelectOptionIn(BaseModel):
    expected_revision: int = Field(ge=1)
    option_id: str = Field(min_length=1)


@router.post("/{task_id}/plans/{version}/select", status_code=201)
async def select_option_endpoint(
    task_id: str,
    version: int,
    body: SelectOptionIn,
    user: AuthenticatedUser = Depends(require_role("operations_manager")),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    res = await select_plan_option(
        db,
        task_id=task_id,
        version=version,
        expected_revision=body.expected_revision,
        option_id=body.option_id,
        user_id=user.id,
        stale_hours=settings.stale_inventory_hours,
    )
    await db.commit()
    event_bus.publish_many(task_id, res["events"])
    return {"approval": res["approval"], "status": res["status"]}


@router.post("/{task_id}/plans/{version}/reject")
async def reject_option_endpoint(
    task_id: str,
    version: int,
    body: RejectOptionIn,
    user: AuthenticatedUser = Depends(require_role("operations_manager")),
    db: AsyncSession = Depends(get_db),
    sf: async_sessionmaker[AsyncSession] = Depends(get_sf),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    res = await reject_option_intervention(
        db,
        task_id=task_id,
        version=version,
        expected_revision=body.expected_revision,
        option_id=body.option_id,
        reason=body.reason,
        user_id=user.id,
        settings=settings,
    )
    await db.commit()
    event_bus.publish_many(task_id, res["events"])
    if res["superseded_run_id"]:
        runner.cancel(res["superseded_run_id"])
    if res["new_run_id"]:
        runner.start_run(sf, task_id=task_id, run_id=res["new_run_id"], settings=settings)
    return {"revision": res["revision"], "new_run_id": res["new_run_id"]}


@router.post("/{task_id}/constraints/parse")
async def parse_constraints_endpoint(
    task_id: str,
    body: ParseTextIn,
    _user: AuthenticatedUser = Depends(require_role("operations_manager")),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    llm: LLMClient = Depends(get_llm),
) -> dict[str, Any]:
    task = await db.get(Task, task_id)
    if task is None:
        raise DomainError(404, "not_found", f"Task '{task_id}' not found.")
    if task.mode != TaskMode.collaborative.value:
        raise DomainError(
            409,
            "invalid_transition",
            "Constraint parsing is only available in collaborative mode.",
        )
    return await parse_instruction_to_drafts(
        db, task_id=task_id, text=body.text, settings=settings, llm_client=llm
    )


@router.post("/{task_id}/messages", status_code=202)
async def baseline_message_endpoint(
    task_id: str,
    body: BaselineMessageIn,
    user: AuthenticatedUser = Depends(require_role("operations_manager")),
    db: AsyncSession = Depends(get_db),
    sf: async_sessionmaker[AsyncSession] = Depends(get_sf),
    settings: Settings = Depends(get_settings),
    llm: LLMClient = Depends(get_llm),
) -> dict[str, Any]:
    task = await lock_task_for_update(db, task_id)
    if task.mode == TaskMode.collaborative.value:
        raise DomainError(
            409,
            "invalid_transition",
            "Use /constraints/parse in collaborative mode.",
        )
    if task.status == "active" or task.active_run_id is not None:
        raise DomainError(
            409,
            "invalid_transition",
            "Input is disabled while a run is active in baseline modes.",
        )
    if task.revision != body.expected_revision:
        raise DomainError(
            409,
            "revision_conflict",
            "Task was changed.",
            {"current_revision": task.revision},
        )

    ev_human = await append_event(
        db,
        task_id=task_id,
        event_type="message.human",
        actor="human",
        actor_id=user.id,
        revision=task.revision,
        run_id=None,
        payload={"text": body.text},
    )

    parsed = await parse_instruction_to_drafts(
        db, task_id=task_id, text=body.text, settings=settings, llm_client=llm
    )

    if parsed["ambiguities"] or not parsed["drafts"]:
        reply = (
            " ".join(parsed["ambiguities"])
            if parsed["ambiguities"]
            else "Could not identify a constraint from that message. Please clarify."
        )
        ev_agent = await append_event(
            db,
            task_id=task_id,
            event_type="message.agent",
            actor="agent",
            actor_id=None,
            revision=task.revision,
            run_id=None,
            payload={"text": reply},
        )
        await db.commit()
        event_bus.publish_many(task_id, [ev_human, ev_agent])
        return {"revision": task.revision, "interpretation": "clarification_needed"}

    last_res: dict[str, Any] | None = None
    events_to_pub = [ev_human]
    cur_rev = task.revision
    for draft in parsed["drafts"]:
        last_res = await add_constraint_intervention(
            db,
            task_id=task_id,
            expected_revision=cur_rev,
            c_type=draft["type"],
            params=draft["params"],
            source="human_message",
            source_text=body.text,
            user_id=user.id,
            settings=settings,
            allow_in_baseline=True,
        )
        cur_rev = last_res["revision"]
        events_to_pub.extend(last_res["events"])

    await db.commit()
    event_bus.publish_many(task_id, events_to_pub)
    if last_res and last_res["new_run_id"]:
        runner.start_run(sf, task_id=task_id, run_id=last_res["new_run_id"], settings=settings)
    return {"revision": cur_rev, "interpretation": "applied"}


@router.get("/{task_id}/metrics")
async def get_task_metrics_endpoint(
    task_id: str,
    _user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await compute_task_metrics(db, task_id)


@router.get("/{task_id}/export")
async def export_task_endpoint(
    task_id: str,
    _user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    return await export_task_record(db, task_id, settings)
