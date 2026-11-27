from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.db.models import (
    ActionExecution,
    Approval,
    CustomerOrder,
    InventoryRecord,
    OrderAllocation,
    PlanVersion,
    StockTransfer,
    Task,
    TransferLane,
    Vehicle,
)
from app.errors import DomainError
from app.services.collaboration import (
    _supersede_and_start_next_run,
    lock_task_for_update,
    validate_transition,
)
from app.services.events import append_event
from app.services.hashing import hash_payload
from app.services.inventory import (
    load_inventory_availability,
    load_shipment,
    load_transfer_lanes,
    load_vehicles,
)
from app.services.planning import actions_for_option


async def select_plan_option(
    session: AsyncSession,
    *,
    task_id: str,
    version: int,
    expected_revision: int,
    option_id: str,
    user_id: str,
    stale_hours: int = 24,
) -> dict[str, Any]:
    task = await lock_task_for_update(session, task_id)
    validate_transition(task.status, "awaiting_approval")
    if task.revision != expected_revision:
        raise DomainError(
            409, "revision_conflict", "Task was changed.", {"current_revision": task.revision}
        )

    pv = (
        await session.execute(
            select(PlanVersion).where(
                PlanVersion.task_id == task_id,
                PlanVersion.version == version,
                PlanVersion.status == "current",
            )
        )
    ).scalar_one_or_none()
    if pv is None:
        raise DomainError(422, "option_not_selectable", f"Plan version {version} is not current.")

    rejected_ids = {r.get("option_id") for r in (pv.rejected_options or [])}
    if option_id in rejected_ids:
        raise DomainError(422, "option_not_selectable", f"Option '{option_id}' was rejected.")

    option = next(
        (o for o in pv.result.get("options", []) if o["option_id"] == option_id),
        None,
    )
    if option is None:
        raise DomainError(422, "option_not_selectable", f"Option '{option_id}' not found.")
    if not option.get("compliant"):
        raise DomainError(
            422, "option_not_selectable", f"Option '{option_id}' is not compliant."
        )

    shipment = await load_shipment(session, task.subject_shipment_id)
    if shipment is None:
        raise DomainError(404, "not_found", "Subject shipment not found.")
    day0 = shipment.original_eta - timedelta(days=1)
    lanes = await load_transfer_lanes(session, to_warehouse_id=shipment.destination_warehouse_id)
    vehicles = await load_vehicles(session)

    proposed_actions = actions_for_option(
        option, day0=day0, shipment=shipment, lanes=lanes, vehicles=vehicles
    )
    payload_hash = hash_payload(proposed_actions)

    inv = await load_inventory_availability(
        session, product_id=shipment.product_id, stale_hours=stale_hours
    )
    avail_after = option.get("metrics", {}).get("available_after", {})
    inv_changes = []
    for item in inv:
        after_val = avail_after.get(item.warehouse_id, item.available)
        if after_val != item.available:
            inv_changes.append(
                {
                    "warehouse_id": item.warehouse_id,
                    "available_before": item.available,
                    "available_after": after_val,
                }
            )
    expected_state_change = {"inventory": inv_changes}

    now = datetime.now(timezone.utc)
    ap_id = str(uuid.uuid4())
    approval = Approval(
        id=ap_id,
        task_id=task_id,
        plan_version_id=pv.id,
        option_id=option_id,
        task_revision=task.revision,
        proposed_actions=proposed_actions,
        payload_hash=payload_hash,
        status="pending",
        requested_by=user_id,
        created_at=now,
    )
    session.add(approval)

    old_status = task.status
    task.status = "awaiting_approval"
    task.updated_at = now
    await session.flush()

    ev1 = await append_event(
        session,
        task_id=task_id,
        event_type="plan.option_selected",
        actor="human",
        actor_id=user_id,
        revision=task.revision,
        run_id=None,
        payload={"version": version, "option_id": option_id, "reason": None},
    )
    ev2 = await append_event(
        session,
        task_id=task_id,
        event_type="approval.requested",
        actor="system",
        actor_id=None,
        revision=task.revision,
        run_id=None,
        payload={"approval_id": ap_id, "version": version, "option_id": option_id},
    )
    ev3 = await append_event(
        session,
        task_id=task_id,
        event_type="task.status_changed",
        actor="system",
        actor_id=None,
        revision=task.revision,
        run_id=None,
        payload={"from": old_status, "to": "awaiting_approval", "reason": "option_selected"},
    )

    return {
        "approval": {
            "id": ap_id,
            "status": "pending",
            "plan_version": version,
            "option_id": option_id,
            "task_revision": task.revision,
            "payload_hash": payload_hash,
            "proposed_actions": proposed_actions,
            "expected_state_change": expected_state_change,
        },
        "status": "awaiting_approval",
        "events": [ev1, ev2, ev3],
    }


