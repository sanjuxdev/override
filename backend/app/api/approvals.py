from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.tasks import get_sf
from app.auth import AuthenticatedUser, get_current_user, require_role
from app.config import Settings, get_settings
from app.db.models import ActionExecution, Approval, PlanVersion, Shipment, Task
from app.db.session import get_db
from app.errors import DomainError
from app.schemas.governance import GlobalApprovalListOut, GlobalApprovalOut
from app.services.events import event_bus
from app.services.execution import decide_approval
from app.services.inventory import InventoryAvailability, load_inventory_availability
from app.services.runner import runner

router = APIRouter(prefix="/api/v1/approvals", tags=["approvals"])

APPROVAL_STATUSES = {"pending", "approved", "rejected", "invalidated"}


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _compute_expected_state_change(
    *,
    approval: Approval,
    pv_result: dict[str, Any],
    inv_items: list[InventoryAvailability],
    executions: list[ActionExecution],
) -> dict[str, Any]:
    option = next(
        (o for o in pv_result.get("options", []) if o.get("option_id") == approval.option_id),
        None,
    )
    avail_after: dict[str, int] = (
        option.get("metrics", {}).get("available_after", {}) if option else {}
    )

    if approval.status == "approved" and executions:
        before_by_wh: dict[str, int] = {}
        on_hand_alloc_delta: dict[str, int] = defaultdict(int)
        for ex in executions:
            if ex.action_type == "create_stock_transfer":
                wh = ex.before_state.get("warehouse_id")
                avail = ex.before_state.get("available")
                if isinstance(wh, str) and isinstance(avail, int):
                    before_by_wh[wh] = avail
            elif ex.action_type == "allocate_order":
                for src in ex.payload.get("sources", []):
                    if src.get("type") == "on_hand":
                        wh = src.get("warehouse_id")
                        qty = src.get("quantity", 0)
                        if isinstance(wh, str) and isinstance(qty, int):
                            on_hand_alloc_delta[wh] += qty

        current_avail = {item.warehouse_id: item.available for item in inv_items}
        inv_changes: list[dict[str, Any]] = []
        for wh_id, after_val in avail_after.items():
            if wh_id in before_by_wh:
                before_val = before_by_wh[wh_id]
            elif wh_id in on_hand_alloc_delta:
                before_val = after_val + on_hand_alloc_delta[wh_id]
            else:
                before_val = current_avail.get(wh_id, after_val)
            if after_val != before_val:
                inv_changes.append(
                    {
                        "warehouse_id": wh_id,
                        "available_before": before_val,
                        "available_after": after_val,
                    }
                )
        return {"inventory": inv_changes}

    inv_changes = []
    for item in inv_items:
        after_val = avail_after.get(item.warehouse_id, item.available)
        if after_val != item.available:
            inv_changes.append(
                {
                    "warehouse_id": item.warehouse_id,
                    "available_before": item.available,
                    "available_after": after_val,
                }
            )
    return {"inventory": inv_changes}


@router.get("", response_model=GlobalApprovalListOut)
async def list_approvals(
    status: str | None = Query(default=None),
    task_id: str | None = Query(default=None),
    _user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> GlobalApprovalListOut:
    stmt = (
        select(
            Approval,
            Task.title,
            Task.subject_shipment_id,
            PlanVersion.version,
            PlanVersion.result,
        )
        .join(Task, Approval.task_id == Task.id)
        .join(PlanVersion, Approval.plan_version_id == PlanVersion.id)
        .order_by(Approval.created_at.desc())
    )

    if status is not None and status.strip() != "":
        normalized_status = status.strip().lower()
        if normalized_status not in APPROVAL_STATUSES:
            raise DomainError(
                400,
                "validation_error",
                f"Invalid approval status '{status}'. Expected one of: pending, approved, rejected, invalidated.",
            )
        stmt = stmt.where(Approval.status == normalized_status)

    if task_id is not None and task_id.strip() != "":
        stmt = stmt.where(Approval.task_id == task_id.strip())

    rows = (await db.execute(stmt)).all()
    if not rows:
        return GlobalApprovalListOut(approvals=[])

    shipment_ids = {shipment_id for _, _, shipment_id, _, _ in rows}
    shipments = (
        (await db.execute(select(Shipment).where(Shipment.id.in_(shipment_ids)))).scalars().all()
    )
    product_by_shipment = {s.id: s.product_id for s in shipments}

    inv_by_product: dict[str, list[InventoryAvailability]] = {}
    for pid in set(product_by_shipment.values()):
        inv_by_product[pid] = await load_inventory_availability(
            db, product_id=pid, stale_hours=settings.stale_inventory_hours
        )

    approved_ids = [ap.id for ap, *_ in rows if ap.status == "approved"]
    execs_by_approval: dict[str, list[ActionExecution]] = defaultdict(list)
    if approved_ids:
        exec_rows = (
            (
                await db.execute(
                    select(ActionExecution).where(ActionExecution.approval_id.in_(approved_ids))
                )
            )
            .scalars()
            .all()
        )
        for ex in exec_rows:
            execs_by_approval[ex.approval_id].append(ex)

    approvals_out: list[GlobalApprovalOut] = []
    for ap, task_title, shipment_id, plan_version, pv_result in rows:
        pid = product_by_shipment.get(shipment_id)
        inv_items = inv_by_product.get(pid, []) if pid else []
        expected_state_change = _compute_expected_state_change(
            approval=ap,
            pv_result=pv_result or {},
            inv_items=inv_items,
            executions=execs_by_approval.get(ap.id, []),
        )
        created_at = _ensure_utc(ap.created_at)
        assert created_at is not None
        approvals_out.append(
            GlobalApprovalOut(
                id=ap.id,
                task_id=ap.task_id,
                task_title=task_title,
                task_revision=ap.task_revision,
                plan_version_id=ap.plan_version_id,
                plan_version=plan_version,
                option_id=ap.option_id,
                proposed_actions=ap.proposed_actions,
                expected_state_change=expected_state_change,
                payload_hash=ap.payload_hash,
                status=ap.status,
                requested_by=ap.requested_by,
                decided_by=ap.decided_by,
                decision_reason=ap.decision_reason,
                created_at=created_at,
                decided_at=_ensure_utc(ap.decided_at),
            )
        )

    return GlobalApprovalListOut(approvals=approvals_out)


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
