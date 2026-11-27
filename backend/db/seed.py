import argparse
import asyncio
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    ActionExecution,
    AgentActivity,
    AgentQuestion,
    AgentRun,
    Approval,
    Customer,
    CustomerOrder,
    InventoryRecord,
    OrderAllocation,
    Parcel,
    PlanVersion,
    Product,
    Shipment,
    StockTransfer,
    Task,
    TaskConstraint,
    TaskEvent,
    TransferLane,
    Vehicle,
    Warehouse,
)
from app.db.session import get_engine, get_session_factory
from app.errors import DomainError


async def clear_all_operational_and_task_data(session: AsyncSession) -> None:
    """Delete task and operational rows in foreign-key-safe order (preserving profiles)."""
    for model in (
        ActionExecution,
        OrderAllocation,
        StockTransfer,
        TaskEvent,
        Approval,
        PlanVersion,
        AgentQuestion,
        AgentActivity,
        AgentRun,
        TaskConstraint,
        Task,
        Parcel,
        CustomerOrder,
        Shipment,
        Vehicle,
        TransferLane,
        InventoryRecord,
        Customer,
        Product,
        Warehouse,
    ):
        await session.execute(delete(model))


async def seed_scenario(
    session: AsyncSession,
    scenario: str = "S1",
    day0: date | None = None,
) -> date:
    """Idempotently load scenario S1 (Bengaluru) or S2 (Chennai) into the database."""
    scenario = scenario.upper()
    if scenario not in ("S1", "S2"):
        raise DomainError(400, "validation_error", f"Unknown scenario '{scenario}'. Must be S1 or S2.")

    base_day = day0 or date.today()
    now_ts = datetime.now(timezone.utc)

    await clear_all_operational_and_task_data(session)

    # Warehouses (shared across S1 and S2)
    session.add_all(
        [
            Warehouse(id="BLR", name="Bengaluru DC", city="Bengaluru", lat=12.9716, lng=77.5946),
            Warehouse(id="MYS", name="Mysuru DC", city="Mysuru", lat=12.2958, lng=76.6394),
            Warehouse(id="MAA", name="Chennai DC", city="Chennai", lat=13.0827, lng=80.2707),
        ]
    )
    await session.flush()

    if scenario == "S1":
        session.add(Product(id="CU-450", name="Compressor Unit CU-450", unit="unit"))
        await session.flush()
        session.add_all(
            [
                InventoryRecord(
                    warehouse_id="BLR",
                    product_id="CU-450",
                    on_hand=120,
                    reserved=60,
                    blocked=10,
                    last_verified_at=now_ts,
                ),
                InventoryRecord(
                    warehouse_id="MYS",
                    product_id="CU-450",
                    on_hand=200,
                    reserved=40,
                    blocked=0,
                    last_verified_at=now_ts,
                ),
                InventoryRecord(
                    warehouse_id="MAA",
                    product_id="CU-450",
                    on_hand=90,
                    reserved=30,
                    blocked=20,
                    last_verified_at=now_ts,
                ),
            ]
        )
        session.add(
            Shipment(
                id="SHP-1001",
                product_id="CU-450",
                quantity=150,
                origin_name="Pune supplier",
                origin_lat=18.5204,
                origin_lng=73.8567,
                destination_warehouse_id="BLR",
                status="delayed",
                original_eta=base_day + timedelta(days=1),
                current_eta=base_day + timedelta(days=5),
                delay_reason="vehicle breakdown",
                position_lat=15.8,
                position_lng=75.1,
            )
        )
        session.add_all(
            [
                Customer(id="CUST-APEX", name="Apex Motors", priority=1, lat=12.9352, lng=77.6245),
                Customer(id="CUST-KAVERI", name="Kaveri Retail", priority=1, lat=12.9141, lng=77.6412),
                Customer(id="CUST-NANDI", name="Nandi Engineering", priority=1, lat=13.0358, lng=77.5970),
                Customer(id="CUST-SOUTHLINE", name="Southline Traders", priority=1, lat=12.8452, lng=77.6602),
            ]
        )
        await session.flush()
        session.add_all(
            [
                CustomerOrder(
                    id="ORD-2001",
                    customer_id="CUST-APEX",
                    product_id="CU-450",
                    quantity=100,
                    fulfilment_warehouse_id="BLR",
                    depends_on_shipment_id="SHP-1001",
                    due_date=base_day + timedelta(days=2),
                    promised_date=base_day + timedelta(days=2),
                    status="at_risk",
                ),
                CustomerOrder(
                    id="ORD-2002",
                    customer_id="CUST-KAVERI",
                    product_id="CU-450",
                    quantity=50,
                    fulfilment_warehouse_id="BLR",
                    depends_on_shipment_id="SHP-1001",
                    due_date=base_day + timedelta(days=2),
                    promised_date=base_day + timedelta(days=2),
                    status="at_risk",
                ),
                CustomerOrder(
                    id="ORD-2003",
                    customer_id="CUST-NANDI",
                    product_id="CU-450",
                    quantity=30,
                    fulfilment_warehouse_id="BLR",
                    depends_on_shipment_id="SHP-1001",
                    due_date=base_day + timedelta(days=3),
                    promised_date=base_day + timedelta(days=3),
                    status="at_risk",
                ),
                CustomerOrder(
                    id="ORD-2004",
                    customer_id="CUST-SOUTHLINE",
                    product_id="CU-450",
                    quantity=20,
                    fulfilment_warehouse_id="BLR",
                    depends_on_shipment_id="SHP-1001",
                    due_date=base_day + timedelta(days=3),
                    promised_date=base_day + timedelta(days=3),
                    status="at_risk",
                ),
            ]
        )
        session.add_all(
            [
                TransferLane(
                    id="MYS-BLR",
                    from_warehouse_id="MYS",
                    to_warehouse_id="BLR",
                    cost_per_unit=Decimal("40.00"),
                    transit_days=1,
                    distance_km=145,
                ),
                TransferLane(
                    id="MAA-BLR",
                    from_warehouse_id="MAA",
                    to_warehouse_id="BLR",
                    cost_per_unit=Decimal("90.00"),
                    transit_days=2,
                    distance_km=345,
                ),
            ]
        )
        session.add_all(
            [
                Vehicle(id="VEH-07", type="truck", capacity_units=200, home_warehouse_id="MYS", status="idle"),
                Vehicle(id="VEH-03", type="truck", capacity_units=200, home_warehouse_id="BLR", status="idle"),
                Vehicle(id="VEH-11", type="truck", capacity_units=200, home_warehouse_id="BLR", status="in_transit"),
            ]
        )
        await session.flush()
        session.add_all(
            [
                Parcel(
                    id="PCL-4001",
                    description="Copper Winding Sub-assembly",
                    product_id="CU-450",
                    quantity=40,
                    transport_mode="road",
                    status="in_transit",
                    origin_name="Pune Hub",
                    origin_lat=18.5204,
                    origin_lng=73.8567,
                    destination_name="Bengaluru DC",
                    destination_lat=12.9716,
                    destination_lng=77.5946,
                    current_location_name="NH-48 near Chitradurga",
                    position_lat=14.2251,
                    position_lng=76.3980,
                    vehicle_id="VEH-07",
                    shipment_id="SHP-1001",
                    eta="Day 3",
                    updated_at=now_ts,
                ),
                Parcel(
                    id="PCL-4002",
                    description="Stator Core Crate",
                    product_id="CU-450",
                    quantity=35,
                    transport_mode="rail",
                    status="at_hub",
                    origin_name="Secunderabad Rail Yard",
                    origin_lat=17.4399,
                    origin_lng=78.4983,
                    destination_name="Bengaluru DC",
                    destination_lat=12.9716,
                    destination_lng=77.5946,
                    current_location_name="Anantapur Rail Corridor",
                    position_lat=14.6819,
                    position_lng=77.6006,
                    vehicle_id=None,
                    shipment_id="SHP-1001",
                    eta="Day 2",
                    updated_at=now_ts,
                ),
                Parcel(
                    id="PCL-4003",
                    description="Precision Rotor Sensor Pack",
                    product_id="CU-450",
                    quantity=15,
                    transport_mode="air",
                    status="in_transit",
                    origin_name="Mumbai Air Cargo",
                    origin_lat=19.0896,
                    origin_lng=72.8656,
                    destination_name="Bengaluru Kempegowda",
                    destination_lat=13.1986,
                    destination_lng=77.7066,
                    current_location_name="In Flight - Mumbai-Bengaluru Air Corridor",
                    position_lat=16.2000,
                    position_lng=75.3500,
                    vehicle_id=None,
                    shipment_id=None,
                    eta="Day 1",
                    updated_at=now_ts,
                ),
                Parcel(
                    id="PCL-4004",
                    description="Marine Sealed Compressor Housing",
                    product_id="CU-450",
                    quantity=60,
                    transport_mode="sea",
                    status="delayed",
                    origin_name="Kochi Port",
                    origin_lat=9.9674,
                    origin_lng=76.2673,
                    destination_name="Chennai Port",
                    destination_lat=13.0827,
                    destination_lng=80.2707,
                    current_location_name="Bay of Bengal off Tuticorin Coast",
                    position_lat=8.7642,
                    position_lng=78.2500,
                    vehicle_id=None,
                    shipment_id=None,
                    eta="Day 4",
                    updated_at=now_ts,
                ),
            ]
        )
    else:
        # Scenario S2 (Chennai)
        session.add(Product(id="PV-220", name="Pump Valve PV-220", unit="unit"))
        await session.flush()
        session.add_all(
            [
                InventoryRecord(
                    warehouse_id="MAA",
                    product_id="PV-220",
                    on_hand=100,
                    reserved=40,
                    blocked=10,
                    last_verified_at=now_ts,
                ),
                InventoryRecord(
                    warehouse_id="BLR",
                    product_id="PV-220",
                    on_hand=180,
                    reserved=50,
                    blocked=0,
                    last_verified_at=now_ts,
                ),
                InventoryRecord(
                    warehouse_id="MYS",
                    product_id="PV-220",
                    on_hand=80,
                    reserved=30,
                    blocked=10,
                    last_verified_at=now_ts,
                ),
            ]
        )
        session.add(
            Shipment(
                id="SHP-1002",
                product_id="PV-220",
                quantity=130,
                origin_name="Coimbatore supplier",
                origin_lat=11.0168,
                origin_lng=76.9558,
                destination_warehouse_id="MAA",
                status="delayed",
                original_eta=base_day + timedelta(days=1),
                current_eta=base_day + timedelta(days=5),
                delay_reason="vehicle breakdown",
                position_lat=11.8,
                position_lng=78.2,
            )
        )
        session.add_all(
            [
                Customer(id="CUST-MARINA", name="Marina Motors", priority=1, lat=13.0604, lng=80.2496),
                Customer(id="CUST-ADYAR", name="Adyar Retail", priority=1, lat=13.0012, lng=80.2565),
                Customer(id="CUST-ENNORE", name="Ennore Engineering", priority=1, lat=13.2100, lng=80.3200),
                Customer(id="CUST-PERUNGUDI", name="Perungudi Traders", priority=1, lat=12.9654, lng=80.2461),
            ]
        )
        await session.flush()
        session.add_all(
            [
                CustomerOrder(
                    id="ORD-3001",
                    customer_id="CUST-MARINA",
                    product_id="PV-220",
                    quantity=90,
                    fulfilment_warehouse_id="MAA",
                    depends_on_shipment_id="SHP-1002",
                    due_date=base_day + timedelta(days=2),
                    promised_date=base_day + timedelta(days=2),
                    status="at_risk",
                ),
                CustomerOrder(
                    id="ORD-3002",
                    customer_id="CUST-ADYAR",
                    product_id="PV-220",
                    quantity=40,
                    fulfilment_warehouse_id="MAA",
                    depends_on_shipment_id="SHP-1002",
                    due_date=base_day + timedelta(days=2),
                    promised_date=base_day + timedelta(days=2),
                    status="at_risk",
                ),
                CustomerOrder(
                    id="ORD-3003",
                    customer_id="CUST-ENNORE",
                    product_id="PV-220",
                    quantity=30,
                    fulfilment_warehouse_id="MAA",
                    depends_on_shipment_id="SHP-1002",
                    due_date=base_day + timedelta(days=3),
                    promised_date=base_day + timedelta(days=3),
                    status="at_risk",
                ),
                CustomerOrder(
                    id="ORD-3004",
                    customer_id="CUST-PERUNGUDI",
                    product_id="PV-220",
                    quantity=20,
                    fulfilment_warehouse_id="MAA",
                    depends_on_shipment_id="SHP-1002",
                    due_date=base_day + timedelta(days=3),
                    promised_date=base_day + timedelta(days=3),
                    status="at_risk",
                ),
            ]
        )
        session.add_all(
            [
                TransferLane(
                    id="BLR-MAA",
                    from_warehouse_id="BLR",
                    to_warehouse_id="MAA",
                    cost_per_unit=Decimal("60.00"),
                    transit_days=1,
                    distance_km=345,
                ),
                TransferLane(
                    id="MYS-MAA",
                    from_warehouse_id="MYS",
                    to_warehouse_id="MAA",
                    cost_per_unit=Decimal("110.00"),
                    transit_days=2,
                    distance_km=480,
                ),
            ]
        )
        session.add_all(
            [
                Vehicle(id="VEH-21", type="truck", capacity_units=200, home_warehouse_id="BLR", status="idle"),
                Vehicle(id="VEH-22", type="truck", capacity_units=200, home_warehouse_id="MYS", status="idle"),
                Vehicle(id="VEH-23", type="truck", capacity_units=200, home_warehouse_id="MAA", status="in_transit"),
            ]
        )
        await session.flush()
        session.add_all(
            [
                Parcel(
                    id="PCL-5001",
                    description="High-Pressure Valve Manifold",
                    product_id="PV-220",
                    quantity=45,
                    transport_mode="road",
                    status="delayed",
                    origin_name="Coimbatore Supplier",
                    origin_lat=11.0168,
                    origin_lng=76.9558,
                    destination_name="Chennai DC",
                    destination_lat=13.0827,
                    destination_lng=80.2707,
                    current_location_name="NH-48 near Vellore",
                    position_lat=12.9165,
                    position_lng=79.1325,
                    vehicle_id="VEH-23",
                    shipment_id="SHP-1002",
                    eta="Day 5",
                    updated_at=now_ts,
                ),
                Parcel(
                    id="PCL-5002",
                    description="Pump Impeller Assembly",
                    product_id="PV-220",
                    quantity=35,
                    transport_mode="rail",
                    status="at_hub",
                    origin_name="Bengaluru Rail Freight Hub",
                    origin_lat=12.9716,
                    origin_lng=77.5946,
                    destination_name="Chennai DC",
                    destination_lat=13.0827,
                    destination_lng=80.2707,
                    current_location_name="Katpadi Rail Junction",
                    position_lat=12.9698,
                    position_lng=79.1376,
                    vehicle_id=None,
                    shipment_id=None,
                    eta="Day 2",
                    updated_at=now_ts,
                ),
                Parcel(
                    id="PCL-5003",
                    description="Actuator Seal Kit",
                    product_id="PV-220",
                    quantity=20,
                    transport_mode="air",
                    status="in_transit",
                    origin_name="Hyderabad Air Cargo",
                    origin_lat=17.2403,
                    origin_lng=78.4294,
                    destination_name="Chennai Air Cargo",
                    destination_lat=12.9941,
                    destination_lng=80.1709,
                    current_location_name="In Flight - Hyderabad-Chennai Corridor",
                    position_lat=15.0500,
                    position_lng=79.3500,
                    vehicle_id=None,
                    shipment_id=None,
                    eta="Day 1",
                    updated_at=now_ts,
                ),
                Parcel(
                    id="PCL-5004",
                    description="Bulk Valve Castings",
                    product_id="PV-220",
                    quantity=50,
                    transport_mode="sea",
                    status="in_transit",
                    origin_name="Visakhapatnam Port",
                    origin_lat=17.6868,
                    origin_lng=83.2185,
                    destination_name="Ennore Port Chennai",
                    destination_lat=13.2600,
                    destination_lng=80.3300,
                    current_location_name="Bay of Bengal off Nellore Coast",
                    position_lat=14.4426,
                    position_lng=80.2500,
                    vehicle_id=None,
                    shipment_id=None,
                    eta="Day 3",
                    updated_at=now_ts,
                ),
            ]
        )

    await session.flush()
    return base_day


async def _main(scenario: str) -> None:
    factory = get_session_factory()
    async with factory() as session:
        async with session.begin():
            await seed_scenario(session, scenario=scenario)
    await get_engine().dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed OVERRIDE simulated scenario.")
    parser.add_argument("--scenario", default="S1", choices=["S1", "S2"])
    args = parser.parse_args()
    asyncio.run(_main(args.scenario))
