from datetime import datetime, timedelta, timezone

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings, get_settings
from app.db.models import Base, InventoryRecord, Profile
from app.db.session import get_db
from app.main import create_app
from db.seed import seed_scenario

TEST_JWT_SECRET = "test-secret-key-with-at-least-32-bytes"
MANAGER_ID = "00000000-0000-0000-0000-000000000001"
VIEWER_ID = "00000000-0000-0000-0000-000000000002"


def make_token(sub: str) -> str:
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


@pytest.fixture
async def ops_client():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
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

    def override_settings():
        return Settings(
            database_url="sqlite+aiosqlite:///:memory:",
            supabase_jwt_secret=TEST_JWT_SECRET,
        )

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_settings] = override_settings

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client, session_factory

    await engine.dispose()


async def test_snapshot_s1_shape_and_values(ops_client):
    client, _ = ops_client
    token = make_token(VIEWER_ID)
    resp = await client.get(
        "/api/v1/operations/snapshot",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["simulated"] is True
    assert data["scenario"] == "S1"
    assert len(data["warehouses"]) == 3
    assert len(data["shipments"]) == 1
    assert data["shipments"][0]["id"] == "SHP-1001"
    assert len(data["orders"]) == 4
    assert len(data["lanes"]) == 2
    inv_by_wh = {row["warehouse_id"]: row for row in data["inventory"]}
    assert inv_by_wh["BLR"]["available"] == 50
    assert inv_by_wh["BLR"]["incoming"] == 150
    assert inv_by_wh["MYS"]["available"] == 160
    assert inv_by_wh["MAA"]["available"] == 40


async def test_seed_idempotency_s1_and_s2(ops_client):
    client, session_factory = ops_client
    async with session_factory() as session:
        await seed_scenario(session, "S1")
        await seed_scenario(session, "S1")
        await session.commit()

    token = make_token(MANAGER_ID)
    resp = await client.get(
        "/api/v1/operations/snapshot",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert len(resp.json()["orders"]) == 4

    async with session_factory() as session:
        await seed_scenario(session, "S2")
        await seed_scenario(session, "S2")
        await session.commit()

    resp2 = await client.get(
        "/api/v1/operations/snapshot",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert data2["scenario"] == "S2"
    assert data2["shipments"][0]["id"] == "SHP-1002"
    inv_by_wh = {row["warehouse_id"]: row for row in data2["inventory"]}
    assert inv_by_wh["MAA"]["available"] == 50
    assert inv_by_wh["MAA"]["incoming"] == 130
    assert inv_by_wh["BLR"]["available"] == 130
    assert inv_by_wh["MYS"]["available"] == 40


async def test_reset_demo_restores_modified_state_and_enforces_role(ops_client):
    client, session_factory = ops_client
    viewer_token = make_token(VIEWER_ID)
    manager_token = make_token(MANAGER_ID)

    # Viewer cannot reset
    resp_forbidden = await client.post(
        "/api/v1/admin/reset-demo?scenario=S1",
        headers={"Authorization": f"Bearer {viewer_token}"},
    )
    assert resp_forbidden.status_code == 403
    assert resp_forbidden.json()["error"]["code"] == "forbidden"

    # Mutate inventory manually
    async with session_factory() as session:
        rec = await session.get(InventoryRecord, ("BLR", "CU-450"))
        assert rec is not None
        rec.on_hand = 999
        await session.commit()

    # Manager resets to S1
    resp_reset = await client.post(
        "/api/v1/admin/reset-demo?scenario=S1",
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    assert resp_reset.status_code == 200
    assert resp_reset.json()["reset"] is True
    assert resp_reset.json()["scenario"] == "S1"

    resp_snap = await client.get(
        "/api/v1/operations/snapshot",
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    inv_by_wh = {row["warehouse_id"]: row for row in resp_snap.json()["inventory"]}
    assert inv_by_wh["BLR"]["on_hand"] == 120
    assert inv_by_wh["BLR"]["available"] == 50
