import asyncio
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.tasks import get_sf
from app.config import Settings, get_settings
from app.db.models import (
    ActionExecution,
    Approval,
    Base,
    CustomerOrder,
    InventoryRecord,
    Profile,
    StockTransfer,
    Vehicle,
)
from app.db.session import get_db
from app.main import create_app
from app.services.runner import runner
from db.seed import seed_scenario

TEST_JWT_SECRET = "test-secret-key-with-at-least-32-bytes"
MANAGER_ID = "00000000-0000-0000-0000-000000000001"
VIEWER_ID = "00000000-0000-0000-0000-000000000002"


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
async def exec_env(tmp_path):
    db_url = f"sqlite+aiosqlite:///{tmp_path / 'test_p5.db'}"
    engine = create_async_engine(db_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        session.add_all(
            [
                Profile(id=MANAGER_ID, full_name="Asha Rao", role="operations_manager"),
                Profile(id=VIEWER_ID, full_name="Vikram Sen", role="viewer"),
            ]
        )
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


async def _reach_plan_v2(client: AsyncClient, headers: dict[str, str]) -> tuple[str, int]:
    resp = await client.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "title": "SHP-1001 delay",
            "goal": "Investigate SHP-1001.",
            "subject_shipment_id": "SHP-1001",
            "mode": "collaborative",
        },
    )
    task_id = resp.json()["id"]
    await _wait_for_status(client, headers, task_id, {"awaiting_human"})

    # Add reserve_stock, allow_transfer, transport_budget
    r1 = await client.post(
        f"/api/v1/tasks/{task_id}/constraints",
        headers=headers,
        json={
            "expected_revision": 1,
            "type": "reserve_stock",
            "params": {"product_id": "CU-450", "customer_id": "CUST-APEX", "quantity": 100, "warehouse_id": "BLR"},
        },
    )
    await _wait_for_status(client, headers, task_id, {"awaiting_human"})
    r2 = await client.post(
        f"/api/v1/tasks/{task_id}/constraints",
        headers=headers,
        json={
            "expected_revision": r1.json()["revision"],
            "type": "allow_transfer",
            "params": {"from_warehouse_id": "MYS", "to_warehouse_id": "BLR"},
        },
    )
    await _wait_for_status(client, headers, task_id, {"awaiting_human"})
    r3 = await client.post(
        f"/api/v1/tasks/{task_id}/constraints",
        headers=headers,
        json={
            "expected_revision": r2.json()["revision"],
            "type": "transport_budget",
            "params": {"max_cost": 4800, "currency": "INR"},
        },
    )
    state = await _wait_for_status(client, headers, task_id, {"awaiting_human"})
    return task_id, state["current_plan"]["version"]


async def test_select_and_approve_option_a_executes_atomically(exec_env):
    client, session_factory = exec_env
    mgr_headers = {"Authorization": f"Bearer {make_token(MANAGER_ID)}"}
    viewer_headers = {"Authorization": f"Bearer {make_token(VIEWER_ID)}"}

    task_id, ver = await _reach_plan_v2(client, mgr_headers)

    # Viewer cannot select
    r_v = await client.post(
        f"/api/v1/tasks/{task_id}/plans/{ver}/select",
        headers=viewer_headers,
        json={"expected_revision": 4, "option_id": "A"},
    )
    assert r_v.status_code == 403

    # Manager selects Option A
    r_sel = await client.post(
        f"/api/v1/tasks/{task_id}/plans/{ver}/select",
        headers=mgr_headers,
        json={"expected_revision": 4, "option_id": "A"},
    )
    assert r_sel.status_code == 201
    ap_id = r_sel.json()["approval"]["id"]
    assert r_sel.json()["status"] == "awaiting_approval"

    # Viewer cannot approve
    r_va = await client.post(
        f"/api/v1/approvals/{ap_id}/decision",
        headers=viewer_headers,
        json={"decision": "approve", "reason": None},
    )
    assert r_va.status_code == 403

    # Manager approves
    r_app = await client.post(
        f"/api/v1/approvals/{ap_id}/decision",
        headers=mgr_headers,
        json={"decision": "approve", "reason": None},
    )
    assert r_app.status_code == 200
    assert r_app.json()["task_status"] == "completed"
    assert len(r_app.json()["executions"]) == 5

    # Verify exact post-approval inventory and order state from DATA_MODEL.md
    async with session_factory() as s:
        blr = await s.get(InventoryRecord, ("BLR", "CU-450"))
        mys = await s.get(InventoryRecord, ("MYS", "CU-450"))
        maa = await s.get(InventoryRecord, ("MAA", "CU-450"))
        assert blr.on_hand == 120 and blr.reserved == 110 and blr.blocked == 10
        assert mys.on_hand == 80 and mys.reserved == 40 and mys.blocked == 0
        assert maa.on_hand == 90 and maa.reserved == 30 and maa.blocked == 20

        transfers = (await s.execute(select(StockTransfer))).scalars().all()
        assert len(transfers) == 1
        assert transfers[0].quantity == 120
        assert transfers[0].vehicle_id == "VEH-07"

        veh = await s.get(Vehicle, "VEH-07")
        assert veh.status == "assigned"

        for oid in ("ORD-2001", "ORD-2002", "ORD-2004"):
            assert (await s.get(CustomerOrder, oid)).status == "allocated"
        assert (await s.get(CustomerOrder, "ORD-2003")).status == "delayed"

        execs = (await s.execute(select(ActionExecution))).scalars().all()
        assert len(execs) == 5


