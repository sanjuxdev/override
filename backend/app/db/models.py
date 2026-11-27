from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

JSONType = JSON().with_variant(JSONB(), "postgresql")
UUIDType = Text().with_variant(PG_UUID(as_uuid=False), "postgresql")


class Base(DeclarativeBase):
    pass


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True)
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class Warehouse(Base):
    __tablename__ = "warehouses"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str] = mapped_column(Text, nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)


class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    unit: Mapped[str] = mapped_column(Text, nullable=False)


class InventoryRecord(Base):
    __tablename__ = "inventory_records"
    __table_args__ = (
        CheckConstraint("reserved + blocked <= on_hand", name="ck_inventory_bounds"),
    )

    warehouse_id: Mapped[str] = mapped_column(
        Text, ForeignKey("warehouses.id"), primary_key=True
    )
    product_id: Mapped[str] = mapped_column(
        Text, ForeignKey("products.id"), primary_key=True
    )
    on_hand: Mapped[int] = mapped_column(Integer, nullable=False)
    reserved: Mapped[int] = mapped_column(Integer, nullable=False)
    blocked: Mapped[int] = mapped_column(Integer, nullable=False)
    last_verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)


class Shipment(Base):
    __tablename__ = "shipments"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    product_id: Mapped[str] = mapped_column(Text, ForeignKey("products.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    origin_name: Mapped[str] = mapped_column(Text, nullable=False)
    origin_lat: Mapped[float] = mapped_column(Float, nullable=False)
    origin_lng: Mapped[float] = mapped_column(Float, nullable=False)
    destination_warehouse_id: Mapped[str] = mapped_column(
        Text, ForeignKey("warehouses.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(Text, nullable=False)
    original_eta: Mapped[date] = mapped_column(Date, nullable=False)
    current_eta: Mapped[date] = mapped_column(Date, nullable=False)
    delay_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    position_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    position_lng: Mapped[float | None] = mapped_column(Float, nullable=True)


class CustomerOrder(Base):
    __tablename__ = "customer_orders"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    customer_id: Mapped[str] = mapped_column(Text, ForeignKey("customers.id"), nullable=False)
    product_id: Mapped[str] = mapped_column(Text, ForeignKey("products.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    fulfilment_warehouse_id: Mapped[str] = mapped_column(
        Text, ForeignKey("warehouses.id"), nullable=False
    )
    depends_on_shipment_id: Mapped[str | None] = mapped_column(
        Text, ForeignKey("shipments.id"), nullable=True
    )
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    promised_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    type: Mapped[str] = mapped_column(Text, nullable=False)
    capacity_units: Mapped[int] = mapped_column(Integer, nullable=False)
    home_warehouse_id: Mapped[str] = mapped_column(
        Text, ForeignKey("warehouses.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(Text, nullable=False)


class Parcel(Base):
    __tablename__ = "parcels"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_parcels_quantity_pos"),
        CheckConstraint(
            "transport_mode IN ('road', 'rail', 'air', 'sea')",
            name="ck_parcels_mode",
        ),
        CheckConstraint(
            "status IN ('in_transit', 'delayed', 'at_hub', 'delivered')",
            name="ck_parcels_status",
        ),
        Index("idx_parcels_mode_status", "transport_mode", "status"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    product_id: Mapped[str | None] = mapped_column(
        Text, ForeignKey("products.id"), nullable=True
    )
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    transport_mode: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, default="in_transit", nullable=False)
    origin_name: Mapped[str] = mapped_column(Text, default="", nullable=False)
    origin_lat: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    origin_lng: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    destination_name: Mapped[str] = mapped_column(Text, default="", nullable=False)
    destination_lat: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    destination_lng: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    current_location_name: Mapped[str] = mapped_column(Text, nullable=False)
    position_lat: Mapped[float] = mapped_column(Float, nullable=False)
    position_lng: Mapped[float] = mapped_column(Float, nullable=False)
    vehicle_id: Mapped[str | None] = mapped_column(
        Text, ForeignKey("vehicles.id"), nullable=True
    )
    shipment_id: Mapped[str | None] = mapped_column(
        Text, ForeignKey("shipments.id"), nullable=True
    )
    eta: Mapped[str] = mapped_column(Text, default="", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class TransferLane(Base):
    __tablename__ = "transfer_lanes"
    __table_args__ = (
        UniqueConstraint("from_warehouse_id", "to_warehouse_id", name="uq_lane_pair"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    from_warehouse_id: Mapped[str] = mapped_column(
        Text, ForeignKey("warehouses.id"), nullable=False
    )
    to_warehouse_id: Mapped[str] = mapped_column(
        Text, ForeignKey("warehouses.id"), nullable=False
    )
    cost_per_unit: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    transit_days: Mapped[int] = mapped_column(Integer, nullable=False)
    distance_km: Mapped[int] = mapped_column(Integer, nullable=False)


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    goal: Mapped[str] = mapped_column(Text, nullable=False)
    subject_shipment_id: Mapped[str] = mapped_column(
        Text, ForeignKey("shipments.id"), nullable=False
    )
    mode: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    active_run_id: Mapped[str | None] = mapped_column(UUIDType, nullable=True)
    investigation_complete: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[str] = mapped_column(UUIDType, ForeignKey("profiles.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class TaskConstraint(Base):
    __tablename__ = "task_constraints"
    __table_args__ = (
        Index("idx_task_constraints_task_status", "task_id", "status"),
    )

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True)
    task_id: Mapped[str] = mapped_column(
        UUIDType, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    type: Mapped[str] = mapped_column(Text, nullable=False)
    params: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    source_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    added_at_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    removed_at_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_by: Mapped[str] = mapped_column(UUIDType, ForeignKey("profiles.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True)
    task_id: Mapped[str] = mapped_column(
        UUIDType, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    base_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    trigger: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    agent_mode: Mapped[str] = mapped_column(Text, nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AgentActivity(Base):
    __tablename__ = "agent_activities"
    __table_args__ = (
        Index("idx_agent_activities_task_status", "task_id", "status"),
    )

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True)
    run_id: Mapped[str] = mapped_column(
        UUIDType, ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False
    )
    task_id: Mapped[str] = mapped_column(
        UUIDType, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    tool: Mapped[str] = mapped_column(Text, nullable=False)
    input: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    result: Mapped[dict[str, Any] | list[Any] | None] = mapped_column(JSONType, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AgentQuestion(Base):
    __tablename__ = "agent_questions"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True)
    task_id: Mapped[str] = mapped_column(
        UUIDType, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[str] = mapped_column(
        UUIDType, ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    choices: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    answered_by: Mapped[str | None] = mapped_column(
        UUIDType, ForeignKey("profiles.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PlanVersion(Base):
    __tablename__ = "plan_versions"
    __table_args__ = (
        UniqueConstraint("task_id", "version", name="uq_plan_versions_task_version"),
    )

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True)
    task_id: Mapped[str] = mapped_column(
        UUIDType, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    task_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    run_id: Mapped[str] = mapped_column(
        UUIDType, ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False
    )
    constraint_ids: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)
    result: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_source: Mapped[str] = mapped_column(Text, nullable=False)
    changes: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    rejected_options: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, default=list, nullable=False
    )
    status: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class Approval(Base):
    __tablename__ = "approvals"
    __table_args__ = (
        Index(
            "idx_approvals_pending_task",
            "task_id",
            unique=True,
            sqlite_where=text("status = 'pending'"),
            postgresql_where=text("status = 'pending'"),
        ),
    )

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True)
    task_id: Mapped[str] = mapped_column(
        UUIDType, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    plan_version_id: Mapped[str] = mapped_column(
        UUIDType, ForeignKey("plan_versions.id", ondelete="CASCADE"), nullable=False
    )
    option_id: Mapped[str] = mapped_column(Text, nullable=False)
    task_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    proposed_actions: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, nullable=False)
    payload_hash: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    requested_by: Mapped[str] = mapped_column(UUIDType, ForeignKey("profiles.id"), nullable=False)
    decided_by: Mapped[str | None] = mapped_column(
        UUIDType, ForeignKey("profiles.id"), nullable=True
    )
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class StockTransfer(Base):
    __tablename__ = "stock_transfers"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True)
    lane_id: Mapped[str] = mapped_column(Text, ForeignKey("transfer_lanes.id"), nullable=False)
    product_id: Mapped[str] = mapped_column(Text, ForeignKey("products.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    vehicle_id: Mapped[str | None] = mapped_column(Text, ForeignKey("vehicles.id"), nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    eta: Mapped[date] = mapped_column(Date, nullable=False)
    approval_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("approvals.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class OrderAllocation(Base):
    __tablename__ = "order_allocations"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True)
    order_id: Mapped[str] = mapped_column(Text, ForeignKey("customer_orders.id"), nullable=False)
    source_type: Mapped[str] = mapped_column(Text, nullable=False)
    source_ref: Mapped[str] = mapped_column(Text, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    approval_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("approvals.id"), nullable=False)


class ActionExecution(Base):
    __tablename__ = "action_executions"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True)
    approval_id: Mapped[str] = mapped_column(
        UUIDType, ForeignKey("approvals.id", ondelete="CASCADE"), nullable=False
    )
    task_id: Mapped[str] = mapped_column(
        UUIDType, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    action_type: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    before_state: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    after_state: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    executed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class TaskEvent(Base):
    __tablename__ = "task_events"
    __table_args__ = (
        UniqueConstraint("task_id", "seq", name="uq_task_events_task_seq"),
    )

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True)
    task_id: Mapped[str] = mapped_column(
        UUIDType, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    type: Mapped[str] = mapped_column(Text, nullable=False)
    actor: Mapped[str] = mapped_column(Text, nullable=False)
    actor_id: Mapped[str | None] = mapped_column(
        UUIDType, ForeignKey("profiles.id"), nullable=True
    )
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    run_id: Mapped[str | None] = mapped_column(UUIDType, nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
