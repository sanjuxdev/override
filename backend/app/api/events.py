import asyncio
import json

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import AuthenticatedUser, get_current_user
from app.db.models import Task, TaskEvent
from app.db.session import get_db
from app.errors import DomainError
from app.services.events import event_bus, serialize_event

router = APIRouter(prefix="/api/v1/tasks", tags=["events"])


def _format_sse(ev: dict) -> str:
    return f"id: {ev['seq']}\nevent: {ev['type']}\ndata: {json.dumps(ev)}\n\n"


@router.get("/{task_id}/events")
async def stream_task_events(
    task_id: str,
    request: Request,
    after_seq: int | None = Query(default=None, ge=0),
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
    _user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    task = await db.get(Task, task_id)
    if task is None:
        raise DomainError(404, "not_found", f"Task '{task_id}' not found.")

    start_seq = 0
    if last_event_id is not None and last_event_id.isdigit():
        start_seq = int(last_event_id)
    elif after_seq is not None:
        start_seq = after_seq

    # Subscribe before querying so no events between replay and live stream are missed
    queue = event_bus.subscribe(task_id)

    replay_rows = (
        (
            await db.execute(
                select(TaskEvent)
                .where(TaskEvent.task_id == task_id, TaskEvent.seq > start_seq)
                .order_by(TaskEvent.seq)
            )
        )
        .scalars()
        .all()
    )
    replay_events = [serialize_event(ev) for ev in replay_rows]

    async def event_generator():
        last_sent = start_seq
        try:
            for ev in replay_events:
                if ev["seq"] > last_sent:
                    last_sent = ev["seq"]
                    yield _format_sse(ev)

            while True:
                if await request.is_disconnected():
                    break
                try:
                    ev = await asyncio.wait_for(queue.get(), timeout=15.0)
                    if ev["seq"] > last_sent:
                        last_sent = ev["seq"]
                        yield _format_sse(ev)
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            event_bus.unsubscribe(task_id, queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
