from datetime import date, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Shipment, Task, TaskConstraint
from app.errors import DomainError
from app.schemas.constraints import ActiveConstraint
from app.services.inventory import (
    load_affected_orders,
    load_inventory_availability,
    load_shipment,
    load_transfer_lanes,
)
from app.services.planning import generate_plan_result

INVESTIGATION_TOOLS = (
    "get_shipment",
    "get_affected_orders",
    "get_inventory_availability",
    "get_transfer_lanes",
)


async def _get_day0(session: AsyncSession) -> date:
    first_ship = (await session.execute(select(Shipment).order_by(Shipment.id))).scalars().first()
    if first_ship is not None:
        return first_ship.original_eta - timedelta(days=1)
    return date.today()


async def tool_get_shipment(session: AsyncSession, shipment_id: str) -> tuple[dict[str, Any], str]:
    ship = await load_shipment(session, shipment_id)
    if ship is None:
        raise DomainError(404, "not_found", f"Shipment '{shipment_id}' not found.")
    day0 = await _get_day0(session)
    orig_day = (ship.original_eta - day0).days
    curr_day = (ship.current_eta - day0).days
    result = {
        "id": ship.id,
        "product_id": ship.product_id,
        "quantity": ship.quantity,
        "destination_warehouse_id": ship.destination_warehouse_id,
        "status": ship.status,
        "original_eta": ship.original_eta.isoformat(),
        "current_eta": ship.current_eta.isoformat(),
        "original_eta_day": orig_day,
        "current_eta_day": curr_day,
        "delay_reason": ship.delay_reason,
    }
    summary = f"{ship.id} {ship.status}, new ETA Day {curr_day} ({ship.quantity} units to {ship.destination_warehouse_id})"
    return result, summary


async def tool_get_affected_orders(
    session: AsyncSession, shipment_id: str
) -> tuple[dict[str, Any], str]:
    orders = await load_affected_orders(session, shipment_id)
    day0 = await _get_day0(session)
    items = [
        {
            "id": o.id,
            "customer_id": o.customer_id,
            "customer_name": o.customer_name,
            "customer_priority": o.customer_priority,
            "product_id": o.product_id,
            "quantity": o.quantity,
            "fulfilment_warehouse_id": o.fulfilment_warehouse_id,
            "due_date": o.due_date.isoformat(),
            "due_day": (o.due_date - day0).days,
            "status": o.status,
        }
        for o in orders
    ]
    total_units = sum(o.quantity for o in orders)
    summary = f"{len(orders)} affected orders totalling {total_units} units"
    return {"shipment_id": shipment_id, "orders": items, "total_units": total_units}, summary


async def tool_get_inventory_availability(
    session: AsyncSession, product_id: str, stale_hours: int = 24
) -> tuple[dict[str, Any], str]:
    items = await load_inventory_availability(
        session, product_id=product_id, stale_hours=stale_hours
    )
    records = [
        {
            "warehouse_id": i.warehouse_id,
            "product_id": i.product_id,
            "on_hand": i.on_hand,
            "reserved": i.reserved,
            "blocked": i.blocked,
            "available": i.available,
            "incoming": i.incoming,
            "stale": i.stale,
        }
        for i in items
    ]
    total_avail = sum(i.available for i in items)
    stale_whs = [i.warehouse_id for i in items if i.stale]
    summary = f"Available {total_avail} units across {len(items)} warehouses"
    if stale_whs:
        summary += f" (stale: {', '.join(stale_whs)})"
    return {"product_id": product_id, "inventory": records, "total_available": total_avail}, summary


