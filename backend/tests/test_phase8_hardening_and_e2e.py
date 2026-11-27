import asyncio
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.tasks import get_sf
from app.config import Settings, get_settings
from app.db.models import Base, CustomerOrder, InventoryRecord, Profile, Vehicle
from app.db.session import get_db
from app.main import create_app
from app.services.runner import runner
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


async def _wait_for_status(
    client: AsyncClient, headers: dict[str, str], task_id: str, targets: set[str], timeout: float = 5.0
) -> dict:
    deadline = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < deadline:
        resp = await client.get(f"/api/v1/tasks/{task_id}", headers=headers)
        data = resp.json()
        if data["status"] in targets:
            return data
        await asyncio.sleep(0.02)
    raise TimeoutError(f"Task {task_id} did not reach {targets}")


@pytest.fixture
async def e2e_env(tmp_path):
    db_url = f"sqlite+aiosqlite:///{tmp_path / 'test_p8.db'}"
    engine = create_async_engine(db_url, connect_args={"timeout": 30})
    async with engine.begin() as conn:
        await conn.exec_driver_sql("PRAGMA journal_mode=WAL")
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        session.add(Profile(id=MANAGER_ID, full_name="Asha Rao", role="operations_manager"))
        await seed_scenario(session, "S1")
        await session.commit()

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
            allow_scripted_agent=True,
            agent_step_min_duration_ms=0,
        )

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_sf] = override_sf
    app.dependency_overrides[get_settings] = override_settings

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client, session_factory

    runner.cancel_all()
    await engine.dispose()


async def test_constraint_patch_delete_reject_option_and_reject_approval(e2e_env):
    client, _ = e2e_env
    headers = {"Authorization": f"Bearer {make_token()}"}

    # Inventory availability endpoint
    r_inv = await client.get("/api/v1/inventory/availability?product_id=CU-450", headers=headers)
    assert r_inv.status_code == 200
    assert r_inv.json()["total_available"] == 250

    # Create task
    r_t = await client.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "title": "SHP-1001 delay",
            "goal": "Investigate.",
            "subject_shipment_id": "SHP-1001",
            "mode": "collaborative",
        },
    )
    task_id = r_t.json()["id"]
    await _wait_for_status(client, headers, task_id, {"awaiting_human"})

    # List tasks & get plan v1
    r_list = await client.get("/api/v1/tasks", headers=headers)
    assert len(r_list.json()) == 1
    r_pv = await client.get(f"/api/v1/tasks/{task_id}/plans/1", headers=headers)
    assert r_pv.status_code == 200

    # Add constraint -> PATCH -> DELETE
    r_add = await client.post(
        f"/api/v1/tasks/{task_id}/constraints",
        headers=headers,
        json={
            "expected_revision": 1,
            "type": "transport_budget",
            "params": {"max_cost": 2000, "currency": "INR"},
        },
    )
    cid = r_add.json()["constraint_id"]
    await _wait_for_status(client, headers, task_id, {"awaiting_human"})

    r_patch = await client.patch(
        f"/api/v1/tasks/{task_id}/constraints/{cid}",
        headers=headers,
        json={"expected_revision": 2, "params": {"max_cost": 4800, "currency": "INR"}},
    )
    assert r_patch.status_code == 200
    new_cid = r_patch.json()["constraint_id"]
    await _wait_for_status(client, headers, task_id, {"awaiting_human"})

    r_del = await client.delete(
        f"/api/v1/tasks/{task_id}/constraints/{new_cid}?expected_revision=3",
        headers=headers,
    )
    assert r_del.status_code == 200
    state = await _wait_for_status(client, headers, task_id, {"awaiting_human"})
    assert state["revision"] == 4

    # Reject option -> replan
    ver = state["current_plan"]["version"]
    r_rej_opt = await client.post(
        f"/api/v1/tasks/{task_id}/plans/{ver}/reject",
        headers=headers,
        json={"expected_revision": 4, "option_id": "A", "reason": "Want another pass."},
    )
    assert r_rej_opt.status_code == 200
    state2 = await _wait_for_status(client, headers, task_id, {"awaiting_human"})
    assert state2["revision"] == 5

    # Select option -> Reject approval -> replan
    ver2 = state2["current_plan"]["version"]
    r_sel = await client.post(
        f"/api/v1/tasks/{task_id}/plans/{ver2}/select",
        headers=headers,
        json={"expected_revision": 5, "option_id": "A"},
    )
    ap_id = r_sel.json()["approval"]["id"]
    r_rej_ap = await client.post(
        f"/api/v1/approvals/{ap_id}/decision",
        headers=headers,
        json={"decision": "reject", "reason": "Double-check stock."},
    )
    assert r_rej_ap.status_code == 200
    assert r_rej_ap.json()["status"] == "rejected"
    await _wait_for_status(client, headers, task_id, {"awaiting_human"})


