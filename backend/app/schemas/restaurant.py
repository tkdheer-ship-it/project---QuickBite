from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class RestaurantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str
    address_text: str
    rating: Decimal | None
    image_url: str | None
    is_active: bool
    owner_user_id: str | None
