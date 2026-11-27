import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.tasks import get_sf
from app.config import Settings, get_settings
from app.db.models import Base, Profile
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
    client: AsyncClient,
    headers: dict[str, str],
    task_id: str,
    targets: set[str],
    timeout: float = 5.0,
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
async def phase9_env(tmp_path):
    db_url = f"sqlite+aiosqlite:///{tmp_path / 'test_p9.db'}"
    engine = create_async_engine(db_url, connect_args={"timeout": 30})
    async with engine.begin() as conn:
        await conn.exec_driver_sql("PRAGMA journal_mode=WAL")
        await conn.exec_driver_sql("PRAGMA foreign_keys=ON")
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
    runtime_settings = {
        "llm_api_key": "",
    }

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
            stale_inventory_hours=24,
            llm_api_key=runtime_settings["llm_api_key"],
        )

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_sf] = override_sf
    app.dependency_overrides[get_settings] = override_settings

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client, session_factory, runtime_settings, app

    runner.cancel_all()
    await engine.dispose()


async def test_auth_and_role_gate_on_new_endpoints(phase9_env):
    client, _, _, _ = phase9_env

    # Unauthenticated requests must fail with 401 unauthenticated envelope
    unauth_calls = [
        client.get("/api/v1/parcels"),
        client.get("/api/v1/parcels/PCL-4001"),
        client.post(
            "/api/v1/parcels",
            json={
                "id": "PCL-9001",
                "current_location_name": "Hub",
                "position_lat": 12.97,
                "position_lng": 77.59,
                "transport_mode": "road",
            },
        ),
        client.get("/api/v1/approvals"),
        client.get("/api/v1/activity"),
        client.get("/api/v1/settings"),
    ]
    for coro in unauth_calls:
        resp = await coro
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "unauthenticated"

    viewer_headers = {"Authorization": f"Bearer {make_token(VIEWER_ID)}"}
    for path in (
        "/api/v1/parcels",
        "/api/v1/parcels/PCL-4001",
        "/api/v1/approvals",
        "/api/v1/activity",
        "/api/v1/settings",
    ):
        resp = await client.get(path, headers=viewer_headers)
        assert resp.status_code == 200

    # Viewer cannot create parcels
    resp_post = await client.post(
        "/api/v1/parcels",
        headers=viewer_headers,
        json={
            "id": "PCL-9001",
            "current_location_name": "Hub",
            "position_lat": 12.97,
            "position_lng": 77.59,
            "transport_mode": "road",
        },
    )
    assert resp_post.status_code == 403
    assert resp_post.json()["error"]["code"] == "forbidden"


async def test_seeded_parcels_s1_and_s2_cover_all_four_modes(phase9_env):
    client, _, _, _ = phase9_env
    mgr_headers = {"Authorization": f"Bearer {make_token(MANAGER_ID)}"}

    # S1 parcels
    r_s1 = await client.get("/api/v1/parcels", headers=mgr_headers)
    assert r_s1.status_code == 200
    body_s1 = r_s1.json()
    assert body_s1["simulated"] is True
    s1_parcels = body_s1["parcels"]
    assert {p["id"] for p in s1_parcels} == {"PCL-4001", "PCL-4002", "PCL-4003", "PCL-4004"}
    assert {p["transport_mode"] for p in s1_parcels} == {"road", "rail", "air", "sea"}
    for p in s1_parcels:
        assert p["simulated"] is True
        assert p["product_id"] == "CU-450"
        assert p["updated_at"].endswith("Z") or p["updated_at"].endswith("+00:00")
        assert set(p.keys()) == {
            "id",
            "description",
            "product_id",
            "quantity",
            "transport_mode",
            "status",
            "origin_name",
            "origin_lat",
            "origin_lng",
            "destination_name",
            "destination_lat",
            "destination_lng",
            "current_location_name",
            "position_lat",
            "position_lng",
            "vehicle_id",
            "shipment_id",
            "eta",
            "simulated",
            "updated_at",
        }

    # Operations snapshot remains untouched
    r_snap = await client.get("/api/v1/operations/snapshot", headers=mgr_headers)
    assert r_snap.status_code == 200
    assert "parcels" not in r_snap.json()

    # Reset to S2 and verify S2 4-mode parcels
    r_reset = await client.post("/api/v1/admin/reset-demo?scenario=S2", headers=mgr_headers)
    assert r_reset.status_code == 200
    r_s2 = await client.get("/api/v1/parcels", headers=mgr_headers)
    assert r_s2.status_code == 200
    s2_parcels = r_s2.json()["parcels"]
    assert {p["id"] for p in s2_parcels} == {"PCL-5001", "PCL-5002", "PCL-5003", "PCL-5004"}
    assert {p["transport_mode"] for p in s2_parcels} == {"road", "rail", "air", "sea"}
    assert all(p["product_id"] == "PV-220" for p in s2_parcels)


