from datetime import date, datetime, timedelta, timezone

from app.schemas.constraints import ActiveConstraint
from app.services.hashing import hash_payload
from app.services.inventory import (
    InventoryRecordData,
    LaneData,
    OrderData,
    ShipmentData,
    TransferData,
    VehicleData,
    compute_availability,
    find_affected_orders,
)
from app.services.planning import actions_for_option, generate_plan_result

DAY0 = date(2026, 11, 27)
NOW = datetime(2026, 11, 27, 10, 0, tzinfo=timezone.utc)


def _s1_fixtures():
    records = [
        InventoryRecordData("BLR", "CU-450", 120, 60, 10, NOW),
        InventoryRecordData("MYS", "CU-450", 200, 40, 0, NOW),
        InventoryRecordData("MAA", "CU-450", 90, 30, 20, NOW),
    ]
    shipment = ShipmentData(
        id="SHP-1001",
        product_id="CU-450",
        quantity=150,
        destination_warehouse_id="BLR",
        status="delayed",
        original_eta=DAY0 + timedelta(days=1),
        current_eta=DAY0 + timedelta(days=5),
    )
    orders = [
        OrderData("ORD-2001", "CUST-APEX", "Apex Motors", 1, "CU-450", 100, "BLR", "SHP-1001", DAY0 + timedelta(days=2), DAY0 + timedelta(days=2), "at_risk"),
        OrderData("ORD-2002", "CUST-KAVERI", "Kaveri Retail", 1, "CU-450", 50, "BLR", "SHP-1001", DAY0 + timedelta(days=2), DAY0 + timedelta(days=2), "at_risk"),
        OrderData("ORD-2003", "CUST-NANDI", "Nandi Engineering", 1, "CU-450", 30, "BLR", "SHP-1001", DAY0 + timedelta(days=3), DAY0 + timedelta(days=3), "at_risk"),
        OrderData("ORD-2004", "CUST-SOUTHLINE", "Southline Traders", 1, "CU-450", 20, "BLR", "SHP-1001", DAY0 + timedelta(days=3), DAY0 + timedelta(days=3), "at_risk"),
    ]
    lanes = [
        LaneData("MYS-BLR", "MYS", "BLR", 40.0, 1, 145),
        LaneData("MAA-BLR", "MAA", "BLR", 90.0, 2, 345),
    ]
    vehicles = [
        VehicleData("VEH-07", "MYS", "idle", 200),
        VehicleData("VEH-03", "BLR", "idle", 200),
    ]
    inv = compute_availability(records, [shipment], [], stale_hours=24, now=NOW)
    return shipment, inv, orders, lanes, vehicles


def _s2_fixtures():
    records = [
        InventoryRecordData("MAA", "PV-220", 100, 40, 10, NOW),
        InventoryRecordData("BLR", "PV-220", 180, 50, 0, NOW),
        InventoryRecordData("MYS", "PV-220", 80, 30, 10, NOW),
    ]
    shipment = ShipmentData(
        id="SHP-1002",
        product_id="PV-220",
        quantity=130,
        destination_warehouse_id="MAA",
        status="delayed",
        original_eta=DAY0 + timedelta(days=1),
        current_eta=DAY0 + timedelta(days=5),
    )
    orders = [
        OrderData("ORD-3001", "CUST-MARINA", "Marina Motors", 1, "PV-220", 90, "MAA", "SHP-1002", DAY0 + timedelta(days=2), DAY0 + timedelta(days=2), "at_risk"),
        OrderData("ORD-3002", "CUST-ADYAR", "Adyar Retail", 1, "PV-220", 40, "MAA", "SHP-1002", DAY0 + timedelta(days=2), DAY0 + timedelta(days=2), "at_risk"),
        OrderData("ORD-3003", "CUST-ENNORE", "Ennore Engineering", 1, "PV-220", 30, "MAA", "SHP-1002", DAY0 + timedelta(days=3), DAY0 + timedelta(days=3), "at_risk"),
        OrderData("ORD-3004", "CUST-PERUNGUDI", "Perungudi Traders", 1, "PV-220", 20, "MAA", "SHP-1002", DAY0 + timedelta(days=3), DAY0 + timedelta(days=3), "at_risk"),
    ]
    lanes = [
        LaneData("BLR-MAA", "BLR", "MAA", 60.0, 1, 345),
        LaneData("MYS-MAA", "MYS", "MAA", 110.0, 2, 480),
    ]
    vehicles = [
        VehicleData("VEH-21", "BLR", "idle", 200),
        VehicleData("VEH-22", "MYS", "idle", 200),
    ]
    inv = compute_availability(records, [shipment], [], stale_hours=24, now=NOW)
    return shipment, inv, orders, lanes, vehicles


