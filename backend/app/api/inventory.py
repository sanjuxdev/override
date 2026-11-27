from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import AuthenticatedUser, get_current_user
from app.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.operations import AvailabilityResponseOut, InventoryOut
from app.services.inventory import load_inventory_availability

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("/availability", response_model=AvailabilityResponseOut)
async def get_inventory_availability(
    product_id: str = Query(min_length=1),
    _user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AvailabilityResponseOut:
    items = await load_inventory_availability(
        db,
        product_id=product_id,
        stale_hours=settings.stale_inventory_hours,
    )
    return AvailabilityResponseOut(
        product_id=product_id,
        inventory=[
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
            for item in items
        ],
        total_available=sum(item.available for item in items),
    )
