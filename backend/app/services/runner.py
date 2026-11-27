import asyncio
from datetime import datetime, timezone
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.db.models import AgentActivity, AgentRun, Task
from app.services.agent.scripted import run_scripted_agent
from app.services.collaboration import StaleRunError
from app.services.events import append_event, event_bus

logger = logging.getLogger(__name__)


class AgentRunner:
    """In-process registry of active agent run asyncio tasks (single Uvicorn worker)."""

    def __init__(self) -> None:
        self._runs: dict[str, tuple[str, asyncio.Task[None]]] = {}  # task_id -> (run_id, Task)

    def get_active_task(self, task_id: str) -> asyncio.Task[None] | None:
        entry = self._runs.get(task_id)
        return entry[1] if entry else None

    def start_run(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        task_id: str,
        run_id: str,
        settings: Settings,
    ) -> asyncio.Task[None]:
        async def _runner() -> None:
            try:
                if settings.agent_mode == "scripted":
                    await run_scripted_agent(
                        session_factory,
                        task_id=task_id,
                        run_id=run_id,
                        settings=settings,
                    )
                else:
                    from app.services.agent.orchestrator import run_llm_agent

                    await run_llm_agent(
                        session_factory,
                        task_id=task_id,
                        run_id=run_id,
                        settings=settings,
                    )
            except asyncio.CancelledError:
                logger.info("Run cancelled", extra={"task_id": task_id, "run_id": run_id})
                raise
            except StaleRunError:
                logger.info("Stale run exited", extra={"task_id": task_id, "run_id": run_id})
            except Exception as exc:
                logger.exception(
                    "Run failed", extra={"task_id": task_id, "run_id": run_id}
                )
                await _mark_run_failed(session_factory, task_id, run_id, str(exc))
            finally:
                current = self._runs.get(task_id)
                if current and current[0] == run_id:
                    self._runs.pop(task_id, None)

        coro_task = asyncio.create_task(_runner(), name=f"agent-run-{run_id}")
        self._runs[task_id] = (run_id, coro_task)
        return coro_task

    def cancel(self, run_id: str) -> bool:
        for task_id, (active_run_id, coro_task) in list(self._runs.items()):
            if active_run_id == run_id and not coro_task.done():
                coro_task.cancel()
                return True
        return False

    def cancel_all(self) -> None:
        for _task_id, (_run_id, coro_task) in list(self._runs.items()):
            if not coro_task.done():
                coro_task.cancel()
        self._runs.clear()


runner = AgentRunner()


async def _mark_run_failed(
    session_factory: async_sessionmaker[AsyncSession],
    task_id: str,
    run_id: str,
    error_msg: str,
) -> None:
    events: list[dict] = []
    now = datetime.now(timezone.utc)
    async with session_factory() as session:
        async with session.begin():
            task = await session.get(Task, task_id)
            run = await session.get(AgentRun, run_id)
            if task is None or run is None or task.active_run_id != run_id:
                return
            run.status = "failed"
            run.error = error_msg
            run.ended_at = now
            old_status = task.status
            task.status = "failed"
            task.active_run_id = None
            task.updated_at = now
            events.append(
                await append_event(
                    session,
                    task_id=task_id,
                    event_type="run.failed",
                    actor="system",
                    actor_id=None,
                    revision=task.revision,
                    run_id=run_id,
                    payload={"run_id": run_id, "reason": error_msg},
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
                    payload={"from": old_status, "to": "failed", "reason": error_msg},
                )
            )
    event_bus.publish_many(task_id, events)


async def fail_orphaned_runs(session_factory: async_sessionmaker[AsyncSession]) -> int:
    """Startup hook: mark any runs still marked 'running' as failed (interrupted_by_restart)."""
    now = datetime.now(timezone.utc)
    count = 0
    published: list[tuple[str, list[dict]]] = []
    async with session_factory() as session:
        async with session.begin():
            running_runs = (
                (await session.execute(select(AgentRun).where(AgentRun.status == "running")))
                .scalars()
                .all()
            )
            for run in running_runs:
                count += 1
                run.status = "failed"
                run.error = "interrupted_by_restart"
                run.ended_at = now
                task = await session.get(Task, run.task_id)
                acts = (
                    (
                        await session.execute(
                            select(AgentActivity).where(
                                AgentActivity.run_id == run.id,
                                AgentActivity.status == "running",
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                evs: list[dict] = []
                rev = task.revision if task else run.base_revision
                for act in acts:
                    act.status = "failed"
                    act.ended_at = now
                    evs.append(
                        await append_event(
                            session,
                            task_id=run.task_id,
                            event_type="activity.failed",
                            actor="system",
                            actor_id=None,
                            revision=rev,
                            run_id=run.id,
                            payload={"activity_id": act.id, "reason": "interrupted_by_restart"},
                        )
                    )
                if task is not None and task.active_run_id == run.id:
                    old_status = task.status
                    task.status = "failed"
                    task.active_run_id = None
                    task.updated_at = now
                    evs.append(
                        await append_event(
                            session,
                            task_id=task.id,
                            event_type="run.failed",
                            actor="system",
                            actor_id=None,
                            revision=rev,
                            run_id=run.id,
                            payload={"run_id": run.id, "reason": "interrupted_by_restart"},
                        )
                    )
                    evs.append(
                        await append_event(
                            session,
                            task_id=task.id,
                            event_type="task.status_changed",
                            actor="system",
                            actor_id=None,
                            revision=rev,
                            run_id=run.id,
                            payload={"from": old_status, "to": "failed", "reason": "interrupted_by_restart"},
                        )
                    )
                published.append((run.task_id, evs))
    for tid, evs in published:
        event_bus.publish_many(tid, evs)
    return count
