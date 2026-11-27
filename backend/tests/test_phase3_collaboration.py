import asyncio
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.tasks import get_sf
from app.config import Settings, get_settings
from app.db.models import AgentActivity, AgentRun, Base, Profile, Task, TaskEvent
from app.db.session import get_db
from app.main import create_app
from app.services.collaboration import StaleRunError, commit_run_output
from app.services.events import append_event
from app.services.runner import fail_orphaned_runs, runner
from db.seed import seed_scenario

TEST_JWT_SECRET = "test-secret-key-with-at-least-32-bytes"
MANAGER_ID = "00000000-0000-0000-0000-000000000001"


def make_token(sub: str = MANAGER_ID) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": sub,
            "aud": "authenticated",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(hours=1)).timestamp()),
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )


async def _wait_for_task_status(
    client: AsyncClient, headers: dict[str, str], task_id: str, target_statuses: set[str], timeout: float = 5.0
) -> dict:
    deadline = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < deadline:
        resp = await client.get(f"/api/v1/tasks/{task_id}", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        if data["status"] in target_statuses:
            return data
        await asyncio.sleep(0.02)
    raise TimeoutError(f"Task {task_id} did not reach {target_statuses} within {timeout}s")


@pytest.fixture
async def collab_env(tmp_path):
    db_url = f"sqlite+aiosqlite:///{tmp_path / 'test_collab.db'}"
    engine = create_async_engine(db_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        session.add(Profile(id=MANAGER_ID, full_name="Asha Rao", role="operations_manager"))
        await seed_scenario(session, "S1")
        await session.commit()

    def build_app(step_delay_ms: int = 0, allow_scripted: bool = True):
        app = create_app()

        async def override_db():
            async with session_factory() as session:
                yield session

        def override_sf():
            return session_factory

        def override_settings():
            return Settings(
                database_url=db_url,
                supabase_jwt_secret=TEST_JWT_SECRET,
                agent_mode="scripted",
                allow_scripted_agent=allow_scripted,
                agent_step_min_duration_ms=step_delay_ms,
            )

        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_sf] = override_sf
        app.dependency_overrides[get_settings] = override_settings
        return app

    yield build_app, session_factory
    runner.cancel_all()
    await engine.dispose()


async def test_interruption_supersedes_run_reuses_findings_and_completes_workflow(collab_env):
    build_app, session_factory = collab_env
    # Use 60ms pacing so we can deterministically interrupt during run 1's 2nd activity
    app = build_app(step_delay_ms=60)
    headers = {"Authorization": f"Bearer {make_token()}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Create task -> run 1 starts
        resp = await client.post(
            "/api/v1/tasks",
            headers=headers,
            json={
                "title": "SHP-1001 delay",
                "goal": "Investigate SHP-1001 delay and recommend plan.",
                "subject_shipment_id": "SHP-1001",
                "mode": "collaborative",
            },
        )
        assert resp.status_code == 201
        task_id = resp.json()["id"]

        # Wait until at least 1st activity completes and 2nd is running
        for _ in range(50):
            async with session_factory() as s:
                acts = (
                    (
                        await s.execute(
                            select(AgentActivity)
                            .where(AgentActivity.task_id == task_id)
                            .order_by(AgentActivity.started_at)
                        )
                    )
                    .scalars()
                    .all()
                )
                if len(acts) >= 2 and acts[0].status == "completed" and acts[1].status == "running":
                    break
            await asyncio.sleep(0.02)

        # 2. Interrupt with reserve_stock for Apex Motors
        resp_int = await client.post(
            f"/api/v1/tasks/{task_id}/constraints",
            headers=headers,
            json={
                "expected_revision": 1,
                "type": "reserve_stock",
                "params": {
                    "product_id": "CU-450",
                    "customer_id": "CUST-APEX",
                    "quantity": 100,
                    "warehouse_id": "BLR",
                },
            },
        )
        assert resp_int.status_code == 200
        int_data = resp_int.json()
        assert int_data["revision"] == 2
        assert int_data["superseded_run_id"] is not None
        assert int_data["new_run_id"] is not None

        # Wait for run 2 to finish -> plan v1 (no compliant option) + open question
        state = await _wait_for_task_status(client, headers, task_id, {"awaiting_human"})
        assert state["revision"] == 2
        assert state["current_plan"]["version"] == 1
        assert state["current_plan"]["result"]["has_compliant_option"] is False
        assert state["open_question"] is not None
        assert state["open_question"]["kind"] == "no_compliant_option"
        choice_ids = [c["id"] for c in state["open_question"]["choices"]]
        assert "lane:MYS-BLR" in choice_ids

        # Verify event order from interruption: constraint.added, run.superseded, activity.discarded, run.started
        async with session_factory() as s:
            evs = (
                (
                    await s.execute(
                        select(TaskEvent)
                        .where(TaskEvent.task_id == task_id)
                        .order_by(TaskEvent.seq)
                    )
                )
                .scalars()
                .all()
            )
            ev_types = [e.type for e in evs]
            idx_added = ev_types.index("constraint.added")
            assert ev_types[idx_added + 1] == "run.superseded"
            assert ev_types[idx_added + 2] == "activity.discarded"
            assert ev_types[idx_added + 3] == "run.started"

            # Run 2 did not repeat get_shipment (reused from run 1)
            r2_tools = [
                a.tool
                for a in (
                    await s.execute(
                        select(AgentActivity).where(
                            AgentActivity.run_id == int_data["new_run_id"],
                            AgentActivity.status == "completed",
                        )
                    )
                )
                .scalars()
                .all()
            ]
            assert "get_shipment" not in r2_tools
            assert "generate_plan_options" in r2_tools

        # 3. Stale revision returns 409
        resp_stale = await client.post(
            f"/api/v1/tasks/{task_id}/constraints",
            headers=headers,
            json={
                "expected_revision": 1,
                "type": "exclude_warehouse",
                "params": {"warehouse_id": "MAA"},
            },
        )
        assert resp_stale.status_code == 409
        assert resp_stale.json()["error"]["code"] == "revision_conflict"
        assert resp_stale.json()["error"]["details"]["current_revision"] == 2

        # 4. Answer question with MYS-BLR + budget 4800 -> plan v2
        qid = state["open_question"]["id"]
        resp_ans = await client.post(
            f"/api/v1/tasks/{task_id}/questions/{qid}/answer",
            headers=headers,
            json={
                "expected_revision": 2,
                "choice_id": "lane:MYS-BLR",
                "extra_constraints": [
                    {"type": "transport_budget", "params": {"max_cost": 4800, "currency": "INR"}}
                ],
                "note": "Mysuru only.",
            },
        )
        assert resp_ans.status_code == 200
        assert resp_ans.json()["revision"] == 3

        state2 = await _wait_for_task_status(client, headers, task_id, {"awaiting_human"})
        assert state2["current_plan"]["version"] == 2
        assert state2["current_plan"]["result"]["has_compliant_option"] is True
        assert state2["current_plan"]["changes"] is not None
        assert len(state2["current_plan"]["result"]["options"]) == 2
        assert state2["current_plan"]["result"]["options"][0]["metrics"]["orders_on_time"] == 3

        # 5. What-if evaluation changes no state
        resp_wi = await client.post(
            f"/api/v1/tasks/{task_id}/scenarios/evaluate",
            headers=headers,
            json={
                "add": [{"type": "transport_budget", "params": {"max_cost": 6000, "currency": "INR"}}],
                "remove_constraint_ids": [],
            },
        )
        assert resp_wi.status_code == 200
        assert resp_wi.json()["result"]["options"][0]["metrics"]["orders_on_time"] == 4


async def test_stale_run_error_guard_blocks_late_writes(collab_env):
    build_app, session_factory = collab_env
    app = build_app(step_delay_ms=0)
    headers = {"Authorization": f"Bearer {make_token()}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/tasks",
            headers=headers,
            json={
                "title": "SHP-1001 delay",
                "goal": "Investigate delay.",
                "subject_shipment_id": "SHP-1001",
                "mode": "collaborative",
            },
        )
        task_id = resp.json()["id"]
        old_run_id = resp.json()["active_run"]["id"]
        await _wait_for_task_status(client, headers, task_id, {"awaiting_human"})

        # Now force a late write using old_run_id and base_revision=1
        async def _late_write(session: AsyncSession, task: Task):
            task.status = "completed"  # must NOT be persisted
            return [
                await append_event(
                    session,
                    task_id=task.id,
                    event_type="plan.published",
                    actor="agent",
                    actor_id=None,
                    revision=task.revision,
                    run_id=old_run_id,
                    payload={},
                )
            ]

        with pytest.raises(StaleRunError):
            await commit_run_output(
                session_factory,
                task_id=task_id,
                run_id=old_run_id,
                base_revision=1,
                write_fn=_late_write,
            )

        # Verify task status remained awaiting_human and stale_result.discarded was logged
        resp_after = await client.get(f"/api/v1/tasks/{task_id}", headers=headers)
        assert resp_after.json()["status"] == "awaiting_human"
        async with session_factory() as s:
            stale_evs = (
                (
                    await s.execute(
                        select(TaskEvent).where(
                            TaskEvent.task_id == task_id,
                            TaskEvent.type == "stale_result.discarded",
                        )
                    )
                )
                .scalars()
                .all()
            )
            assert len(stale_evs) == 1


async def test_control_pause_resume_cancel_and_restart_recovery(collab_env):
    build_app, session_factory = collab_env
    app = build_app(step_delay_ms=40)
    headers = {"Authorization": f"Bearer {make_token()}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/tasks",
            headers=headers,
            json={
                "title": "SHP-1001 delay",
                "goal": "Investigate.",
                "subject_shipment_id": "SHP-1001",
                "mode": "collaborative",
            },
        )
        task_id = resp.json()["id"]

        # Pause while active
        resp_p = await client.post(
            f"/api/v1/tasks/{task_id}/control",
            headers=headers,
            json={"expected_revision": 1, "action": "pause"},
        )
        assert resp_p.status_code == 200
        assert resp_p.json()["status"] == "paused"

        # Disallowed transition: pause while already paused -> 409 invalid_transition
        resp_bad = await client.post(
            f"/api/v1/tasks/{task_id}/control",
            headers=headers,
            json={"expected_revision": 1, "action": "pause"},
        )
        assert resp_bad.status_code == 409
        assert resp_bad.json()["error"]["code"] == "invalid_transition"

        # Resume -> runs to awaiting_human
        resp_r = await client.post(
            f"/api/v1/tasks/{task_id}/control",
            headers=headers,
            json={"expected_revision": 1, "action": "resume"},
        )
        assert resp_r.status_code == 200
        assert resp_r.json()["status"] == "active"
        await _wait_for_task_status(client, headers, task_id, {"awaiting_human"})

        # Simulate orphaned running run from restart
        async with session_factory() as s:
            async with s.begin():
                t = await s.get(Task, task_id)
                assert t is not None
                orphan_run = AgentRun(
                    id="orphan-run-1",
                    task_id=task_id,
                    kind="replan",
                    base_revision=t.revision,
                    status="running",
                    trigger={},
                    agent_mode="scripted",
                )
                s.add(orphan_run)
                t.status = "active"
                t.active_run_id = "orphan-run-1"

        count = await fail_orphaned_runs(session_factory)
        assert count == 1

        resp_failed = await client.get(f"/api/v1/tasks/{task_id}", headers=headers)
        assert resp_failed.json()["status"] == "failed"

        # Retry from failed
        resp_retry = await client.post(
            f"/api/v1/tasks/{task_id}/control",
            headers=headers,
            json={"expected_revision": 1, "action": "retry"},
        )
        assert resp_retry.status_code == 200
        await _wait_for_task_status(client, headers, task_id, {"awaiting_human"})

        # Cancel task
        resp_c = await client.post(
            f"/api/v1/tasks/{task_id}/control",
            headers=headers,
            json={"expected_revision": 1, "action": "cancel"},
        )
        assert resp_c.status_code == 200
        assert resp_c.json()["status"] == "cancelled"


async def test_scripted_agent_disabled_by_default(collab_env):
    build_app, _ = collab_env
    app = build_app(step_delay_ms=0, allow_scripted=False)
    headers = {"Authorization": f"Bearer {make_token()}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/tasks",
            headers=headers,
            json={
                "title": "SHP-1001 delay",
                "goal": "Investigate.",
                "subject_shipment_id": "SHP-1001",
                "mode": "collaborative",
            },
        )
        assert resp.status_code == 500
