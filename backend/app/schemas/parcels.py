from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, field_validator
from pydantic_core import PydanticCustomError

from app.errors import DomainError


class TransportMode(str, Enum):
    road = "road"
    rail = "rail"
    air = "air"
    sea = "sea"


class ParcelStatus(str, Enum):
    in_transit = "in_transit"
    delayed = "delayed"
    at_hub = "at_hub"
    delivered = "delivered"


MODE_ALIASES: dict[str, str] = {
    "truck": "road",
    "maritime": "sea",
}


def normalize_transport_mode(raw: str) -> TransportMode:
    val = raw.strip().lower()
    canonical = MODE_ALIASES.get(val, val)
    try:
        return TransportMode(canonical)
    except ValueError as exc:
        raise DomainError(
            400,
            "validation_error",
            f"Invalid transport_mode '{raw}'. Expected one of: road, rail, air, sea (or aliases truck, maritime).",
        ) from exc


def normalize_parcel_status(raw: str) -> ParcelStatus:
    val = raw.strip().lower()
    try:
        return ParcelStatus(val)
    except ValueError as exc:
        raise DomainError(
            400,
            "validation_error",
            f"Invalid parcel status '{raw}'. Expected one of: in_transit, delayed, at_hub, delivered.",
        ) from exc


class ParcelCreateIn(BaseModel):
    id: str = Field(min_length=1)
    current_location_name: str = Field(min_length=1)
    position_lat: float = Field(ge=-90.0, le=90.0, allow_inf_nan=False)
    position_lng: float = Field(ge=-180.0, le=180.0, allow_inf_nan=False)
    transport_mode: TransportMode
    status: ParcelStatus = ParcelStatus.in_transit
    description: str = ""
    product_id: str | None = None
    quantity: int = Field(default=1, gt=0)
    origin_name: str | None = None
    origin_lat: float | None = Field(default=None, ge=-90.0, le=90.0, allow_inf_nan=False)
    origin_lng: float | None = Field(default=None, ge=-180.0, le=180.0, allow_inf_nan=False)
    destination_name: str | None = None
    destination_lat: float | None = Field(default=None, ge=-90.0, le=90.0, allow_inf_nan=False)
    destination_lng: float | None = Field(default=None, ge=-180.0, le=180.0, allow_inf_nan=False)
    vehicle_id: str | None = None
    shipment_id: str | None = None
    eta: str = "TBD"

    @field_validator("id", "current_location_name")
    @classmethod
    def _strip_non_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise PydanticCustomError("string_too_short", "Field must not be blank.")
        return stripped

    @field_validator("transport_mode", mode="before")
    @classmethod
    def _normalize_mode(cls, value: object) -> TransportMode:
        if isinstance(value, TransportMode):
            return value
        if not isinstance(value, str):
            raise PydanticCustomError("string_type", "transport_mode must be a string.")
        val = value.strip().lower()
        canonical = MODE_ALIASES.get(val, val)
        try:
            return TransportMode(canonical)
        except ValueError as exc:
            raise PydanticCustomError(
                "enum",
                "Invalid transport_mode '{val}'. Expected road, rail, air, sea, truck, or maritime.",
                {"val": value},
            ) from exc

    @field_validator("status", mode="before")
    @classmethod
    def _normalize_status(cls, value: object) -> ParcelStatus:
        if isinstance(value, ParcelStatus):
            return value
        if not isinstance(value, str):
            raise PydanticCustomError("string_type", "status must be a string.")
        val = value.strip().lower()
        try:
            return ParcelStatus(val)
        except ValueError as exc:
            raise PydanticCustomError(
                "enum",
                "Invalid status '{val}'. Expected in_transit, delayed, at_hub, or delivered.",
                {"val": value},
            ) from exc


class ParcelOut(BaseModel):
    id: str
    description: str
    product_id: str | None
    quantity: int
    transport_mode: TransportMode
    status: ParcelStatus
    origin_name: str
    origin_lat: float
    origin_lng: float
    destination_name: str
    destination_lat: float
    destination_lng: float
    current_location_name: str
    position_lat: float
    position_lng: float
    vehicle_id: str | None
    shipment_id: str | None
    eta: str
    simulated: bool = True
    updated_at: datetime


class ParcelListOut(BaseModel):
    simulated: bool = True
    parcels: list[ParcelOut]
