from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import AuthenticatedUser, get_current_user
from app.config import Settings, get_settings
from app.db.models import (
    Customer,
    CustomerOrder,
    Shipment,
    StockTransfer,
    TransferLane,
    Vehicle,
    Warehouse,
)
from app.db.session import get_db
from app.schemas.operations import (
    GeoPointOut,
    InventoryOut,
    LaneOut,
    OperationsSnapshotOut,
    OrderOut,
    ShipmentOut,
    TransferOut,
    VehicleOut,
    WarehouseOut,
)
from app.services.inventory import load_inventory_availability

router = APIRouter(prefix="/api/v1/operations", tags=["operations"])


@router.get("/snapshot", response_model=OperationsSnapshotOut)
async def get_operations_snapshot(
    _user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> OperationsSnapshotOut:
    warehouses = (await db.execute(select(Warehouse).order_by(Warehouse.id))).scalars().all()
    inv_items = await load_inventory_availability(
        db, stale_hours=settings.stale_inventory_hours
    )
    shipments = (await db.execute(select(Shipment).order_by(Shipment.id))).scalars().all()
    order_rows = (
        await db.execute(
            select(CustomerOrder, Customer.name)
            .join(Customer, CustomerOrder.customer_id == Customer.id)
            .order_by(CustomerOrder.id)
        )
    ).all()
    lanes = (await db.execute(select(TransferLane).order_by(TransferLane.id))).scalars().all()
    transfers = (await db.execute(select(StockTransfer).order_by(StockTransfer.created_at))).scalars().all()
    vehicles = (await db.execute(select(Vehicle).order_by(Vehicle.id))).scalars().all()

    scenario = "S2" if any(s.id == "SHP-1002" for s in shipments) else "S1"
    day0 = (shipments[0].original_eta - timedelta(days=1)) if shipments else datetime.now(timezone.utc).date()

    inventory_out = [
        InventoryOut(
            warehouse_id=item.warehouse_id,
            product_id=item.product_id,
            on_hand=item.on_hand,
            reserved=item.reserved,
            blocked=item.blocked,
            available=item.available,
            incoming=item.incoming,
            stale=item.stale,
            last_verified_at=item.last_verified_at,
        )
        for item in inv_items
    ]

    return OperationsSnapshotOut(
        simulated=True,
        scenario=scenario,
        day0=day0,
        warehouses=[
            WarehouseOut(id=w.id, name=w.name, city=w.city, lat=w.lat, lng=w.lng)
            for w in warehouses
        ],
        inventory=inventory_out,
        shipments=[
            ShipmentOut(
                id=s.id,
                product_id=s.product_id,
                quantity=s.quantity,
                destination_warehouse_id=s.destination_warehouse_id,
                status=s.status,
                original_eta=s.original_eta,
                current_eta=s.current_eta,
                delay_reason=s.delay_reason,
                origin=GeoPointOut(name=s.origin_name, lat=s.origin_lat, lng=s.origin_lng),
                position=(
                    GeoPointOut(lat=s.position_lat, lng=s.position_lng)
                    if s.position_lat is not None and s.position_lng is not None
                    else None
                ),
            )
            for s in shipments
        ],
        orders=[
            OrderOut(
                id=o.id,
                customer_id=o.customer_id,
                customer_name=cust_name,
                product_id=o.product_id,
                quantity=o.quantity,
                fulfilment_warehouse_id=o.fulfilment_warehouse_id,
                depends_on_shipment_id=o.depends_on_shipment_id,
                due_date=o.due_date,
                promised_date=o.promised_date,
                status=o.status,
            )
            for o, cust_name in order_rows
        ],
        lanes=[
            LaneOut(
                id=lane.id,
                from_warehouse_id=lane.from_warehouse_id,
                to_warehouse_id=lane.to_warehouse_id,
                cost_per_unit=float(lane.cost_per_unit),
                transit_days=lane.transit_days,
                distance_km=lane.distance_km,
            )
            for lane in lanes
        ],
        transfers=[
            TransferOut(
                id=t.id,
                lane_id=t.lane_id,
                product_id=t.product_id,
                quantity=t.quantity,
                cost=float(t.cost),
                vehicle_id=t.vehicle_id,
                status=t.status,
                eta=t.eta,
            )
            for t in transfers
        ],
        vehicles=[
            VehicleOut(
                id=v.id,
                type=v.type,
                capacity_units=v.capacity_units,
                home_warehouse_id=v.home_warehouse_id,
                status=v.status,
            )
            for v in vehicles
        ],
    )
