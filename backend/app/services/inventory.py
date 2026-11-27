from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Customer,
    CustomerOrder,
    InventoryRecord,
    Shipment,
    StockTransfer,
    TransferLane,
    Vehicle,
)


@dataclass(frozen=True)
class InventoryRecordData:
    warehouse_id: str
    product_id: str
    on_hand: int
    reserved: int
    blocked: int
    last_verified_at: datetime


@dataclass(frozen=True)
class ShipmentData:
    id: str
    product_id: str
    quantity: int
    destination_warehouse_id: str
    status: str
    original_eta: date
    current_eta: date
    delay_reason: str | None = None


@dataclass(frozen=True)
class TransferData:
    id: str
    lane_id: str
    to_warehouse_id: str
    product_id: str
    quantity: int
    status: str


@dataclass(frozen=True)
class OrderData:
    id: str
    customer_id: str
    customer_name: str
    customer_priority: int
    product_id: str
    quantity: int
    fulfilment_warehouse_id: str
    depends_on_shipment_id: str | None
    due_date: date
    promised_date: date
    status: str


@dataclass(frozen=True)
class LaneData:
    id: str
    from_warehouse_id: str
    to_warehouse_id: str
    cost_per_unit: float
    transit_days: int
    distance_km: int


@dataclass(frozen=True)
class VehicleData:
    id: str
    home_warehouse_id: str
    status: str
    capacity_units: int


@dataclass(frozen=True)
class InventoryAvailability:
    warehouse_id: str
    product_id: str
    on_hand: int
    reserved: int
    blocked: int
    available: int
    incoming: int
    stale: bool
    last_verified_at: datetime


def is_stale(
    last_verified_at: datetime,
    stale_hours: int = 24,
    now: datetime | None = None,
) -> bool:
    ref_now = now or datetime.now(timezone.utc)
    ts = last_verified_at
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return ts < (ref_now - timedelta(hours=stale_hours))


def compute_availability(
    records: list[InventoryRecordData],
    shipments: list[ShipmentData],
    transfers: list[TransferData],
    stale_hours: int = 24,
    now: datetime | None = None,
) -> list[InventoryAvailability]:
    ref_now = now or datetime.now(timezone.utc)
    result: list[InventoryAvailability] = []
    for rec in records:
        available = rec.on_hand - rec.reserved - rec.blocked
        incoming_shipments = sum(
            s.quantity
            for s in shipments
            if s.destination_warehouse_id == rec.warehouse_id
            and s.product_id == rec.product_id
            and s.status != "received"
        )
        incoming_transfers = sum(
            t.quantity
            for t in transfers
            if t.to_warehouse_id == rec.warehouse_id
            and t.product_id == rec.product_id
            and t.status != "received"
        )
        verified_at = rec.last_verified_at
        if verified_at.tzinfo is None:
            verified_at = verified_at.replace(tzinfo=timezone.utc)
        result.append(
            InventoryAvailability(
                warehouse_id=rec.warehouse_id,
                product_id=rec.product_id,
                on_hand=rec.on_hand,
                reserved=rec.reserved,
                blocked=rec.blocked,
                available=available,
                incoming=incoming_shipments + incoming_transfers,
                stale=is_stale(verified_at, stale_hours=stale_hours, now=ref_now),
                last_verified_at=verified_at,
            )
        )
    return result


def find_affected_orders(shipment_id: str, orders: list[OrderData]) -> list[OrderData]:
    return [o for o in orders if o.depends_on_shipment_id == shipment_id]


