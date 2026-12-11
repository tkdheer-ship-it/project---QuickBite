from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.schemas.order import OrderRead
from app.schemas.restaurant import RestaurantRead


class AdminReminderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    order_id: str
    restaurant_id: str
    message: str
    created_at: datetime


class OwnerDashboardRead(BaseModel):
    restaurant: RestaurantRead
    total_orders: int
    active_orders: int
    delivered_orders: int
    cancelled_orders: int
    pending_returns: int
    total_revenue_inr: Decimal
    available_menu_items: int
    total_menu_items: int
    recent_reminders: list[AdminReminderRead]


class DeliveryDashboardRead(BaseModel):
    assigned_count: int
    out_for_delivery_count: int
    delivered_count: int
    active_orders: list[OrderRead]
