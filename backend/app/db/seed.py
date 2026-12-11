import os
from decimal import Decimal

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import create_tables, get_session_factory
from app.models.enums import UserRole
from app.models.menu_item import MenuItem
from app.models.restaurant import Restaurant
from app.models.user import User

RESTAURANTS = (
    {
        "id": "R001",
        "name": "Dosa District",
        "description": "Fresh dosas, idlis and authentic South Indian favourites.",
        "address_text": "Campus Market",
        "rating": Decimal("4.5"),
        "image_url": None,
    },
    {
        "id": "R002",
        "name": "Pizza Hut",
        "description": "Freshly baked pizzas with delicious toppings.",
        "address_text": "Main Road",
        "rating": Decimal("4.3"),
        "image_url": None,
    },
)

MENU_ITEMS = (
    {
        "id": "M001",
        "restaurant_id": "R001",
        "name": "Masala Dosa",
        "description": "Crispy dosa with potato masala.",
        "price_inr": Decimal("150.00"),
    },
    {
        "id": "M002",
        "restaurant_id": "R001",
        "name": "Idli Sambar",
        "description": "Soft idlis with sambar.",
        "price_inr": Decimal("100.00"),
    },
    {
        "id": "M003",
        "restaurant_id": "R001",
        "name": "Plain Dosa",
        "description": "Classic crispy dosa.",
        "price_inr": Decimal("110.00"),
    },
    {
        "id": "M004",
        "restaurant_id": "R002",
        "name": "Margherita Pizza",
        "description": "Cheese, tomato and basil.",
        "price_inr": Decimal("249.00"),
    },
)


def _optional_dev_user(
    db,
    email_variable: str,
    password_variable: str,
    full_name: str,
    role: UserRole,
) -> User | None:
    email = os.getenv(email_variable, "").strip().lower()
    password = os.getenv(password_variable, "")
    if bool(email) != bool(password):
        raise ValueError(
            f"Set both {email_variable} and {password_variable}, or leave both empty"
        )
    if not email:
        return None

    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            email=email,
            password_hash=hash_password(password),
            full_name=full_name,
            role=role,
        )
        db.add(user)
        db.flush()
    elif user.role != role:
        raise ValueError(f"{email_variable} belongs to a user with another role")
    return user


def seed_data() -> None:
    create_tables()
    factory = get_session_factory()
    with factory() as db:
        try:
            owner = _optional_dev_user(
                db,
                "SEED_OWNER_EMAIL",
                "SEED_OWNER_PASSWORD",
                "Development Owner",
                UserRole.OWNER,
            )
            _optional_dev_user(
                db,
                "SEED_DELIVERY_EMAIL",
                "SEED_DELIVERY_PASSWORD",
                "Development Delivery Partner",
                UserRole.DELIVERY,
            )

            for values in RESTAURANTS:
                restaurant = db.get(Restaurant, values["id"])
                if restaurant is None:
                    restaurant = Restaurant(**values)
                    db.add(restaurant)
            db.flush()

            if owner:
                restaurant = db.get(Restaurant, "R001")
                if restaurant.owner_user_id not in (None, owner.id):
                    raise ValueError("R001 already has a different owner")
                if owner.restaurant_id not in (None, "R001"):
                    raise ValueError("Development owner is linked to another restaurant")
                restaurant.owner_user_id = owner.id
                owner.restaurant_id = restaurant.id

            for values in MENU_ITEMS:
                if db.get(MenuItem, values["id"]) is None:
                    db.add(MenuItem(**values, is_available=True))
            db.commit()
        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    seed_data()
    print("Seed data is present.")