async def tool_get_transfer_lanes(
    session: AsyncSession,
    to_warehouse_id: str,
    product_id: str,
    stale_hours: int = 24,
) -> tuple[dict[str, Any], str]:
    lanes = await load_transfer_lanes(session, to_warehouse_id=to_warehouse_id)
    inv = await load_inventory_availability(
        session, product_id=product_id, stale_hours=stale_hours
    )
    avail_map = {i.warehouse_id: i.available for i in inv}
    items = [
        {
            "id": lane.id,
            "from_warehouse_id": lane.from_warehouse_id,
            "to_warehouse_id": lane.to_warehouse_id,
            "cost_per_unit": lane.cost_per_unit,
            "transit_days": lane.transit_days,
            "source_available": avail_map.get(lane.from_warehouse_id, 0),
        }
        for lane in lanes
    ]
    summary = f"{len(items)} transfer lanes into {to_warehouse_id}"
    return {"to_warehouse_id": to_warehouse_id, "lanes": items}, summary


async def tool_generate_plan_options(
    session: AsyncSession,
    task_id: str,
    evidence_activity_ids: list[str],
    stale_hours: int = 24,
) -> tuple[dict[str, Any], str]:
    task = await session.get(Task, task_id)
    if task is None:
        raise DomainError(404, "not_found", f"Task '{task_id}' not found.")

    shipment = await load_shipment(session, task.subject_shipment_id)
    if shipment is None:
        raise DomainError(404, "not_found", f"Shipment '{task.subject_shipment_id}' not found.")

    day0 = shipment.original_eta - timedelta(days=1)
    inventory = await load_inventory_availability(
        session, product_id=shipment.product_id, stale_hours=stale_hours
    )
    orders = await load_affected_orders(session, shipment.id)
    lanes = await load_transfer_lanes(session, to_warehouse_id=shipment.destination_warehouse_id)

    c_rows = (
        await session.execute(
            select(TaskConstraint)
            .where(TaskConstraint.task_id == task_id, TaskConstraint.status == "active")
            .order_by(TaskConstraint.created_at)
        )
    ).scalars().all()
    constraints = [
        ActiveConstraint(
            id=c.id,
            type=c.type,  # type: ignore[arg-type]
            params=c.params,
            status=c.status,
            source=c.source,
            source_text=c.source_text,
            added_at_revision=c.added_at_revision,
        )
        for c in c_rows
    ]

    result = generate_plan_result(
        day0=day0,
        shipment=shipment,
        inventory=inventory,
        orders=orders,
        lanes=lanes,
        constraints=constraints,
        evidence_activity_ids=evidence_activity_ids,
    )
    summary = (
        f"Generated {len(result['options'])} option(s); "
        f"compliant={'yes' if result['has_compliant_option'] else 'no'}"
    )
    return result, summary


async def build_question_choices(
    session: AsyncSession,
    shipment_id: str,
    stale_hours: int = 24,
) -> list[dict[str, Any]]:
    """Build backend-generated question choices from live operational data."""
    shipment = await load_shipment(session, shipment_id)
    if shipment is None:
        return []
    lanes = await load_transfer_lanes(session, to_warehouse_id=shipment.destination_warehouse_id)
    inv = await load_inventory_availability(
        session, product_id=shipment.product_id, stale_hours=stale_hours
    )
    avail_map = {i.warehouse_id: i.available for i in inv}

    choices: list[dict[str, Any]] = []
    for lane in lanes:
        src_avail = avail_map.get(lane.from_warehouse_id, 0)
        choices.append(
            {
                "id": f"lane:{lane.id}",
                "label": (
                    f"Allow transfer on {lane.id} ({lane.from_warehouse_id} to {lane.to_warehouse_id})"
                ),
                "facts": (
                    f"{src_avail} available, ₹{int(lane.cost_per_unit)} per unit, "
                    f"{lane.transit_days} day"
                ),
                "adds_constraints": [
                    {
                        "type": "allow_transfer",
                        "params": {
                            "from_warehouse_id": lane.from_warehouse_id,
                            "to_warehouse_id": lane.to_warehouse_id,
                        },
                    }
                ],
            }
        )
    choices.append(
        {
            "id": "wait_for_shipment",
            "label": f"Wait for {shipment.id} without transfers",
            "facts": f"ETA {shipment.current_eta.isoformat()}",
            "adds_constraints": [],
        }
    )
    return choices
