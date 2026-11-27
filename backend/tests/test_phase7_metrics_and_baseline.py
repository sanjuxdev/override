import csv
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.tasks import get_llm, get_sf
from app.config import Settings, get_settings
from app.db.models import Base, Profile
from app.db.session import get_db
from app.main import create_app
from app.services.runner import runner
from db.seed import seed_scenario
from scripts.compare import run_comparison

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


class BaselineFakeInterpreterLLM:
    async def run_with_tools(self, *, messages, tools):
        raise NotImplementedError

    async def structured_output(self, *, messages, json_schema: dict[str, Any]) -> dict[str, Any]:
        user_msg = messages[-1]["content"]
        if "Reserve" in user_msg:
            return {
                "drafts": [
                    {
                        "type": "reserve_stock",
                        "params": {
                            "product_id": "CU-450",
                            "customer_id": "CUST-APEX",
                            "quantity": 100,
                            "warehouse_id": "BLR",
                        },
                    }
                ],
                "resolved_notes": [],
                "ambiguities": [],
            }
        return {
            "drafts": [
                {
                    "type": "allow_transfer",
                    "params": {"from_warehouse_id": "MYS", "to_warehouse_id": "BLR"},
                },
                {
                    "type": "transport_budget",
                    "params": {"max_cost": 4800, "currency": "INR"},
                },
            ],
            "resolved_notes": [],
            "ambiguities": [],
        }


@pytest.fixture
async def phase7_env(tmp_path):
    db_url = f"sqlite+aiosqlite:///{tmp_path / 'test_p7.db'}"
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

    def override_llm():
        return BaselineFakeInterpreterLLM()

    def override_settings():
        return Settings(
            database_url=db_url,
            supabase_jwt_secret=TEST_JWT_SECRET,
            agent_mode="scripted",
            allow_scripted_agent=True,
            agent_step_min_duration_ms=30,
        )

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_sf] = override_sf
    app.dependency_overrides[get_llm] = override_llm
    app.dependency_overrides[get_settings] = override_settings

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client, tmp_path

    runner.cancel_all()
    await engine.dispose()


async def test_baseline_rejects_direct_constraints_and_compare_script_writes_csv(phase7_env):
    client, tmp_path = phase7_env
    token = make_token()
    headers = {"Authorization": f"Bearer {token}"}

    # Verify baseline mode rejects direct constraint & parse endpoints
    r_b = await client.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "title": "Baseline check",
            "goal": "Investigate.",
            "subject_shipment_id": "SHP-1001",
            "mode": "baseline",
        },
    )
    assert r_b.status_code == 201
    b_id = r_b.json()["id"]

    r_parse = await client.post(
        f"/api/v1/tasks/{b_id}/constraints/parse",
        headers=headers,
        json={"text": "Reserve 100 units"},
    )
    assert r_parse.status_code == 409
    assert r_parse.json()["error"]["code"] == "invalid_transition"

    # Wait for baseline task's initial run to finish before reset-demo
    from scripts.compare import _wait_for_idle

    await _wait_for_idle(client, headers, b_id)

    # Run comparison script end-to-end in scripted engine-only mode
    out_dir = tmp_path / "eval_out"
    csv_path = await run_comparison(
        client,
        token=token,
        scenario="S1",
        repetitions=1,
        output_dir=out_dir,
    )
    assert csv_path.exists()
    with csv_path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 4  # 3 collaborative offsets + 1 baseline
    assert all(r["correct"] == "1" for r in rows)
