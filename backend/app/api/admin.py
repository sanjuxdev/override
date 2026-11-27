from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import AuthenticatedUser, require_role
from app.db.session import get_db
from app.schemas.operations import ResetDemoOut
from app.services.runner import runner
from db.seed import seed_scenario

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


@router.post("/reset-demo", response_model=ResetDemoOut)
async def reset_demo(
    scenario: str = Query(default="S1"),
    _user: AuthenticatedUser = Depends(require_role("operations_manager")),
    db: AsyncSession = Depends(get_db),
) -> ResetDemoOut:
    runner.cancel_all()
    day0 = await seed_scenario(db, scenario=scenario)
    await db.commit()
    return ResetDemoOut(reset=True, scenario=scenario.upper(), day0=day0)
