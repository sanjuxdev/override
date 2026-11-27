from datetime import date, datetime
from pydantic import BaseModel


class WarehouseOut(BaseModel):
    id: str
    name: str
    city: str
    lat: float
    lng: float


class InventoryOut(BaseModel):
    warehouse_id: str
    product_id: str
    on_hand: int
    reserved: int
    blocked: int
    available: int
    incoming: int
    stale: bool
    last_verified_at: datetime


class GeoPointOut(BaseModel):
    name: str | None = None
    lat: float
    lng: float


class ShipmentOut(BaseModel):
    id: str
    product_id: str
    quantity: int
    destination_warehouse_id: str
    status: str
    original_eta: date
    current_eta: date
    delay_reason: str | None
    origin: GeoPointOut
    position: GeoPointOut | None


class OrderOut(BaseModel):
    id: str
    customer_id: str
    customer_name: str
    product_id: str
    quantity: int
    fulfilment_warehouse_id: str
    depends_on_shipment_id: str | None
    due_date: date
    promised_date: date
    status: str


class LaneOut(BaseModel):
    id: str
    from_warehouse_id: str
    to_warehouse_id: str
    cost_per_unit: float
    transit_days: int
    distance_km: int


class TransferOut(BaseModel):
    id: str
    lane_id: str
    product_id: str
    quantity: int
    cost: float
    vehicle_id: str | None
    status: str
    eta: date


class VehicleOut(BaseModel):
    id: str
    type: str
    capacity_units: int
    home_warehouse_id: str
    status: str


class OperationsSnapshotOut(BaseModel):
    simulated: bool = True
    scenario: str
    day0: date
    warehouses: list[WarehouseOut]
    inventory: list[InventoryOut]
    shipments: list[ShipmentOut]
    orders: list[OrderOut]
    lanes: list[LaneOut]
    transfers: list[TransferOut]
    vehicles: list[VehicleOut]


class AvailabilityResponseOut(BaseModel):
    product_id: str
    inventory: list[InventoryOut]
    total_available: int


class ResetDemoOut(BaseModel):
    reset: bool = True
    scenario: str
    day0: date