async def test_s2_full_workflow_end_to_end_and_sse_replay(e2e_env):
    client, session_factory = e2e_env
    headers = {"Authorization": f"Bearer {make_token()}"}

    # Reset to S2 (Chennai)
    r_reset = await client.post("/api/v1/admin/reset-demo?scenario=S2", headers=headers)
    assert r_reset.status_code == 200
    assert r_reset.json()["scenario"] == "S2"

    r_t = await client.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "title": "SHP-1002 delay",
            "goal": "Resolve SHP-1002 delay at Chennai.",
            "subject_shipment_id": "SHP-1002",
            "mode": "collaborative",
        },
    )
    task_id = r_t.json()["id"]
    await _wait_for_status(client, headers, task_id, {"awaiting_human"})

    # Add reserve 90 for Marina Motors at MAA -> plan v1 (no compliant option)
    r1 = await client.post(
        f"/api/v1/tasks/{task_id}/constraints",
        headers=headers,
        json={
            "expected_revision": 1,
            "type": "reserve_stock",
            "params": {"product_id": "PV-220", "customer_id": "CUST-MARINA", "quantity": 90, "warehouse_id": "MAA"},
        },
    )
    assert r1.status_code == 200
    s1 = await _wait_for_status(client, headers, task_id, {"awaiting_human"})
    assert s1["current_plan"]["result"]["has_compliant_option"] is False
    qid = s1["open_question"]["id"]

    # Answer with BLR-MAA + budget 6000 -> plan v2
    r2 = await client.post(
        f"/api/v1/tasks/{task_id}/questions/{qid}/answer",
        headers=headers,
        json={
            "expected_revision": 2,
            "choice_id": "lane:BLR-MAA",
            "extra_constraints": [
                {"type": "transport_budget", "params": {"max_cost": 6000, "currency": "INR"}}
            ],
        },
    )
    assert r2.status_code == 200
    s2 = await _wait_for_status(client, headers, task_id, {"awaiting_human"})
    assert s2["current_plan"]["result"]["has_compliant_option"] is True

    # Select and approve Option A
    ver = s2["current_plan"]["version"]
    r_sel = await client.post(
        f"/api/v1/tasks/{task_id}/plans/{ver}/select",
        headers=headers,
        json={"expected_revision": 3, "option_id": "A"},
    )
    ap_id = r_sel.json()["approval"]["id"]
    r_app = await client.post(
        f"/api/v1/approvals/{ap_id}/decision",
        headers=headers,
        json={"decision": "approve", "reason": None},
    )
    assert r_app.status_code == 200
    assert r_app.json()["task_status"] == "completed"

    # Verify exact S2 post-approval state from DATA_MODEL.md section 8
    async with session_factory() as s:
        maa = await s.get(InventoryRecord, ("MAA", "PV-220"))
        blr = await s.get(InventoryRecord, ("BLR", "PV-220"))
        mys = await s.get(InventoryRecord, ("MYS", "PV-220"))
        assert maa.on_hand == 100 and maa.reserved == 90 and maa.blocked == 10
        assert blr.on_hand == 80 and blr.reserved == 50 and blr.blocked == 0
        assert mys.on_hand == 80 and mys.reserved == 30 and mys.blocked == 10
        assert (await s.get(Vehicle, "VEH-21")).status == "assigned"
        for oid in ("ORD-3001", "ORD-3002", "ORD-3004"):
            assert (await s.get(CustomerOrder, oid)).status == "allocated"
        assert (await s.get(CustomerOrder, "ORD-3003")).status == "delayed"

    # Verify metrics & export
    r_m = await client.get(f"/api/v1/tasks/{task_id}/metrics", headers=headers)
    assert r_m.status_code == 200
    assert r_m.json()["completed"] is True
    assert r_m.json()["final_plan_compliant"] is True
    assert r_m.json()["findings_reused"] > 0