async def load_inventory_availability(
    session: AsyncSession,
    product_id: str | None = None,
    stale_hours: int = 24,
) -> list[InventoryAvailability]:
    stmt = select(InventoryRecord).order_by(
        InventoryRecord.warehouse_id, InventoryRecord.product_id
    )
    if product_id is not None:
        stmt = stmt.where(InventoryRecord.product_id == product_id)
    inv_rows = (await session.execute(stmt)).scalars().all()

    ship_stmt = select(Shipment)
    if product_id is not None:
        ship_stmt = ship_stmt.where(Shipment.product_id == product_id)
    ship_rows = (await session.execute(ship_stmt)).scalars().all()

    lanes = (await session.execute(select(TransferLane))).scalars().all()
    lane_to_wh = {lane.id: lane.to_warehouse_id for lane in lanes}

    trans_stmt = select(StockTransfer)
    if product_id is not None:
        trans_stmt = trans_stmt.where(StockTransfer.product_id == product_id)
    trans_rows = (await session.execute(trans_stmt)).scalars().all()

    records = [
        InventoryRecordData(
            warehouse_id=r.warehouse_id,
            product_id=r.product_id,
            on_hand=r.on_hand,
            reserved=r.reserved,
            blocked=r.blocked,
            last_verified_at=r.last_verified_at,
        )
        for r in inv_rows
    ]
    shipments = [
        ShipmentData(
            id=s.id,
            product_id=s.product_id,
            quantity=s.quantity,
            destination_warehouse_id=s.destination_warehouse_id,
            status=s.status,
            original_eta=s.original_eta,
            current_eta=s.current_eta,
            delay_reason=s.delay_reason,
        )
        for s in ship_rows
    ]
    transfers = [
        TransferData(
            id=t.id,
            lane_id=t.lane_id,
            to_warehouse_id=lane_to_wh[t.lane_id],
            product_id=t.product_id,
            quantity=t.quantity,
            status=t.status,
        )
        for t in trans_rows
        if t.lane_id in lane_to_wh
    ]
    return compute_availability(records, shipments, transfers, stale_hours=stale_hours)


async def load_shipment(session: AsyncSession, shipment_id: str) -> ShipmentData | None:
    s = await session.get(Shipment, shipment_id)
    if s is None:
        return None
    return ShipmentData(
        id=s.id,
        product_id=s.product_id,
        quantity=s.quantity,
        destination_warehouse_id=s.destination_warehouse_id,
        status=s.status,
        original_eta=s.original_eta,
        current_eta=s.current_eta,
        delay_reason=s.delay_reason,
    )


async def load_affected_orders(session: AsyncSession, shipment_id: str) -> list[OrderData]:
    rows = (
        await session.execute(
            select(CustomerOrder, Customer.name, Customer.priority)
            .join(Customer, CustomerOrder.customer_id == Customer.id)
            .where(CustomerOrder.depends_on_shipment_id == shipment_id)
            .order_by(CustomerOrder.id)
        )
    ).all()
    return [
        OrderData(
            id=o.id,
            customer_id=o.customer_id,
            customer_name=cust_name,
            customer_priority=cust_priority,
            product_id=o.product_id,
            quantity=o.quantity,
            fulfilment_warehouse_id=o.fulfilment_warehouse_id,
            depends_on_shipment_id=o.depends_on_shipment_id,
            due_date=o.due_date,
            promised_date=o.promised_date,
            status=o.status,
        )
        for o, cust_name, cust_priority in rows
    ]


async def load_transfer_lanes(
    session: AsyncSession, to_warehouse_id: str | None = None
) -> list[LaneData]:
    stmt = select(TransferLane).order_by(TransferLane.cost_per_unit, TransferLane.id)
    if to_warehouse_id is not None:
        stmt = stmt.where(TransferLane.to_warehouse_id == to_warehouse_id)
    rows = (await session.execute(stmt)).scalars().all()
    return [
        LaneData(
            id=lane.id,
            from_warehouse_id=lane.from_warehouse_id,
            to_warehouse_id=lane.to_warehouse_id,
            cost_per_unit=float(lane.cost_per_unit),
            transit_days=lane.transit_days,
            distance_km=lane.distance_km,
        )
        for lane in rows
    ]


async def load_vehicles(session: AsyncSession) -> list[VehicleData]:
    rows = (await session.execute(select(Vehicle).order_by(Vehicle.id))).scalars().all()
    return [
        VehicleData(
            id=v.id,
            home_warehouse_id=v.home_warehouse_id,
            status=v.status,
            capacity_units=v.capacity_units,
        )
        for v in rows
    ]
