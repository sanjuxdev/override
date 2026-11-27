from datetime import datetime, timedelta, timezone

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings, get_settings
from app.db.models import Base, Profile
from app.db.session import get_db
from app.main import create_app

TEST_JWT_SECRET = "test-secret-key-with-at-least-32-bytes"
TEST_USER_ID = "00000000-0000-0000-0000-000000000001"
TEST_VIEWER_ID = "00000000-0000-0000-0000-000000000002"


def make_token(sub: str, exp_delta_seconds: int = 3600, aud: str = "authenticated") -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": sub,
        "aud": aud,
        "email": "manager@override.local",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=exp_delta_seconds)).timestamp()),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


@pytest.fixture
async def auth_client():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        session.add_all(
            [
                Profile(id=TEST_USER_ID, full_name="Asha Rao", role="operations_manager"),
                Profile(id=TEST_VIEWER_ID, full_name="Vikram Sen", role="viewer"),
            ]
        )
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
        yield client

    await engine.dispose()


async def test_health_no_auth(auth_client: AsyncClient):
    resp = await auth_client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


async def test_me_valid_token(auth_client: AsyncClient):
    token = make_token(TEST_USER_ID)
    resp = await auth_client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == TEST_USER_ID
    assert data["full_name"] == "Asha Rao"
    assert data["role"] == "operations_manager"


async def test_me_missing_token(auth_client: AsyncClient):
    resp = await auth_client.get("/api/v1/me")
    assert resp.status_code == 401
    body = resp.json()
    assert body["error"]["code"] == "unauthenticated"


async def test_me_expired_token(auth_client: AsyncClient):
    token = make_token(TEST_USER_ID, exp_delta_seconds=-60)
    resp = await auth_client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "unauthenticated"


async def test_me_invalid_token(auth_client: AsyncClient):
    resp = await auth_client.get(
        "/api/v1/me", headers={"Authorization": "Bearer not-a-valid-jwt"}
    )
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "unauthenticated"