async def test_parcel_filtering_lookup_and_like_escaping(phase9_env):
    client, _, _, _ = phase9_env
    headers = {"Authorization": f"Bearer {make_token(VIEWER_ID)}"}

    # Mode canonical + aliases + empty
    r_road = await client.get("/api/v1/parcels?mode=road", headers=headers)
    assert [p["id"] for p in r_road.json()["parcels"]] == ["PCL-4001"]

    r_truck = await client.get("/api/v1/parcels?mode=truck", headers=headers)
    assert [p["id"] for p in r_truck.json()["parcels"]] == ["PCL-4001"]

    r_maritime = await client.get("/api/v1/parcels?mode=MARITIME", headers=headers)
    assert [p["id"] for p in r_maritime.json()["parcels"]] == ["PCL-4004"]

    r_empty_mode = await client.get("/api/v1/parcels?mode=", headers=headers)
    assert len(r_empty_mode.json()["parcels"]) == 4

    r_bad_mode = await client.get("/api/v1/parcels?mode=hovercraft", headers=headers)
    assert r_bad_mode.status_code == 400
    assert r_bad_mode.json()["error"]["code"] == "validation_error"

    # Status filter
    r_delayed = await client.get("/api/v1/parcels?status=delayed", headers=headers)
    assert [p["id"] for p in r_delayed.json()["parcels"]] == ["PCL-4004"]

    r_bad_status = await client.get("/api/v1/parcels?status=missing", headers=headers)
    assert r_bad_status.status_code == 400
    assert r_bad_status.json()["error"]["code"] == "validation_error"

    # Substring query across fields
    r_q1 = await client.get("/api/v1/parcels?q=Chitradurga", headers=headers)
    assert [p["id"] for p in r_q1.json()["parcels"]] == ["PCL-4001"]

    r_q2 = await client.get("/api/v1/parcels?q=PCL-4002", headers=headers)
    assert [p["id"] for p in r_q2.json()["parcels"]] == ["PCL-4002"]

    r_q3 = await client.get("/api/v1/parcels?q=Kochi", headers=headers)
    assert [p["id"] for p in r_q3.json()["parcels"]] == ["PCL-4004"]

    # Escaped SQL LIKE wildcards must not match all rows
    r_pct = await client.get("/api/v1/parcels?q=%25", headers=headers)
    assert r_pct.status_code == 200
    assert r_pct.json()["parcels"] == []

    r_under = await client.get("/api/v1/parcels?q=_", headers=headers)
    assert r_under.status_code == 200
    assert r_under.json()["parcels"] == []

    # Non-Latin UTF-8 search behaves cleanly
    r_utf8 = await client.get("/api/v1/parcels?q=बेंगलुरु", headers=headers)
    assert r_utf8.status_code == 200
    assert r_utf8.json()["parcels"] == []

    # Exact lookup & 404
    r_one = await client.get("/api/v1/parcels/PCL-4001", headers=headers)
    assert r_one.status_code == 200
    assert r_one.json()["transport_mode"] == "road"
    assert r_one.json()["simulated"] is True

    r_404 = await client.get("/api/v1/parcels/PCL-9999", headers=headers)
    assert r_404.status_code == 404
    assert r_404.json()["error"]["code"] == "not_found"


