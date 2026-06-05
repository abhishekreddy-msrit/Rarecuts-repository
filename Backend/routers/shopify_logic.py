"""Custom Shopify workflow endpoints — order tracking and related automation (stubbed)."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Path
from pydantic import BaseModel

router = APIRouter()


class OrderMilestone(BaseModel):
    """Single fulfillment checkpoint on an order timeline."""

    label: str
    completed: bool
    timestamp: datetime | None = None


class OrderTrackingResponse(BaseModel):
    """Structured fulfillment log returned to the Next.js frontend."""

    order_id: str
    current_status: str
    milestones: list[OrderMilestone]


@router.get("/order-tracking/{order_id}", response_model=OrderTrackingResponse)
async def get_order_tracking(
    order_id: Annotated[str, Path(min_length=1, max_length=64, description="Shopify order ID")],
) -> OrderTrackingResponse:
    """
    Retrieve fulfillment status and milestone timeline for an order.

    Returns mock data until the Shopify Admin API integration is implemented.
    """
    now = datetime.now(UTC)

    return OrderTrackingResponse(
        order_id=order_id,
        current_status="Shipped",
        milestones=[
            OrderMilestone(label="Item Received", completed=True, timestamp=now),
            OrderMilestone(label="Processing", completed=True, timestamp=now),
            OrderMilestone(label="Shipped", completed=True, timestamp=now),
        ],
    )