import asyncio
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import TaskEvent


class EventBus:
    """In-process publish/subscribe bus for persisted task events."""

    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[dict[str, Any]]]] = defaultdict(set)

    def subscribe(self, task_id: str) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._subscribers[task_id].add(queue)
        return queue

    def unsubscribe(self, task_id: str, queue: asyncio.Queue[dict[str, Any]]) -> None:
        subs = self._subscribers.get(task_id)
        if subs:
            subs.discard(queue)
            if not subs:
                self._subscribers.pop(task_id, None)

    def publish(self, task_id: str, event: dict[str, Any]) -> None:
        for queue in list(self._subscribers.get(task_id, ())):
            queue.put_nowait(event)

    def publish_many(self, task_id: str, events: list[dict[str, Any]]) -> None:
        for ev in events:
            self.publish(task_id, ev)


event_bus = EventBus()


def serialize_event(ev: TaskEvent) -> dict[str, Any]:
    ts = ev.created_at
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return {
        "seq": ev.seq,
        "task_id": ev.task_id,
        "type": ev.type,
        "actor": ev.actor,
        "actor_id": ev.actor_id,
        "revision": ev.revision,
        "run_id": ev.run_id,
        "payload": ev.payload,
        "created_at": ts.isoformat().replace("+00:00", "Z"),
    }


async def append_event(
    session: AsyncSession,
    *,
    task_id: str,
    event_type: str,
    actor: str,
    actor_id: str | None,
    revision: int,
    run_id: str | None,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Append a task event under the caller's task row lock and return its serialized dict."""
    max_seq = (
        await session.execute(
            select(func.coalesce(func.max(TaskEvent.seq), 0)).where(TaskEvent.task_id == task_id)
        )
    ).scalar_one()
    next_seq = int(max_seq) + 1
    ev = TaskEvent(
        id=str(uuid.uuid4()),
        task_id=task_id,
        seq=next_seq,
        type=event_type,
        actor=actor,
        actor_id=actor_id,
        revision=revision,
        run_id=run_id,
        payload=payload or {},
        created_at=datetime.now(timezone.utc),
    )
    session.add(ev)
    await session.flush()
    return serialize_event(ev)