async def decide_approval(
    session: AsyncSession,
    *,
    approval_id: str,
    decision: str,
    reason: str | None,
    user_id: str,
    settings: Settings,
) -> dict[str, Any]:
    approval = await session.get(Approval, approval_id)
    if approval is None:
        raise DomainError(404, "not_found", f"Approval '{approval_id}' not found.")

    task = await lock_task_for_update(session, approval.task_id)
    if approval.status != "pending" or approval.task_revision != task.revision:
        raise DomainError(
            409, "approval_not_pending", "Approval is no longer pending for the current revision."
        )

    now = datetime.now(timezone.utc)

    if decision == "reject":
        if not reason or not reason.strip():
            raise DomainError(400, "validation_error", "A reason is required when rejecting.")
        validate_transition(task.status, "active")
        approval.status = "rejected"
        approval.decided_by = user_id
        approval.decided_at = now
        approval.decision_reason = reason.strip()

        ev_rej = await append_event(
            session,
            task_id=task.id,
            event_type="approval.rejected",
            actor="human",
            actor_id=user_id,
            revision=task.revision,
            run_id=None,
            payload={"approval_id": approval.id, "reason": approval.decision_reason},
        )
        sup_id, new_run_id, _, sup_events = await _supersede_and_start_next_run(
            session,
            task=task,
            reason_event_type="approval.rejected",
            reason_seq=ev_rej["seq"],
            settings=settings,
        )
        return {
            "status": "rejected",
            "new_run_id": new_run_id,
            "superseded_run_id": sup_id,
            "events": [ev_rej, *sup_events],
        }

    if decision != "approve":
        raise DomainError(400, "validation_error", f"Unknown decision '{decision}'.")

    validate_transition(task.status, "executing")

    # Recompute actions from the stored PlanVersion option and verify payload_hash
    pv = await session.get(PlanVersion, approval.plan_version_id)
    if pv is None:
        raise DomainError(404, "not_found", "Referenced plan version not found.")
    option = next(
        (o for o in pv.result.get("options", []) if o["option_id"] == approval.option_id),
        None,
    )
    shipment = await load_shipment(session, task.subject_shipment_id)
    if option is None or shipment is None:
        raise DomainError(409, "approval_payload_mismatch", "Plan option or shipment missing.")

    day0 = shipment.original_eta - timedelta(days=1)
    lanes = await load_transfer_lanes(session, to_warehouse_id=shipment.destination_warehouse_id)
    vehicles = await load_vehicles(session)
    recomputed_actions = actions_for_option(
        option, day0=day0, shipment=shipment, lanes=lanes, vehicles=vehicles
    )
    recomputed_hash = hash_payload(recomputed_actions)

    if recomputed_hash != approval.payload_hash:
        approval.status = "invalidated"
        task.status = "awaiting_human"
        task.updated_at = now
        ev_inv = await append_event(
            session,
            task_id=task.id,
            event_type="approval.invalidated",
            actor="system",
            actor_id=None,
            revision=task.revision,
            run_id=None,
            payload={"approval_id": approval.id, "reason": "approval_payload_mismatch"},
        )
        return {
            "error": DomainError(
                409,
                "approval_payload_mismatch",
                "Proposed actions no longer match the approved payload hash.",
            ),
            "events": [ev_inv],
        }

    # Lock inventory records and revalidate stock
    inv_rows = (
        (
            await session.execute(
                select(InventoryRecord)
                .where(InventoryRecord.product_id == shipment.product_id)
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    inv_map = {r.warehouse_id: r for r in inv_rows}
    lane_map = {
        l.id: l
        for l in (await session.execute(select(TransferLane))).scalars().all()
    }

    # Revalidate stock availability before applying any mutations
    validation_error: str | None = None
    for action in recomputed_actions:
        if action["type"] == "create_stock_transfer":
            lane = lane_map.get(action["lane_id"])
            if lane is None:
                validation_error = f"Transfer lane '{action['lane_id']}' not found."
                break
            src_inv = inv_map.get(lane.from_warehouse_id)
            avail = (src_inv.on_hand - src_inv.reserved - src_inv.blocked) if src_inv else 0
            if avail < action["quantity"]:
                validation_error = (
                    f"Insufficient available stock at {lane.from_warehouse_id}: "
                    f"requested {action['quantity']}, available {avail}."
                )
                break
        elif action["type"] == "allocate_order":
            for src in action["sources"]:
                if src["type"] == "on_hand":
                    wh_inv = inv_map.get(src["warehouse_id"])
                    avail = (wh_inv.on_hand - wh_inv.reserved - wh_inv.blocked) if wh_inv else 0
                    if avail < src["quantity"]:
                        validation_error = (
                            f"Insufficient on-hand stock at {src['warehouse_id']}: "
                            f"requested {src['quantity']}, available {avail}."
                        )
                        break
            if validation_error:
                break

    if validation_error is not None:
        approval.status = "invalidated"
        ev_fail = await append_event(
            session,
            task_id=task.id,
            event_type="action.failed",
            actor="system",
            actor_id=None,
            revision=task.revision,
            run_id=None,
            payload={"approval_id": approval.id, "reason": validation_error},
        )
        ev_inv = await append_event(
            session,
            task_id=task.id,
            event_type="approval.invalidated",
            actor="system",
            actor_id=None,
            revision=task.revision,
            run_id=None,
            payload={"approval_id": approval.id, "reason": "execution_validation_failed"},
        )
        # Transition executing -> awaiting_human -> active (replan)
        task.status = "awaiting_human"
        _, new_run_id, _, sup_events = await _supersede_and_start_next_run(
            session,
            task=task,
            reason_event_type="execution_validation_failed",
            reason_seq=ev_fail["seq"],
            settings=settings,
        )
        return {
            "error": DomainError(422, "execution_validation_failed", validation_error),
            "new_run_id": new_run_id,
            "events": [ev_fail, ev_inv, *sup_events],
        }

    # Execute all actions atomically
    events: list[dict[str, Any]] = []
    executions_out: list[dict[str, Any]] = []
    created_transfer_ids: list[str] = []

    ev_approved = await append_event(
        session,
        task_id=task.id,
        event_type="approval.approved",
        actor="human",
        actor_id=user_id,
        revision=task.revision,
        run_id=None,
        payload={"approval_id": approval.id, "reason": reason},
    )
    events.append(ev_approved)

    for action in recomputed_actions:
        exec_id = str(uuid.uuid4())
        atype = action["type"]

        if atype == "create_stock_transfer":
            lane = lane_map[action["lane_id"]]
            src_inv = inv_map[lane.from_warehouse_id]
            before = {
                "warehouse_id": src_inv.warehouse_id,
                "on_hand": src_inv.on_hand,
                "available": src_inv.on_hand - src_inv.reserved - src_inv.blocked,
            }
            src_inv.on_hand -= action["quantity"]
            transfer_id = str(uuid.uuid4())
            created_transfer_ids.append(transfer_id)
            session.add(
                StockTransfer(
                    id=transfer_id,
                    lane_id=lane.id,
                    product_id=action["product_id"],
                    quantity=action["quantity"],
                    cost=Decimal(str(action["cost"])),
                    vehicle_id=action.get("vehicle_id"),
                    status="in_transit",
                    eta=date.fromisoformat(action["eta"]),
                    approval_id=approval.id,
                    created_at=now,
                )
            )
            if action.get("vehicle_id"):
                veh = await session.get(Vehicle, action["vehicle_id"])
                if veh is not None:
                    veh.status = "assigned"
            after = {
                "warehouse_id": src_inv.warehouse_id,
                "on_hand": src_inv.on_hand,
                "available": src_inv.on_hand - src_inv.reserved - src_inv.blocked,
                "transfer_id": transfer_id,
            }
            summary = f"Created transfer {action['quantity']} units on {lane.id}"

        elif atype == "allocate_order":
            order = await session.get(CustomerOrder, action["order_id"])
            assert order is not None
            before = {"order_id": order.id, "status": order.status}
            for src in action["sources"]:
                if src["type"] == "on_hand":
                    wh_inv = inv_map[src["warehouse_id"]]
                    wh_inv.reserved += src["quantity"]
                    ref = src["warehouse_id"]
                else:
                    ref = created_transfer_ids[0] if created_transfer_ids else "transfer"
                session.add(
                    OrderAllocation(
                        id=str(uuid.uuid4()),
                        order_id=order.id,
                        source_type=src["type"],
                        source_ref=ref,
                        quantity=src["quantity"],
                        approval_id=approval.id,
                    )
                )
            order.status = "allocated"
            after = {"order_id": order.id, "status": order.status}
            summary = f"Allocated {action['quantity']} units to {order.id}"

        else:  # reschedule_order
            order = await session.get(CustomerOrder, action["order_id"])
            assert order is not None
            before = {
                "order_id": order.id,
                "status": order.status,
                "promised_date": order.promised_date.isoformat(),
            }
            order.promised_date = date.fromisoformat(action["promised_date"])
            order.status = "delayed"
            after = {
                "order_id": order.id,
                "status": order.status,
                "promised_date": order.promised_date.isoformat(),
            }
            summary = f"Rescheduled {order.id} to {order.promised_date.isoformat()}"

        session.add(
            ActionExecution(
                id=exec_id,
                approval_id=approval.id,
                task_id=task.id,
                action_type=atype,
                payload=action,
                before_state=before,
                after_state=after,
                status="executed",
                executed_at=now,
            )
        )
        executions_out.append({"id": exec_id, "action_type": atype, "status": "executed"})
        events.append(
            await append_event(
                session,
                task_id=task.id,
                event_type="action.executed",
                actor="system",
                actor_id=None,
                revision=task.revision,
                run_id=None,
                payload={"execution_id": exec_id, "action_type": atype, "summary": summary},
            )
        )

    approval.status = "approved"
    approval.decided_by = user_id
    approval.decided_at = now
    approval.decision_reason = reason
    task.status = "completed"
    task.updated_at = now

    events.append(
        await append_event(
            session,
            task_id=task.id,
            event_type="task.status_changed",
            actor="system",
            actor_id=None,
            revision=task.revision,
            run_id=None,
            payload={"from": "executing", "to": "completed", "reason": "actions_executed"},
        )
    )

    return {
        "approval_id": approval.id,
        "status": "approved",
        "decided_by": user_id,
        "decided_at": now.isoformat().replace("+00:00", "Z"),
        "executions": executions_out,
        "task_status": "completed",
        "events": events,
    }