async def test_create_parcel_aliases_validation_and_reset_demo(phase9_env):
    client, _, _, _ = phase9_env
    mgr_headers = {"Authorization": f"Bearer {make_token(MANAGER_ID)}"}

    # Minimal create with alias "truck" and defaulted origin/destination
    r_create_1 = await client.post(
        "/api/v1/parcels",
        headers=mgr_headers,
        json={
            "id": "PCL-4099",
            "current_location_name": "Tumakuru Checkpoint",
            "position_lat": 13.3392,
            "position_lng": 77.1140,
            "transport_mode": "truck",
        },
    )
    assert r_create_1.status_code == 201
    p1 = r_create_1.json()
    assert p1["id"] == "PCL-4099"
    assert p1["transport_mode"] == "road"
    assert p1["status"] == "in_transit"
    assert p1["quantity"] == 1
    assert p1["simulated"] is True
    assert p1["origin_lat"] == pytest.approx(13.3392)
    assert p1["origin_lng"] == pytest.approx(77.1140)
    assert p1["destination_lat"] == pytest.approx(13.3392)
    assert p1["destination_lng"] == pytest.approx(77.1140)
    assert p1["origin_name"] == "Tumakuru Checkpoint"
    assert p1["destination_name"] == "Tumakuru Checkpoint"

    # Alias "MARITIME" + valid FKs
    r_create_2 = await client.post(
        "/api/v1/parcels",
        headers=mgr_headers,
        json={
            "id": "PCL-4098",
            "description": "Coastal Spare",
            "product_id": "CU-450",
            "quantity": 12,
            "transport_mode": "MARITIME",
            "status": "at_hub",
            "origin_name": "Mangaluru Port",
            "origin_lat": 12.9141,
            "origin_lng": 74.8560,
            "destination_name": "Bengaluru DC",
            "destination_lat": 12.9716,
            "destination_lng": 77.5946,
            "current_location_name": "New Mangalore Berth 4",
            "position_lat": 12.9270,
            "position_lng": 74.8120,
            "vehicle_id": "VEH-07",
            "shipment_id": "SHP-1001",
            "eta": "Day 2",
        },
    )
    assert r_create_2.status_code == 201
    assert r_create_2.json()["transport_mode"] == "sea"
    assert r_create_2.json()["status"] == "at_hub"

    # Duplicate ID -> 409 parcel_exists
    r_dup = await client.post(
        "/api/v1/parcels",
        headers=mgr_headers,
        json={
            "id": "PCL-4001",
            "current_location_name": "Anywhere",
            "position_lat": 12.0,
            "position_lng": 77.0,
            "transport_mode": "road",
        },
    )
    assert r_dup.status_code == 409
    assert r_dup.json()["error"]["code"] == "parcel_exists"

    # Validation failures -> 400 validation_error (never 500)
    bad_payloads = [
        {
            "id": "PCL-BAD-1",
            "current_location_name": "Hub",
            "position_lat": 12.0,
            "position_lng": 77.0,
            "transport_mode": "drone",
        },
        {
            "id": "PCL-BAD-2",
            "current_location_name": "Hub",
            "position_lat": 12.0,
            "position_lng": 77.0,
            "transport_mode": "road",
            "status": "lost",
        },
        {
            "id": "PCL-BAD-3",
            "current_location_name": "Hub",
            "position_lat": 91.0,
            "position_lng": 77.0,
            "transport_mode": "road",
        },
        {
            "id": "PCL-BAD-4",
            "current_location_name": "Hub",
            "position_lat": 12.0,
            "position_lng": 77.0,
            "transport_mode": "road",
            "quantity": 0,
        },
        {
            "id": "   ",
            "current_location_name": "Hub",
            "position_lat": 12.0,
            "position_lng": 77.0,
            "transport_mode": "road",
        },
        {
            "id": "PCL-BAD-5",
            "current_location_name": "Hub",
            "position_lat": 12.0,
            "position_lng": 77.0,
            "transport_mode": "road",
            "product_id": "UNKNOWN-SKU",
        },
        {
            "id": "PCL-BAD-6",
            "current_location_name": "Hub",
            "position_lat": 12.0,
            "position_lng": 77.0,
            "transport_mode": "road",
            "vehicle_id": "VEH-999",
        },
        {
            "id": "PCL-BAD-7",
            "current_location_name": "Hub",
            "position_lat": 12.0,
            "position_lng": 77.0,
            "transport_mode": "road",
            "shipment_id": "SHP-999",
        },
    ]
    for bad in bad_payloads:
        r_bad = await client.post("/api/v1/parcels", headers=mgr_headers, json=bad)
        assert r_bad.status_code == 400, f"Expected 400 for {bad}, got {r_bad.status_code}: {r_bad.text}"
        assert r_bad.json()["error"]["code"] == "validation_error"

    # Reset demo to S2 clears custom parcels and loads S2 4-mode parcels
    r_reset_s2 = await client.post("/api/v1/admin/reset-demo?scenario=S2", headers=mgr_headers)
    assert r_reset_s2.status_code == 200
    assert (await client.get("/api/v1/parcels/PCL-4099", headers=mgr_headers)).status_code == 404
    assert (await client.get("/api/v1/parcels/PCL-4001", headers=mgr_headers)).status_code == 404
    assert (await client.get("/api/v1/parcels/PCL-5001", headers=mgr_headers)).status_code == 200

    # Reset back to S1 restores PCL-4001..4004
    r_reset_s1 = await client.post("/api/v1/admin/reset-demo?scenario=S1", headers=mgr_headers)
    assert r_reset_s1.status_code == 200
    r_list = await client.get("/api/v1/parcels", headers=mgr_headers)
    assert {p["id"] for p in r_list.json()["parcels"]} == {
        "PCL-4001",
        "PCL-4002",
        "PCL-4003",
        "PCL-4004",
    }


