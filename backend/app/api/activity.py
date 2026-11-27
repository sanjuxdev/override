from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import AuthenticatedUser, get_current_user
from app.db.models import Task, TaskEvent
from app.db.session import get_db
from app.errors import DomainError
from app.schemas.governance import GlobalActivityEventOut, GlobalActivityListOut

router = APIRouter(prefix="/api/v1/activity", tags=["activity"])

EVENT_ACTORS = {"human", "agent", "system"}


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@router.get("", response_model=GlobalActivityListOut)
async def list_activity(
    task_id: str | None = Query(default=None),
    actor: str | None = Query(default=None),
    type: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    _user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GlobalActivityListOut:
    stmt = (
        select(TaskEvent, Task.title)
        .join(Task, TaskEvent.task_id == Task.id)
        .order_by(TaskEvent.created_at.desc(), TaskEvent.seq.desc())
        .limit(limit)
    )

    if task_id is not None and task_id.strip() != "":
        stmt = stmt.where(TaskEvent.task_id == task_id.strip())

    if actor is not None and actor.strip() != "":
        normalized_actor = actor.strip().lower()
        if normalized_actor not in EVENT_ACTORS:
            raise DomainError(
                400,
                "validation_error",
                f"Invalid actor '{actor}'. Expected one of: human, agent, system.",
            )
        stmt = stmt.where(TaskEvent.actor == normalized_actor)

    if type is not None and type.strip() != "":
        stmt = stmt.where(TaskEvent.type == type.strip())

    rows = (await db.execute(stmt)).all()
    return GlobalActivityListOut(
        events=[
            GlobalActivityEventOut(
                id=ev.id,
                task_id=ev.task_id,
                task_title=task_title,
                seq=ev.seq,
                type=ev.type,
                actor=ev.actor,
                actor_id=ev.actor_id,
                revision=ev.revision,
                run_id=ev.run_id,
                payload=ev.payload,
                created_at=_ensure_utc(ev.created_at),
            )
            for ev, task_title in rows
        ]
    )