async def test_approval_invalidation_hash_mismatch_and_revalidation_failure(exec_env):
    client, session_factory = exec_env
    mgr_headers = {"Authorization": f"Bearer {make_token(MANAGER_ID)}"}

    task_id, ver = await _reach_plan_v2(client, mgr_headers)

    # 1. Select Option A -> change constraint -> approval becomes invalidated -> approve returns 409
    r_sel1 = await client.post(
        f"/api/v1/tasks/{task_id}/plans/{ver}/select",
        headers=mgr_headers,
        json={"expected_revision": 4, "option_id": "A"},
    )
    ap_id1 = r_sel1.json()["approval"]["id"]

    r_chg = await client.post(
        f"/api/v1/tasks/{task_id}/constraints",
        headers=mgr_headers,
        json={
            "expected_revision": 4,
            "type": "transport_budget",
            "params": {"max_cost": 4800, "currency": "INR"},
        },
    )
    assert r_chg.json()["invalidated_approval_id"] == ap_id1

    r_stale_ap = await client.post(
        f"/api/v1/approvals/{ap_id1}/decision",
        headers=mgr_headers,
        json={"decision": "approve", "reason": None},
    )
    assert r_stale_ap.status_code == 409
    assert r_stale_ap.json()["error"]["code"] == "approval_not_pending"

    state = await _wait_for_status(client, mgr_headers, task_id, {"awaiting_human"})
    ver2 = state["current_plan"]["version"]
    rev2 = state["revision"]

    # 2. Tamper payload_hash -> 409 approval_payload_mismatch
    r_sel2 = await client.post(
        f"/api/v1/tasks/{task_id}/plans/{ver2}/select",
        headers=mgr_headers,
        json={"expected_revision": rev2, "option_id": "A"},
    )
    ap_id2 = r_sel2.json()["approval"]["id"]
    async with session_factory() as s:
        async with s.begin():
            ap = await s.get(Approval, ap_id2)
            ap.payload_hash = "sha256:tampered"

    r_mismatch = await client.post(
        f"/api/v1/approvals/{ap_id2}/decision",
        headers=mgr_headers,
        json={"decision": "approve", "reason": None},
    )
    assert r_mismatch.status_code == 409
    assert r_mismatch.json()["error"]["code"] == "approval_payload_mismatch"

    # 3. Re-select and force revalidation failure (drain MYS stock) -> 422 + rollback + replan
    r_sel3 = await client.post(
        f"/api/v1/tasks/{task_id}/plans/{ver2}/select",
        headers=mgr_headers,
        json={"expected_revision": rev2, "option_id": "A"},
    )
    ap_id3 = r_sel3.json()["approval"]["id"]
    async with session_factory() as s:
        async with s.begin():
            mys = await s.get(InventoryRecord, ("MYS", "CU-450"))
            mys.on_hand = 50  # only 10 available now

    r_fail = await client.post(
        f"/api/v1/approvals/{ap_id3}/decision",
        headers=mgr_headers,
        json={"decision": "approve", "reason": None},
    )
    assert r_fail.status_code == 422
    assert r_fail.json()["error"]["code"] == "execution_validation_failed"

    # Nothing applied, approval invalidated, replan started
    async with session_factory() as s:
        assert (await s.get(Approval, ap_id3)).status == "invalidated"
        assert (await s.execute(select(StockTransfer))).scalars().all() == []
        assert (await s.get(InventoryRecord, ("MYS", "CU-450"))).on_hand == 50