async def test_global_approvals_activity_and_settings(phase9_env):
    client, _, runtime_settings, app = phase9_env
    mgr_headers = {"Authorization": f"Bearer {make_token(MANAGER_ID)}"}
    viewer_headers = {"Authorization": f"Bearer {make_token(VIEWER_ID)}"}

    # Empty approvals & activity initially
    assert (await client.get("/api/v1/approvals", headers=viewer_headers)).json() == {
        "approvals": []
    }
    assert (await client.get("/api/v1/activity", headers=viewer_headers)).json() == {"events": []}

    # Create a task and wait for plan v1
    r_task = await client.post(
        "/api/v1/tasks",
        headers=mgr_headers,
        json={
            "title": "Resolve SHP-1001 delay",
            "goal": "Protect BLR customer orders.",
            "subject_shipment_id": "SHP-1001",
            "mode": "collaborative",
        },
    )
    assert r_task.status_code == 201
    task_id = r_task.json()["id"]
    state = await _wait_for_status(client, mgr_headers, task_id, {"awaiting_human"})
    version = state["current_plan"]["version"]

    # Select option A -> pending approval
    r_sel = await client.post(
        f"/api/v1/tasks/{task_id}/plans/{version}/select",
        headers=mgr_headers,
        json={"expected_revision": state["revision"], "option_id": "A"},
    )
    assert r_sel.status_code == 201
    expected_change_from_select = r_sel.json()["approval"]["expected_state_change"]

    # Global approvals (viewer can read)
    r_ap_list = await client.get("/api/v1/approvals", headers=viewer_headers)
    assert r_ap_list.status_code == 200
    approvals = r_ap_list.json()["approvals"]
    assert len(approvals) == 1
    ap = approvals[0]
    assert set(ap.keys()) == {
        "id",
        "task_id",
        "task_title",
        "task_revision",
        "plan_version_id",
        "plan_version",
        "option_id",
        "proposed_actions",
        "expected_state_change",
        "payload_hash",
        "status",
        "requested_by",
        "decided_by",
        "decision_reason",
        "created_at",
        "decided_at",
    }
    assert ap["task_id"] == task_id
    assert ap["task_title"] == "Resolve SHP-1001 delay"
    assert ap["plan_version"] == version
    assert ap["status"] == "pending"
    assert ap["decided_by"] is None
    assert ap["decided_at"] is None
    assert ap["expected_state_change"] == expected_change_from_select

    # Approval filters
    assert len(
        (await client.get(f"/api/v1/approvals?status=pending&task_id={task_id}", headers=viewer_headers)).json()[
            "approvals"
        ]
    ) == 1
    assert (
        (await client.get("/api/v1/approvals?status=approved", headers=viewer_headers)).json()[
            "approvals"
        ]
        == []
    )
    r_bad_ap_status = await client.get("/api/v1/approvals?status=bogus", headers=viewer_headers)
    assert r_bad_ap_status.status_code == 400
    assert r_bad_ap_status.json()["error"]["code"] == "validation_error"

    # Approve and verify decided fields + reconstructed expected_state_change
    r_approve = await client.post(
        f"/api/v1/approvals/{ap['id']}/decision",
        headers=mgr_headers,
        json={"decision": "approve", "reason": "Proceed with option A"},
    )
    assert r_approve.status_code == 200

    r_ap_done = await client.get("/api/v1/approvals?status=approved", headers=viewer_headers)
    assert r_ap_done.status_code == 200
    done_list = r_ap_done.json()["approvals"]
    assert len(done_list) == 1
    done_ap = done_list[0]
    assert done_ap["status"] == "approved"
    assert done_ap["decided_by"] == MANAGER_ID
    assert done_ap["decided_at"] is not None
    assert done_ap["decision_reason"] == "Proceed with option A"
    assert len(done_ap["expected_state_change"]["inventory"]) >= 1

    # Global activity audit trail
    r_act = await client.get("/api/v1/activity", headers=viewer_headers)
    assert r_act.status_code == 200
    events = r_act.json()["events"]
    assert len(events) >= 4
    first_ev = events[0]
    assert set(first_ev.keys()) == {
        "id",
        "task_id",
        "task_title",
        "seq",
        "type",
        "actor",
        "actor_id",
        "revision",
        "run_id",
        "payload",
        "created_at",
    }
    assert first_ev["task_title"] == "Resolve SHP-1001 delay"
    # Verify descending seq order for the task
    seqs = [e["seq"] for e in events if e["task_id"] == task_id]
    assert seqs == sorted(seqs, reverse=True)

    # Activity filters & limit
    r_act_lim = await client.get(
        f"/api/v1/activity?task_id={task_id}&limit=3", headers=viewer_headers
    )
    assert r_act_lim.status_code == 200
    assert len(r_act_lim.json()["events"]) == 3

    r_act_human = await client.get("/api/v1/activity?actor=human", headers=viewer_headers)
    assert r_act_human.status_code == 200
    assert all(e["actor"] == "human" for e in r_act_human.json()["events"])

    r_act_type = await client.get(
        "/api/v1/activity?type=approval.approved", headers=viewer_headers
    )
    assert r_act_type.status_code == 200
    assert len(r_act_type.json()["events"]) == 1
    assert r_act_type.json()["events"][0]["type"] == "approval.approved"

    assert (await client.get("/api/v1/activity?limit=0", headers=viewer_headers)).status_code == 400
    assert (await client.get("/api/v1/activity?limit=501", headers=viewer_headers)).status_code == 400
    assert (await client.get("/api/v1/activity?actor=bogus", headers=viewer_headers)).status_code == 400

    # Second task with rejected approval -> multi-task activity ordering & status=rejected filter
    r_task2 = await client.post(
        "/api/v1/tasks",
        headers=mgr_headers,
        json={
            "title": "Second pass SHP-1001",
            "goal": "Check rejection trail.",
            "subject_shipment_id": "SHP-1001",
            "mode": "collaborative",
        },
    )
    assert r_task2.status_code == 201
    task2_id = r_task2.json()["id"]
    state2 = await _wait_for_status(client, mgr_headers, task2_id, {"awaiting_human"})
    r_sel2 = await client.post(
        f"/api/v1/tasks/{task2_id}/plans/{state2['current_plan']['version']}/select",
        headers=mgr_headers,
        json={"expected_revision": state2["revision"], "option_id": "A"},
    )
    assert r_sel2.status_code == 201
    ap2_id = r_sel2.json()["approval"]["id"]
    r_rej2 = await client.post(
        f"/api/v1/approvals/{ap2_id}/decision",
        headers=mgr_headers,
        json={"decision": "reject", "reason": "Verify rejection filter"},
    )
    assert r_rej2.status_code == 200
    await _wait_for_status(client, mgr_headers, task2_id, {"awaiting_human"})

    r_ap_rej = await client.get("/api/v1/approvals?status=rejected", headers=viewer_headers)
    assert r_ap_rej.status_code == 200
    rej_items = r_ap_rej.json()["approvals"]
    assert len(rej_items) == 1
    assert rej_items[0]["id"] == ap2_id
    assert rej_items[0]["decision_reason"] == "Verify rejection filter"

    r_act_all = await client.get("/api/v1/activity", headers=viewer_headers)
    assert r_act_all.status_code == 200
    all_events = r_act_all.json()["events"]
    assert {e["task_id"] for e in all_events} == {task_id, task2_id}
    timestamps = [e["created_at"] for e in all_events]
    assert timestamps == sorted(timestamps, reverse=True)

    # Settings endpoint (non-secret)
    r_set_1 = await client.get("/api/v1/settings", headers=viewer_headers)
    assert r_set_1.status_code == 200
    assert r_set_1.json() == {
        "simulated_data": True,
        "agent_mode": "scripted",
        "allow_scripted_agent": True,
        "stale_inventory_hours": 24,
        "llm_configured": False,
    }

    runtime_settings["llm_api_key"] = "sk-super-secret-value"
    r_set_2 = await client.get("/api/v1/settings", headers=viewer_headers)
    assert r_set_2.status_code == 200
    assert r_set_2.json()["llm_configured"] is True
    assert "sk-super-secret-value" not in r_set_2.text
    assert TEST_JWT_SECRET not in r_set_2.text

    # OpenAPI paths check
    openapi_paths = app.openapi()["paths"]
    for expected_path in (
        "/api/v1/parcels",
        "/api/v1/parcels/{parcel_id}",
        "/api/v1/approvals",
        "/api/v1/activity",
        "/api/v1/settings",
    ):
        assert expected_path in openapi_paths


def test_schema_sql_parcels_and_apply_split_safety():
    schema_path = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
    sql = schema_path.read_text(encoding="utf-8")
    statements = [s.strip() for s in sql.split(";") if s.strip()]
    assert any("CREATE TABLE IF NOT EXISTS parcels" in s for s in statements)
    assert any("idx_parcels_mode_status ON parcels (transport_mode, status)" in s for s in statements)
    assert any("ALTER TABLE parcels ENABLE ROW LEVEL SECURITY" in s for s in statements)
    # Every statement inside schema.sql should be syntactically intact after ';' split
    for stmt in statements:
        assert not stmt.startswith("'")
