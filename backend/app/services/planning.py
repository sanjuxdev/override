from datetime import date, timedelta
from typing import Any

from app.schemas.constraints import ActiveConstraint
from app.services.inventory import (
    InventoryAvailability,
    LaneData,
    OrderData,
    ShipmentData,
    VehicleData,
)


def _eval_strategy(
    *,
    strategy: str,
    option_id: str,
    label: str,
    day0: date,
    dest_wh: str,
    shipment: ShipmentData,
    base_available: dict[str, int],
    orders: list[OrderData],
    allowed_lanes: list[LaneData],
    excluded_whs: set[str],
    reserves_by_customer: dict[str, tuple[str, int, str]],  # customer_id -> (cid, qty, wh)
    budget_constraint: ActiveConstraint | None,
    priority_overrides: dict[str, int],
) -> dict[str, Any]:
    """Run deterministic allocation for either 'max_coverage' or 'min_cost'."""
    remaining_wh = dict(base_available)
    for wh in excluded_whs:
        remaining_wh[wh] = 0

    violations: list[dict[str, Any]] = []
    max_budget: float | None = (
        float(budget_constraint.params["max_cost"]) if budget_constraint is not None else None
    )

    # Sort allowed lanes by cost_per_unit ascending, then transit_days, then id
    sorted_lanes = sorted(
        [
            lane
            for lane in allowed_lanes
            if lane.to_warehouse_id == dest_wh and lane.from_warehouse_id not in excluded_whs
        ],
        key=lambda l: (l.cost_per_unit, l.transit_days, l.id),
    )

    # Compute how much on-hand stock at dest_wh is held for reserve_stock constraints
    dest_on_hand = remaining_wh.get(dest_wh, 0)
    held_on_hand_by_customer: dict[str, int] = {}
    reserve_transfer_needed_by_customer: dict[str, int] = {}
    total_held_on_hand = 0

    for cid_cust, (c_id, req_qty, res_wh) in reserves_by_customer.items():
        if res_wh != dest_wh or res_wh in excluded_whs:
            violations.append(
                {
                    "constraint_id": c_id,
                    "type": "reserve_stock",
                    "message": f"Warehouse {res_wh} is unavailable for reservation.",
                    "shortfall": req_qty,
                }
            )
            continue
        take_on_hand = min(req_qty, max(0, dest_on_hand - total_held_on_hand))
        held_on_hand_by_customer[cid_cust] = take_on_hand
        total_held_on_hand += take_on_hand
        reserve_transfer_needed_by_customer[cid_cust] = req_qty - take_on_hand

    unreserved_dest_on_hand = max(0, dest_on_hand - total_held_on_hand)

    # Determine transfers on allowed lanes
    total_demand = sum(o.quantity for o in orders)
    if strategy == "min_cost":
        target_transfer_units = sum(reserve_transfer_needed_by_customer.values())
    else:
        target_transfer_units = max(
            max(0, total_demand - dest_on_hand),
            sum(reserve_transfer_needed_by_customer.values()),
        )

    planned_transfers: list[dict[str, Any]] = []
    transfer_pool = 0
    budget_remaining = max_budget
    source_remaining = {wh: remaining_wh.get(wh, 0) for wh in remaining_wh}

    for lane in sorted_lanes:
        if transfer_pool >= target_transfer_units:
            break
        avail_src = source_remaining.get(lane.from_warehouse_id, 0)
        if avail_src <= 0:
            continue
        needed = target_transfer_units - transfer_pool
        if budget_remaining is not None:
            if lane.cost_per_unit > 0:
                max_by_budget = int(budget_remaining // lane.cost_per_unit)
            else:
                max_by_budget = needed
            qty = min(needed, avail_src, max_by_budget)
        else:
            qty = min(needed, avail_src)

        if qty <= 0:
            continue

        cost = round(qty * lane.cost_per_unit, 2)
        if budget_remaining is not None:
            budget_remaining -= cost
        source_remaining[lane.from_warehouse_id] -= qty
        transfer_pool += qty
        planned_transfers.append(
            {
                "lane_id": lane.id,
                "from_warehouse_id": lane.from_warehouse_id,
                "quantity": qty,
                "cost": cost,
                "arrival_day": lane.transit_days,
                "cost_per_unit": lane.cost_per_unit,
            }
        )

    # Check if reservations are satisfied by held on-hand + transfer_pool
    reserved_transfer_pool = 0
    for cid_cust, (c_id, req_qty, res_wh) in reserves_by_customer.items():
        if res_wh != dest_wh or res_wh in excluded_whs:
            continue
        need_trans = reserve_transfer_needed_by_customer.get(cid_cust, 0)
        avail_trans = max(0, transfer_pool - reserved_transfer_pool)
        got_trans = min(need_trans, avail_trans)
        reserved_transfer_pool += got_trans
        shortfall = need_trans - got_trans
        if shortfall > 0:
            violations.append(
                {
                    "constraint_id": c_id,
                    "type": "reserve_stock",
                    "message": (
                        f"Reservation for {cid_cust} at {res_wh} is short by {shortfall} units."
                    ),
                    "shortfall": shortfall,
                }
            )

    # Sort orders: reserved customers first (within same priority), then priority desc, due_date asc, id asc
    def order_sort_key(o: OrderData) -> tuple[int, int, date, str]:
        eff_prio = priority_overrides.get(o.customer_id, o.customer_priority)
        is_reserved = 1 if o.customer_id in reserves_by_customer else 0
        return (-eff_prio, -is_reserved, o.due_date, o.id)

    sorted_orders = sorted(orders, key=order_sort_key)

    # Track transfer pool consumption per lane in order
    lane_avail = [t["quantity"] for t in planned_transfers]
    unreserved_transfer_pool = max(0, transfer_pool - reserved_transfer_pool)

    # If min_cost and reservations are unmet, do not allocate non-reserved orders with held stock
    allocations: list[dict[str, Any]] = []
    unfulfilled: list[dict[str, Any]] = []
    used_dest_on_hand = 0
    used_transfer_total = 0

    def consume_transfer(qty_needed: int) -> list[dict[str, Any]]:
        nonlocal used_transfer_total
        sources: list[dict[str, Any]] = []
        rem = qty_needed
        for idx, t in enumerate(planned_transfers):
            if rem <= 0:
                break
            take = min(rem, lane_avail[idx])
            if take > 0:
                lane_avail[idx] -= take
                rem -= take
                used_transfer_total += take
                sources.append(
                    {
                        "type": "transfer",
                        "lane_id": t["lane_id"],
                        "quantity": take,
                    }
                )
        return sources

    shipment_day = (shipment.current_eta - day0).days

    for order in sorted_orders:
        cust_id = order.customer_id
        held_oh = held_on_hand_by_customer.get(cust_id, 0)
        can_use_reserved_trans = (
            min(order.quantity - held_oh, reserved_transfer_pool)
            if cust_id in reserves_by_customer
            else 0
        )

        # In min_cost strategy, only allocate orders that have a reservation
        if strategy == "min_cost" and cust_id not in reserves_by_customer:
            due_day = (order.due_date - day0).days
            unfulfilled.append(
                {
                    "order_id": order.id,
                    "quantity": order.quantity,
                    "resolution": "wait_for_shipment",
                    "new_promise_day": shipment_day,
                    "days_late": max(0, shipment_day - due_day),
                }
            )
            continue

        avail_for_order = held_oh + unreserved_dest_on_hand + can_use_reserved_trans + unreserved_transfer_pool
        if avail_for_order >= order.quantity:
            sources: list[dict[str, Any]] = []
            rem = order.quantity

            # 1. Use held on-hand for this customer
            take_held_oh = min(rem, held_oh)
            if take_held_oh > 0:
                held_on_hand_by_customer[cust_id] -= take_held_oh
                used_dest_on_hand += take_held_oh
                rem -= take_held_oh
                sources.append(
                    {"type": "on_hand", "warehouse_id": dest_wh, "quantity": take_held_oh}
                )

            # 2. Use unreserved on-hand
            take_unres_oh = min(rem, unreserved_dest_on_hand)
            if take_unres_oh > 0:
                unreserved_dest_on_hand -= take_unres_oh
                used_dest_on_hand += take_unres_oh
                rem -= take_unres_oh
                if sources and sources[0]["type"] == "on_hand":
                    sources[0]["quantity"] += take_unres_oh
                else:
                    sources.append(
                        {"type": "on_hand", "warehouse_id": dest_wh, "quantity": take_unres_oh}
                    )

            # 3. Use transfer stock (reserved first, then unreserved)
            if rem > 0:
                take_res_tr = min(rem, reserved_transfer_pool)
                reserved_transfer_pool -= take_res_tr
                rem_after_res = rem - take_res_tr
                take_unres_tr = min(rem_after_res, unreserved_transfer_pool)
                unreserved_transfer_pool -= take_unres_tr
                sources.extend(consume_transfer(rem))

            allocations.append(
                {
                    "order_id": order.id,
                    "quantity": order.quantity,
                    "on_time": True,
                    "sources": sources,
                }
            )
        else:
            due_day = (order.due_date - day0).days
            unfulfilled.append(
                {
                    "order_id": order.id,
                    "quantity": order.quantity,
                    "resolution": "wait_for_shipment",
                    "new_promise_day": shipment_day,
                    "days_late": max(0, shipment_day - due_day),
                }
            )

    # Trim any unused transfer quantities so we never transfer unused stock
    final_transfers: list[dict[str, Any]] = []
    available_after = dict(base_available)
    available_after[dest_wh] = max(0, dest_on_hand - used_dest_on_hand)
    total_cost = 0.0

    for idx, t in enumerate(planned_transfers):
        used_on_lane = t["quantity"] - lane_avail[idx]
        if used_on_lane > 0:
            lane_cost = round(used_on_lane * t["cost_per_unit"], 2)
            total_cost += lane_cost
            from_wh = t["from_warehouse_id"]
            available_after[from_wh] = max(0, base_available.get(from_wh, 0) - used_on_lane)
            final_transfers.append(
                {
                    "lane_id": t["lane_id"],
                    "quantity": used_on_lane,
                    "cost": lane_cost,
                    "arrival_day": t["arrival_day"],
                }
            )

    compliant = len(violations) == 0
    return {
        "option_id": option_id,
        "strategy": strategy,
        "label": label,
        "compliant": compliant,
        "violations": violations,
        "transfers": final_transfers,
        "allocations": allocations,
        "unfulfilled": unfulfilled,
        "metrics": {
            "total_cost": round(total_cost, 2),
            "orders_on_time": len(allocations),
            "orders_late": len(unfulfilled),
            "units_late": sum(u["quantity"] for u in unfulfilled),
            "available_after": available_after,
        },
    }


def _option_signature(opt: dict[str, Any]) -> tuple[Any, ...]:
    return (
        tuple((t["lane_id"], t["quantity"]) for t in opt["transfers"]),
        tuple((a["order_id"], a["quantity"]) for a in opt["allocations"]),
        tuple(u["order_id"] for u in opt["unfulfilled"]),
    )


def generate_plan_result(
    *,
    day0: date,
    shipment: ShipmentData,
    inventory: list[InventoryAvailability],
    orders: list[OrderData],
    lanes: list[LaneData],
    constraints: list[ActiveConstraint],
    evidence_activity_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Pure deterministic planner returning the PlanResult shape from API_CONTRACTS.md."""
    dest_wh = shipment.destination_warehouse_id
    base_available = {inv.warehouse_id: inv.available for inv in inventory}

    excluded_whs: set[str] = set()
    reserves_by_customer: dict[str, tuple[str, int, str]] = {}
    allowed_lane_pairs: set[tuple[str, str]] = set()
    budget_constraint: ActiveConstraint | None = None
    priority_overrides: dict[str, int] = {}

    for c in constraints:
        if c.type == "exclude_warehouse":
            excluded_whs.add(str(c.params["warehouse_id"]))
        elif c.type == "reserve_stock":
            cust_id = str(c.params["customer_id"])
            qty = int(c.params["quantity"])  # type: ignore[arg-type]
            wh_id = str(c.params["warehouse_id"])
            reserves_by_customer[cust_id] = (c.id, qty, wh_id)
        elif c.type == "allow_transfer":
            allowed_lane_pairs.add(
                (str(c.params["from_warehouse_id"]), str(c.params["to_warehouse_id"]))
            )
        elif c.type == "transport_budget":
            budget_constraint = c
        elif c.type == "customer_priority":
            priority_overrides[str(c.params["customer_id"])] = int(c.params["priority"])  # type: ignore[arg-type]

    allowed_lanes = [
        lane
        for lane in lanes
        if (lane.from_warehouse_id, lane.to_warehouse_id) in allowed_lane_pairs
    ]

    opt_a = _eval_strategy(
        strategy="max_coverage",
        option_id="A",
        label="Maximum coverage within constraints",
        day0=day0,
        dest_wh=dest_wh,
        shipment=shipment,
        base_available=base_available,
        orders=orders,
        allowed_lanes=allowed_lanes,
        excluded_whs=excluded_whs,
        reserves_by_customer=reserves_by_customer,
        budget_constraint=budget_constraint,
        priority_overrides=priority_overrides,
    )

    opt_b = _eval_strategy(
        strategy="min_cost",
        option_id="B",
        label="Minimum cost meeting reservations",
        day0=day0,
        dest_wh=dest_wh,
        shipment=shipment,
        base_available=base_available,
        orders=orders,
        allowed_lanes=allowed_lanes,
        excluded_whs=excluded_whs,
        reserves_by_customer=reserves_by_customer,
        budget_constraint=budget_constraint,
        priority_overrides=priority_overrides,
    )

    options: list[dict[str, Any]] = [opt_a]
    if _option_signature(opt_b) != _option_signature(opt_a):
        options.append(opt_b)

    has_compliant = any(opt["compliant"] for opt in options)

    # Compute relaxations if max_coverage has late orders
    relaxations: list[dict[str, Any]] = []
    if opt_a["metrics"]["orders_late"] > 0 and budget_constraint is not None and allowed_lanes:
        unconstrained_a = _eval_strategy(
            strategy="max_coverage",
            option_id="UNCONSTRAINED",
            label="Unconstrained budget",
            day0=day0,
            dest_wh=dest_wh,
            shipment=shipment,
            base_available=base_available,
            orders=orders,
            allowed_lanes=allowed_lanes,
            excluded_whs=excluded_whs,
            reserves_by_customer=reserves_by_customer,
            budget_constraint=None,
            priority_overrides=priority_overrides,
        )
        if unconstrained_a["metrics"]["orders_late"] == 0 and unconstrained_a["compliant"]:
            req_cost = unconstrained_a["metrics"]["total_cost"]
            cur_cost = float(budget_constraint.params["max_cost"])  # type: ignore[arg-type]
            total_transferred = sum(t["quantity"] for t in unconstrained_a["transfers"])
            if req_cost > cur_cost:
                relaxations.append(
                    {
                        "constraint_id": budget_constraint.id,
                        "type": "transport_budget",
                        "current_value": cur_cost,
                        "required_value": req_cost,
                        "effect": (
                            f"All {len(orders)} orders on time with a {total_transferred}-unit transfer."
                        ),
                    }
                )

    facts = [
        (
            f"{inv.warehouse_id} available {inv.available} "
            f"(on hand {inv.on_hand}, reserved {inv.reserved}, blocked {inv.blocked})"
        )
        for inv in inventory
    ]
    ship_day = (shipment.current_eta - day0).days
    facts.append(f"{shipment.id} current ETA Day {ship_day}")

    return {
        "has_compliant_option": has_compliant,
        "demand": {
            "orders": len(orders),
            "units": sum(o.quantity for o in orders),
        },
        "options": options,
        "relaxations": relaxations,
        "facts": facts,
        "assumptions": [
            "Lane transit times are planning estimates.",
            "All operational data is simulated.",
        ],
        "evidence_activity_ids": list(evidence_activity_ids or []),
    }


def actions_for_option(
    option: dict[str, Any],
    *,
    day0: date,
    shipment: ShipmentData,
    lanes: list[LaneData],
    vehicles: list[VehicleData],
) -> list[dict[str, Any]]:
    """Deterministically derive proposed actions from a plan option."""
    lane_map = {lane.id: lane for lane in lanes}
    actions: list[dict[str, Any]] = []

    for transfer in option.get("transfers", []):
        lane = lane_map[transfer["lane_id"]]
        eta_date = day0 + timedelta(days=lane.transit_days)
        idle_vehicle = next(
            (
                v
                for v in vehicles
                if v.home_warehouse_id == lane.from_warehouse_id and v.status == "idle"
            ),
            None,
        )
        actions.append(
            {
                "type": "create_stock_transfer",
                "lane_id": lane.id,
                "product_id": shipment.product_id,
                "quantity": transfer["quantity"],
                "cost": transfer["cost"],
                "eta": eta_date.isoformat(),
                "vehicle_id": idle_vehicle.id if idle_vehicle else None,
            }
        )

    for alloc in option.get("allocations", []):
        sources_out: list[dict[str, Any]] = []
        for src in alloc["sources"]:
            if src["type"] == "on_hand":
                sources_out.append(
                    {
                        "type": "on_hand",
                        "warehouse_id": src["warehouse_id"],
                        "quantity": src["quantity"],
                    }
                )
            else:
                sources_out.append(
                    {
                        "type": "transfer",
                        "quantity": src["quantity"],
                    }
                )
        actions.append(
            {
                "type": "allocate_order",
                "order_id": alloc["order_id"],
                "quantity": alloc["quantity"],
                "sources": sources_out,
            }
        )

    for unf in option.get("unfulfilled", []):
        actions.append(
            {
                "type": "reschedule_order",
                "order_id": unf["order_id"],
                "promised_date": shipment.current_eta.isoformat(),
                "source": {
                    "type": "shipment",
                    "shipment_id": shipment.id,
                },
            }
        )

    return actions
