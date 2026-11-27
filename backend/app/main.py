from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.api import activity, admin, approvals, events, inventory, operations, parcels, tasks
from app.auth import AuthenticatedUser, get_current_user
from app.config import Settings, get_settings
from app.db.session import get_session_factory
from app.errors import (
    DomainError,
    domain_error_handler,
    unhandled_error_handler,
    validation_error_handler,
)
from app.schemas.governance import SettingsOut
from app.services.runner import fail_orphaned_runs, runner


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        await fail_orphaned_runs(get_session_factory())
    except Exception:
        # Database may not be initialized in unit tests that override get_db
        pass
    yield
    runner.cancel_all()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="OVERRIDE API",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(DomainError, domain_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)

    app.include_router(operations.router)
    app.include_router(inventory.router)
    app.include_router(parcels.router)
    app.include_router(tasks.router)
    app.include_router(approvals.router)
    app.include_router(activity.router)
    app.include_router(events.router)
    app.include_router(admin.router)

    @app.get("/api/v1/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/v1/me")
    async def me(user: AuthenticatedUser = Depends(get_current_user)) -> dict[str, str | None]:
        return {
            "id": user.id,
            "full_name": user.full_name,
            "role": user.role,
            "email": user.email,
        }

    @app.get("/api/v1/settings", response_model=SettingsOut)
    async def settings_endpoint(
        _user: AuthenticatedUser = Depends(get_current_user),
        cfg: Settings = Depends(get_settings),
    ) -> SettingsOut:
        return SettingsOut(
            simulated_data=True,
            agent_mode=cfg.agent_mode,
            allow_scripted_agent=cfg.allow_scripted_agent,
            stale_inventory_hours=cfg.stale_inventory_hours,
            llm_configured=bool(cfg.llm_api_key.strip()),
        )

    return app


app = create_app()
