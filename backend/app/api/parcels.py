from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import AuthenticatedUser, get_current_user, require_role
from app.db.models import Parcel, Product, Shipment, Vehicle
from app.db.session import get_db
from app.errors import DomainError
from app.schemas.parcels import (
    ParcelCreateIn,
    ParcelListOut,
    ParcelOut,
    ParcelStatus,
    TransportMode,
    normalize_parcel_status,
    normalize_transport_mode,
)

router = APIRouter(prefix="/api/v1/parcels", tags=["parcels"])


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _to_parcel_out(p: Parcel) -> ParcelOut:
    return ParcelOut(
        id=p.id,
        description=p.description,
        product_id=p.product_id,
        quantity=p.quantity,
        transport_mode=TransportMode(p.transport_mode),
        status=ParcelStatus(p.status),
        origin_name=p.origin_name,
        origin_lat=p.origin_lat,
        origin_lng=p.origin_lng,
        destination_name=p.destination_name,
        destination_lat=p.destination_lat,
        destination_lng=p.destination_lng,
        current_location_name=p.current_location_name,
        position_lat=p.position_lat,
        position_lng=p.position_lng,
        vehicle_id=p.vehicle_id,
        shipment_id=p.shipment_id,
        eta=p.eta,
        simulated=True,
        updated_at=_ensure_utc(p.updated_at),
    )


@router.get("", response_model=ParcelListOut)
async def list_parcels(
    mode: str | None = Query(default=None),
    status: str | None = Query(default=None),
    q: str | None = Query(default=None),
    _user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ParcelListOut:
    stmt = select(Parcel).order_by(Parcel.id)

    if mode is not None and mode.strip() != "":
        normalized_mode = normalize_transport_mode(mode)
        stmt = stmt.where(Parcel.transport_mode == normalized_mode.value)

    if status is not None and status.strip() != "":
        normalized_status = normalize_parcel_status(status)
        stmt = stmt.where(Parcel.status == normalized_status.value)

    if q is not None and q.strip() != "":
        pattern = f"%{_escape_like(q.strip())}%"
        stmt = stmt.where(
            or_(
                Parcel.id.ilike(pattern, escape="\\"),
                Parcel.description.ilike(pattern, escape="\\"),
                Parcel.current_location_name.ilike(pattern, escape="\\"),
                Parcel.origin_name.ilike(pattern, escape="\\"),
                Parcel.destination_name.ilike(pattern, escape="\\"),
            )
        )

    rows = (await db.execute(stmt)).scalars().all()
    return ParcelListOut(simulated=True, parcels=[_to_parcel_out(p) for p in rows])


@router.get("/{parcel_id}", response_model=ParcelOut)
async def get_parcel(
    parcel_id: str,
    _user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ParcelOut:
    parcel = await db.get(Parcel, parcel_id)
    if parcel is None:
        raise DomainError(404, "not_found", f"Parcel '{parcel_id}' not found.")
    return _to_parcel_out(parcel)


@router.post("", response_model=ParcelOut, status_code=201)
async def create_parcel(
    body: ParcelCreateIn,
    _user: AuthenticatedUser = Depends(require_role("operations_manager")),
    db: AsyncSession = Depends(get_db),
) -> ParcelOut:
    if await db.get(Parcel, body.id) is not None:
        raise DomainError(409, "parcel_exists", f"Parcel '{body.id}' already exists.")

    if body.product_id is not None and await db.get(Product, body.product_id) is None:
        raise DomainError(400, "validation_error", f"Unknown product_id '{body.product_id}'.")
    if body.vehicle_id is not None and await db.get(Vehicle, body.vehicle_id) is None:
        raise DomainError(400, "validation_error", f"Unknown vehicle_id '{body.vehicle_id}'.")
    if body.shipment_id is not None and await db.get(Shipment, body.shipment_id) is None:
        raise DomainError(400, "validation_error", f"Unknown shipment_id '{body.shipment_id}'.")

    parcel = Parcel(
        id=body.id,
        description=body.description,
        product_id=body.product_id,
        quantity=body.quantity,
        transport_mode=body.transport_mode.value,
        status=body.status.value,
        origin_name=body.origin_name if body.origin_name is not None else body.current_location_name,
        origin_lat=body.origin_lat if body.origin_lat is not None else body.position_lat,
        origin_lng=body.origin_lng if body.origin_lng is not None else body.position_lng,
        destination_name=(
            body.destination_name if body.destination_name is not None else body.current_location_name
        ),
        destination_lat=(
            body.destination_lat if body.destination_lat is not None else body.position_lat
        ),
        destination_lng=(
            body.destination_lng if body.destination_lng is not None else body.position_lng
        ),
        current_location_name=body.current_location_name,
        position_lat=body.position_lat,
        position_lng=body.position_lng,
        vehicle_id=body.vehicle_id,
        shipment_id=body.shipment_id,
        eta=body.eta,
        updated_at=datetime.now(timezone.utc),
    )
    db.add(parcel)
    await db.commit()
    await db.refresh(parcel)
    return _to_parcel_out(parcel)
