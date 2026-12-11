from datetime import datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.models.enums import OrderStatus, PaymentStatus, ReturnStatus


class OrderItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    menu_item_id: str = Field(min_length=1, max_length=36)
    quantity: int = Field(gt=0, le=100)


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    restaurant_id: str = Field(min_length=1, max_length=32)
    items: list[OrderItemCreate] = Field(min_length=1, max_length=50)
    delivery_address_text: str = Field(min_length=1, max_length=2000)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("delivery_address_text")
    @classmethod
    def strip_delivery_address(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Delivery address cannot be blank")
        return value

    @model_validator(mode="after")
    def unique_menu_items(self):
        item_ids = [item.menu_item_id for item in self.items]
        if len(item_ids) != len(set(item_ids)):
            raise ValueError("Each menu item may only appear once")
        return self


class OrderStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: OrderStatus
    delivery_partner_id: str | None = Field(default=None, max_length=36)


class DeliveryAddressUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delivery_address_text: str = Field(min_length=1, max_length=2000)

    @field_validator("delivery_address_text")
    @classmethod
    def strip_delivery_address(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Delivery address cannot be blank")
        return value


class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    menu_item_id: str
    item_name_snapshot: str
    unit_price_snapshot: Decimal
    quantity: int


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    customer_id: str
    restaurant_id: str
    delivery_partner_id: str | None
    status: OrderStatus
    delivery_address_text: str
    notes: str | None
    subtotal_inr: Decimal
    payment_status: PaymentStatus
    return_status: ReturnStatus
    return_reason: str | None
    return_admin_note: str | None
    placed_at: datetime
    updated_at: datetime
    items: list[OrderItemRead]