def test_inventory_availability_staleness_and_affected_orders():
    stale_ts = NOW - timedelta(hours=30)
    records = [
        InventoryRecordData("BLR", "CU-450", 120, 60, 10, stale_ts),
        InventoryRecordData("MYS", "CU-450", 200, 40, 0, NOW),
    ]
    shipment = ShipmentData("SHP-1001", "CU-450", 150, "BLR", "delayed", DAY0 + timedelta(days=1), DAY0 + timedelta(days=5))
    transfers = [TransferData("t1", "MYS-BLR", "BLR", "CU-450", 20, "in_transit")]
    inv = compute_availability(records, [shipment], transfers, stale_hours=24, now=NOW)
    by_wh = {i.warehouse_id: i for i in inv}
    assert by_wh["BLR"].available == 50
    assert by_wh["BLR"].incoming == 170
    assert by_wh["BLR"].stale is True
    assert by_wh["MYS"].available == 160
    assert by_wh["MYS"].stale is False

    _, _, orders, _, _ = _s1_fixtures()
    assert len(find_affected_orders("SHP-1001", orders)) == 4
    assert len(find_affected_orders("SHP-9999", orders)) == 0


def test_s1_no_constraints():
    shipment, inv, orders, lanes, _ = _s1_fixtures()
    plan = generate_plan_result(
        day0=DAY0, shipment=shipment, inventory=inv, orders=orders, lanes=lanes, constraints=[]
    )
    assert plan["has_compliant_option"] is True
    assert plan["demand"] == {"orders": 4, "units": 200}
    opt = plan["options"][0]
    assert [a["order_id"] for a in opt["allocations"]] == ["ORD-2002"]
    assert opt["metrics"]["orders_on_time"] == 1
    assert opt["metrics"]["units_late"] == 150


def test_s1_plan_v1_reserve_unmet():
    shipment, inv, orders, lanes, _ = _s1_fixtures()
    c1 = ActiveConstraint(
        id="c1",
        type="reserve_stock",
        params={"product_id": "CU-450", "customer_id": "CUST-APEX", "quantity": 100, "warehouse_id": "BLR"},
    )
    plan = generate_plan_result(
        day0=DAY0, shipment=shipment, inventory=inv, orders=orders, lanes=lanes, constraints=[c1]
    )
    assert plan["has_compliant_option"] is False
    opt = plan["options"][0]
    assert opt["compliant"] is False
    assert opt["violations"][0]["type"] == "reserve_stock"
    assert opt["violations"][0]["shortfall"] == 50
    assert opt["metrics"]["orders_on_time"] == 0


def test_s1_plan_v2_mys_lane_and_budget():
    shipment, inv, orders, lanes, vehicles = _s1_fixtures()
    constraints = [
        ActiveConstraint(id="c1", type="reserve_stock", params={"product_id": "CU-450", "customer_id": "CUST-APEX", "quantity": 100, "warehouse_id": "BLR"}),
        ActiveConstraint(id="c2", type="allow_transfer", params={"from_warehouse_id": "MYS", "to_warehouse_id": "BLR"}),
        ActiveConstraint(id="c3", type="transport_budget", params={"max_cost": 4800, "currency": "INR"}),
    ]
    plan = generate_plan_result(
        day0=DAY0, shipment=shipment, inventory=inv, orders=orders, lanes=lanes, constraints=constraints
    )
    assert plan["has_compliant_option"] is True
    assert len(plan["options"]) == 2
    opt_a, opt_b = plan["options"]

    # Option A: max coverage
    assert opt_a["option_id"] == "A"
    assert opt_a["compliant"] is True
    assert opt_a["transfers"] == [{"lane_id": "MYS-BLR", "quantity": 120, "cost": 4800.0, "arrival_day": 1}]
    assert [a["order_id"] for a in opt_a["allocations"]] == ["ORD-2001", "ORD-2002", "ORD-2004"]
    assert [u["order_id"] for u in opt_a["unfulfilled"]] == ["ORD-2003"]
    assert opt_a["metrics"]["orders_on_time"] == 3
    assert opt_a["metrics"]["available_after"]["MYS"] == 40
    assert opt_a["metrics"]["available_after"]["BLR"] == 0

    # Option B: min cost
    assert opt_b["option_id"] == "B"
    assert opt_b["compliant"] is True
    assert opt_b["transfers"] == [{"lane_id": "MYS-BLR", "quantity": 50, "cost": 2000.0, "arrival_day": 1}]
    assert [a["order_id"] for a in opt_b["allocations"]] == ["ORD-2001"]
    assert opt_b["metrics"]["orders_on_time"] == 1
    assert opt_b["metrics"]["available_after"]["MYS"] == 110

    # Relaxation
    assert len(plan["relaxations"]) == 1
    assert plan["relaxations"][0]["required_value"] == 6000.0

    # Actions & canonical hashing determinism
    actions = actions_for_option(opt_a, day0=DAY0, shipment=shipment, lanes=lanes, vehicles=vehicles)
    assert actions[0]["type"] == "create_stock_transfer"
    assert actions[0]["vehicle_id"] == "VEH-07"
    assert hash_payload(actions) == hash_payload(list(actions))


