from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.tasks import get_llm, get_sf
from app.config import Settings, get_settings
from app.db.models import Base, Profile, TaskEvent
from app.db.session import get_db
from app.main import create_app
from app.services.agent.explanation_check import check_explanation_numbers
from app.services.agent.llm import LLMToolResponse, ToolCallRequest
from app.services.agent.orchestrator import run_llm_agent
from app.services.collaboration import create_task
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


class FakeLLMClient:
    def __init__(self, *, invented_figure: bool = False, ambiguous: bool = False) -> None:
        self.invented_figure = invented_figure
        self.ambiguous = ambiguous
        self.step = 0

    async def run_with_tools(
        self, *, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> LLMToolResponse:
        self.step += 1
        if self.step == 1:
            return LLMToolResponse(
                content=None,
                tool_calls=[
                    ToolCallRequest(
                        id="c1",
                        name="get_shipment",
                        arguments={"shipment_id": "SHP-1001"},
                    )
                ],
            )
        if self.step == 2:
            return LLMToolResponse(
                content=None,
                tool_calls=[
                    ToolCallRequest(
                        id="c2",
                        name="generate_plan_options",
                        arguments={},
                    )
                ],
            )
        prose = (
            "We can allocate 1 of 4 orders on time; 999 units are extra."
            if self.invented_figure
            else "Option A allocates 1 of 4 orders on time, leaving 150 units late."
        )
        return LLMToolResponse(
            content=None,
            tool_calls=[
                ToolCallRequest(
                    id="c3",
                    name="publish_plan",
                    arguments={"explanation": prose},
                )
            ],
        )

    async def structured_output(
        self, *, messages: list[dict[str, Any]], json_schema: dict[str, Any]
    ) -> dict[str, Any]:
        if self.ambiguous:
            return {
                "drafts": [],
                "resolved_notes": [],
                "ambiguities": ["Which customer should be prioritised?"],
            }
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
            "resolved_notes": [
                "Customer matched: Apex Motors (CUST-APEX)",
                "Warehouse not stated; using BLR",
            ],
            "ambiguities": [],
        }


def test_explanation_number_check():
    plan_res = {
        "demand": {"orders": 4, "units": 200},
        "options": [{"metrics": {"total_cost": 4800, "orders_on_time": 3, "units_late": 30}}],
        "relaxations": [{"current_value": 4800, "required_value": 6000}],
    }
    ok, offending = check_explanation_numbers(
        "Option A covers 3 of 4 orders at ₹4,800; full coverage needs ₹6,000 (₹1,200 more).",
        [],
        plan_res,
    )
    assert ok is True
    assert offending == []

    bad_ok, bad_off = check_explanation_numbers(
        "Option A covers 3 of 4 orders at ₹9,999.",
        [],
        plan_res,
    )
    assert bad_ok is False
    assert "9,999" in bad_off


@pytest.fixture
async def phase4_env(tmp_path):
    db_url = f"sqlite+aiosqlite:///{tmp_path / 'test_p4.db'}"
    engine = create_async_engine(db_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        session.add(Profile(id=MANAGER_ID, full_name="Asha Rao", role="operations_manager"))
        await seed_scenario(session, "S1")
        await session.commit()

    def build_app(fake_llm: FakeLLMClient):
        app = create_app()

        async def override_db():
            async with session_factory() as session:
                yield session

        def override_sf():
            return session_factory

        def override_llm():
            return fake_llm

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
        app.dependency_overrides[get_llm] = override_llm
        app.dependency_overrides[get_settings] = override_settings
        return app

    yield build_app, session_factory
    runner.cancel_all()
    await engine.dispose()


async def test_orchestrator_with_fake_llm_and_explanation_rejection(phase4_env):
    _, session_factory = phase4_env
    settings = Settings(agent_mode="llm", llm_api_key="fake", agent_step_min_duration_ms=0)

    async with session_factory() as s:
        async with s.begin():
            from app.schemas.tasks import TaskMode

            task, run, _ = await create_task(
                s,
                title="SHP-1001 delay",
                goal="Investigate delay.",
                subject_shipment_id="SHP-1001",
                mode=TaskMode.collaborative,
                user_id=MANAGER_ID,
                settings=settings,
            )
            task_id, run_id = task.id, run.id

    fake_llm = FakeLLMClient(invented_figure=True)
    await run_llm_agent(
        session_factory,
        task_id=task_id,
        run_id=run_id,
        settings=settings,
        llm_client=fake_llm,
    )

    async with session_factory() as s:
        evs = (
            (
                await s.execute(
                    select(TaskEvent).where(
                        TaskEvent.task_id == task_id,
                        TaskEvent.type == "explanation.rejected",
                    )
                )
            )
            .scalars()
            .all()
        )
        assert len(evs) == 1
        assert "999" in evs[0].payload["offending_figures"]


async def test_parse_read_only_and_ambiguity(phase4_env):
    build_app, _ = phase4_env
    headers = {"Authorization": f"Bearer {make_token()}"}

    # Unambiguous parse
    app = build_app(FakeLLMClient(ambiguous=False))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp_t = await client.post(
            "/api/v1/tasks",
            headers=headers,
            json={
                "title": "SHP-1001 delay",
                "goal": "Investigate.",
                "subject_shipment_id": "SHP-1001",
                "mode": "collaborative",
            },
        )
        task_id = resp_t.json()["id"]
        rev_before = resp_t.json()["revision"]

        resp_p = await client.post(
            f"/api/v1/tasks/{task_id}/constraints/parse",
            headers=headers,
            json={"text": "Reserve 100 units for Apex Motors"},
        )
        assert resp_p.status_code == 200
        pdata = resp_p.json()
        assert len(pdata["drafts"]) == 1
        assert pdata["drafts"][0]["type"] == "reserve_stock"
        assert pdata["feasibility"][0]["ok"] is False
        assert pdata["feasibility"][0]["requested"] == 100
        assert pdata["feasibility"][0]["available"] == 50

        # Verify parse changed no revision
        resp_after = await client.get(f"/api/v1/tasks/{task_id}", headers=headers)
        assert resp_after.json()["revision"] == rev_before

    # Ambiguous parse
    app_amb = build_app(FakeLLMClient(ambiguous=True))
    async with AsyncClient(transport=ASGITransport(app=app_amb), base_url="http://test") as client:
        resp_a = await client.post(
            f"/api/v1/tasks/{task_id}/constraints/parse",
            headers=headers,
            json={"text": "Prioritise the big customer"},
        )
        assert resp_a.status_code == 200
        adata = resp_a.json()
        assert adata["drafts"] == []
        assert len(adata["ambiguities"]) == 1
