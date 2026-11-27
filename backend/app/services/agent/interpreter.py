import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.db.models import Customer, CustomerOrder, Product, Shipment, Task, TransferLane, Warehouse
from app.errors import DomainError
from app.services.agent.llm import LLMClient, get_llm_client
from app.services.collaboration import (
    validate_constraint_references,
    validate_constraint_spec,
)
from app.services.inventory import load_inventory_availability

INTERPRETER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "drafts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "type": {"type": "string"},
                    "params": {"type": "object"},
                },
                "required": ["type", "params"],
            },
        },
        "resolved_notes": {"type": "array", "items": {"type": "string"}},
        "ambiguities": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["drafts", "resolved_notes", "ambiguities"],
}


async def parse_instruction_to_drafts(
    session: AsyncSession,
    *,
    task_id: str,
    text: str,
    settings: Settings,
    llm_client: LLMClient | None = None,
) -> dict[str, Any]:
    """
    Read-only instruction interpreter (section 5.2).
    Writes nothing, supersedes nothing. Computes feasibility from inventory service.
    """
    task = await session.get(Task, task_id)
    if task is None:
        raise DomainError(404, "not_found", f"Task '{task_id}' not found.")

    shipment = await session.get(Shipment, task.subject_shipment_id)
    warehouses = (await session.execute(select(Warehouse))).scalars().all()
    customers = (await session.execute(select(Customer))).scalars().all()
    products = (await session.execute(select(Product))).scalars().all()
    lanes = (await session.execute(select(TransferLane))).scalars().all()
    orders = (
        await session.execute(
            select(CustomerOrder).where(CustomerOrder.depends_on_shipment_id == task.subject_shipment_id)
        )
    ).scalars().all()

    context = {
        "shipment": {
            "id": shipment.id if shipment else None,
            "product_id": shipment.product_id if shipment else None,
            "destination_warehouse_id": shipment.destination_warehouse_id if shipment else None,
        },
        "warehouses": [{"id": w.id, "name": w.name} for w in warehouses],
        "customers": [{"id": c.id, "name": c.name} for c in customers],
        "products": [{"id": p.id, "name": p.name} for p in products],
        "lanes": [{"id": l.id, "from": l.from_warehouse_id, "to": l.to_warehouse_id} for l in lanes],
        "orders": [
            {"id": o.id, "customer_id": o.customer_id, "warehouse_id": o.fulfilment_warehouse_id}
            for o in orders
        ],
    }

    system_msg = (
        "Convert the user's logistics instruction into structured constraint drafts. "
        "Valid types: reserve_stock (product_id, customer_id, quantity, warehouse_id), "
        "allow_transfer (from_warehouse_id, to_warehouse_id), "
        "transport_budget (max_cost, currency='INR'), "
        "exclude_warehouse (warehouse_id), customer_priority (customer_id, priority 1-5). "
        "If the instruction is ambiguous (e.g. unclear customer, warehouse, or quantity), "
        "return empty drafts and list clarifying questions in ambiguities. Never guess."
    )

    client = llm_client or get_llm_client(settings)
    raw = await client.structured_output(
        messages=[
            {"role": "system", "content": system_msg},
            {
                "role": "user",
                "content": f"Context: {json.dumps(context)}\nInstruction: {text}",
            },
        ],
        json_schema=INTERPRETER_SCHEMA,
    )

    ambiguities = [str(a) for a in raw.get("ambiguities", []) if str(a).strip()]
    resolved_notes = [str(n) for n in raw.get("resolved_notes", []) if str(n).strip()]

    if ambiguities:
        return {
            "based_on_revision": task.revision,
            "drafts": [],
            "resolved_notes": resolved_notes,
            "feasibility": [],
            "ambiguities": ambiguities,
        }

    validated_drafts: list[dict[str, Any]] = []
    feasibility: list[dict[str, Any]] = []

    inv = (
        await load_inventory_availability(
            session,
            product_id=shipment.product_id if shipment else None,
            stale_hours=settings.stale_inventory_hours,
        )
    )
    avail_by_wh = {i.warehouse_id: i.available for i in inv}

    for d in raw.get("drafts", []):
        c_type = d.get("type", "")
        params = d.get("params", {})
        try:
            clean_params = validate_constraint_spec(c_type, params)
            await validate_constraint_references(session, c_type, clean_params)
        except DomainError as exc:
            return {
                "based_on_revision": task.revision,
                "drafts": [],
                "resolved_notes": [],
                "feasibility": [],
                "ambiguities": [exc.message],
            }
        validated_drafts.append({"type": c_type, "params": clean_params})
        if c_type == "reserve_stock":
            req = int(clean_params["quantity"])
            wh = str(clean_params["warehouse_id"])
            avail = avail_by_wh.get(wh, 0)
            feasibility.append(
                {
                    "ok": avail >= req,
                    "requested": req,
                    "available": avail,
                    "warehouse_id": wh,
                }
            )

    return {
        "based_on_revision": task.revision,
        "drafts": validated_drafts,
        "resolved_notes": resolved_notes,
        "feasibility": feasibility,
        "ambiguities": [],
    }
