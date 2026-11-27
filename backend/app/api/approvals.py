from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.tasks import get_sf
from app.auth import AuthenticatedUser, require_role
from app.config import Settings, get_settings
from app.db.session import get_db
from app.services.events import event_bus
from app.services.execution import decide_approval
from app.services.runner import runner

router = APIRouter(prefix="/api/v1/approvals", tags=["approvals"])


class ApprovalDecisionIn(BaseModel):
    decision: str
    reason: str | None = None


@router.post("/{approval_id}/decision")
async def approval_decision_endpoint(
    approval_id: str,
    body: ApprovalDecisionIn,
    user: AuthenticatedUser = Depends(require_role("operations_manager")),
    db: AsyncSession = Depends(get_db),
    sf: async_sessionmaker[AsyncSession] = Depends(get_sf),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    res = await decide_approval(
        db,
        approval_id=approval_id,
        decision=body.decision,
        reason=body.reason,
        user_id=user.id,
        settings=settings,
    )
    await db.commit()
    event_bus.publish_many(
        res["events"][0]["task_id"] if res.get("events") else "",
        res.get("events", []),
    )

    if res.get("new_run_id"):
        task_id = res["events"][0]["task_id"]
        runner.start_run(sf, task_id=task_id, run_id=res["new_run_id"], settings=settings)

    if "error" in res:
        raise res["error"]

    if res["status"] == "rejected":
        return {"status": "rejected", "new_run_id": res["new_run_id"]}

    return {
        "approval_id": res["approval_id"],
        "status": res["status"],
        "decided_by": res["decided_by"],
        "decided_at": res["decided_at"],
        "executions": res["executions"],
        "task_status": res["task_status"],
    }