def test_s2_all_expected_results():
    shipment, inv, orders, lanes, vehicles = _s2_fixtures()

    # No constraints
    p0 = generate_plan_result(day0=DAY0, shipment=shipment, inventory=inv, orders=orders, lanes=lanes, constraints=[])
    assert [a["order_id"] for a in p0["options"][0]["allocations"]] == ["ORD-3002"]

    # Plan v1: reserve 90 for Marina
    c1 = ActiveConstraint(id="c1", type="reserve_stock", params={"product_id": "PV-220", "customer_id": "CUST-MARINA", "quantity": 90, "warehouse_id": "MAA"})
    p1 = generate_plan_result(day0=DAY0, shipment=shipment, inventory=inv, orders=orders, lanes=lanes, constraints=[c1])
    assert p1["has_compliant_option"] is False
    assert p1["options"][0]["violations"][0]["shortfall"] == 40

    # Plan v2: allow BLR-MAA + budget 6000
    constraints = [
        c1,
        ActiveConstraint(id="c2", type="allow_transfer", params={"from_warehouse_id": "BLR", "to_warehouse_id": "MAA"}),
        ActiveConstraint(id="c3", type="transport_budget", params={"max_cost": 6000, "currency": "INR"}),
    ]
    p2 = generate_plan_result(day0=DAY0, shipment=shipment, inventory=inv, orders=orders, lanes=lanes, constraints=constraints)
    assert p2["has_compliant_option"] is True
    opt_a, opt_b = p2["options"]
    assert opt_a["transfers"] == [{"lane_id": "BLR-MAA", "quantity": 100, "cost": 6000.0, "arrival_day": 1}]
    assert [a["order_id"] for a in opt_a["allocations"]] == ["ORD-3001", "ORD-3002", "ORD-3004"]
    assert [u["order_id"] for u in opt_a["unfulfilled"]] == ["ORD-3003"]
    assert opt_a["metrics"]["available_after"]["BLR"] == 30
    assert opt_a["metrics"]["available_after"]["MAA"] == 0

    assert opt_b["transfers"] == [{"lane_id": "BLR-MAA", "quantity": 40, "cost": 2400.0, "arrival_day": 1}]
    assert [a["order_id"] for a in opt_b["allocations"]] == ["ORD-3001"]
    assert opt_b["metrics"]["available_after"]["BLR"] == 90

    assert p2["relaxations"][0]["required_value"] == 7800.0
    actions = actions_for_option(opt_a, day0=DAY0, shipment=shipment, lanes=lanes, vehicles=vehicles)
    assert actions[0]["vehicle_id"] == "VEH-21"


def test_edge_constraints_exclude_priority_zero_budget_and_oversized_reserve():
    shipment, inv, orders, lanes, _ = _s1_fixtures()

    # exclude_warehouse MYS even when MYS-BLR is allowed
    p_excl = generate_plan_result(
        day0=DAY0,
        shipment=shipment,
        inventory=inv,
        orders=orders,
        lanes=lanes,
        constraints=[
            ActiveConstraint(id="c1", type="allow_transfer", params={"from_warehouse_id": "MYS", "to_warehouse_id": "BLR"}),
            ActiveConstraint(id="c2", type="exclude_warehouse", params={"warehouse_id": "MYS"}),
        ],
    )
    assert p_excl["options"][0]["transfers"] == []

    # customer_priority puts ORD-2003 (30) ahead of ORD-2002 (50)
    p_prio = generate_plan_result(
        day0=DAY0,
        shipment=shipment,
        inventory=inv,
        orders=orders,
        lanes=lanes,
        constraints=[
            ActiveConstraint(id="c1", type="customer_priority", params={"customer_id": "CUST-NANDI", "priority": 5}),
        ],
    )
    assert [a["order_id"] for a in p_prio["options"][0]["allocations"]] == ["ORD-2003", "ORD-2004"]

    # budget = 0 prevents any transfer
    p_zero = generate_plan_result(
        day0=DAY0,
        shipment=shipment,
        inventory=inv,
        orders=orders,
        lanes=lanes,
        constraints=[
            ActiveConstraint(id="c1", type="allow_transfer", params={"from_warehouse_id": "MYS", "to_warehouse_id": "BLR"}),
            ActiveConstraint(id="c2", type="transport_budget", params={"max_cost": 0, "currency": "INR"}),
        ],
    )
    assert p_zero["options"][0]["transfers"] == []

    # reservation larger than total stock
    p_huge = generate_plan_result(
        day0=DAY0,
        shipment=shipment,
        inventory=inv,
        orders=orders,
        lanes=lanes,
        constraints=[
            ActiveConstraint(id="c1", type="reserve_stock", params={"product_id": "CU-450", "customer_id": "CUST-APEX", "quantity": 500, "warehouse_id": "BLR"}),
            ActiveConstraint(id="c2", type="allow_transfer", params={"from_warehouse_id": "MYS", "to_warehouse_id": "BLR"}),
        ],
    )
    assert p_huge["has_compliant_option"] is False
    assert p_huge["options"][0]["violations"][0]["shortfall"] == 290
