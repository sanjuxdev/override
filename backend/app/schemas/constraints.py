from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field


class ReserveStockParams(BaseModel):
    product_id: str = Field(min_length=1)
    customer_id: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    warehouse_id: str = Field(min_length=1)


class AllowTransferParams(BaseModel):
    from_warehouse_id: str = Field(min_length=1)
    to_warehouse_id: str = Field(min_length=1)


class TransportBudgetParams(BaseModel):
    max_cost: float = Field(ge=0)
    currency: Literal["INR"] = "INR"


class ExcludeWarehouseParams(BaseModel):
    warehouse_id: str = Field(min_length=1)


class CustomerPriorityParams(BaseModel):
    customer_id: str = Field(min_length=1)
    priority: int = Field(ge=1, le=5)


class ReserveStockConstraint(BaseModel):
    type: Literal["reserve_stock"]
    params: ReserveStockParams


class AllowTransferConstraint(BaseModel):
    type: Literal["allow_transfer"]
    params: AllowTransferParams


class TransportBudgetConstraint(BaseModel):
    type: Literal["transport_budget"]
    params: TransportBudgetParams


class ExcludeWarehouseConstraint(BaseModel):
    type: Literal["exclude_warehouse"]
    params: ExcludeWarehouseParams


class CustomerPriorityConstraint(BaseModel):
    type: Literal["customer_priority"]
    params: CustomerPriorityParams


ConstraintSpec = Annotated[
    Union[
        ReserveStockConstraint,
        AllowTransferConstraint,
        TransportBudgetConstraint,
        ExcludeWarehouseConstraint,
        CustomerPriorityConstraint,
    ],
    Field(discriminator="type"),
]


class ActiveConstraint(BaseModel):
    id: str
    type: Literal[
        "reserve_stock",
        "allow_transfer",
        "transport_budget",
        "exclude_warehouse",
        "customer_priority",
    ]
    params: dict[str, object]
    status: str = "active"
    source: str = "human_direct"
    source_text: str | None = None
    added_at_revision: int = 1
