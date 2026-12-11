from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.menu_item import MenuItem
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.menu_item import MenuItemCreate, MenuItemUpdate


def get_owner_restaurant(db: Session, owner: User) -> Restaurant:
    restaurant = db.scalar(
        select(Restaurant).where(Restaurant.owner_user_id == owner.id)
    )
    if restaurant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No restaurant is linked to this owner account",
        )
    return restaurant


def list_restaurants(
    db: Session,
    page: int,
    limit: int,
) -> tuple[list[Restaurant], int]:
    total = (
        db.scalar(
            select(func.count())
            .select_from(Restaurant)
            .where(Restaurant.is_active.is_(True))
        )
        or 0
    )
    restaurants = db.scalars(
        select(Restaurant)
        .where(Restaurant.is_active.is_(True))
        .order_by(Restaurant.id.asc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    return list(restaurants), total


def get_restaurant(db: Session, restaurant_id: str) -> Restaurant:
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None or not restaurant.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Restaurant not found",
        )
    return restaurant


def list_restaurant_menu(
    db: Session,
    restaurant_id: str,
    page: int,
    limit: int,
    include_unavailable: bool = False,
) -> tuple[list[MenuItem], int]:
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None or (not include_unavailable and not restaurant.is_active):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Restaurant not found",
        )

    filters = [MenuItem.restaurant_id == restaurant_id]
    if not include_unavailable:
        filters.append(MenuItem.is_available.is_(True))

    total = db.scalar(select(func.count()).select_from(MenuItem).where(*filters)) or 0
    items = db.scalars(
        select(MenuItem)
        .where(*filters)
        .order_by(MenuItem.created_at.asc(), MenuItem.id.asc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    return list(items), total


def get_menu_item(db: Session, menu_item_id: str) -> MenuItem:
    item = db.scalar(
        select(MenuItem)
        .join(Restaurant, MenuItem.restaurant_id == Restaurant.id)
        .where(
            MenuItem.id == menu_item_id,
            MenuItem.is_available.is_(True),
            Restaurant.is_active.is_(True),
        )
    )
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu item not found",
        )
    return item


def _get_owned_menu_item(db: Session, owner: User, menu_item_id: str) -> MenuItem:
    restaurant = get_owner_restaurant(db, owner)
    item = db.get(MenuItem, menu_item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu item not found",
        )
    if item.restaurant_id != restaurant.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot modify another restaurant's menu item",
        )
    return item


def create_menu_item(
    db: Session,
    owner: User,
    payload: MenuItemCreate,
) -> MenuItem:
    restaurant = get_owner_restaurant(db, owner)
    item = MenuItem(
        restaurant_id=restaurant.id,
        name=payload.name,
        description=payload.description,
        price_inr=payload.price_inr,
        is_available=payload.is_available,
        image_url=payload.image_url,
    )
    try:
        db.add(item)
        db.commit()
        db.refresh(item)
        return item
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Menu item could not be created",
        ) from exc


def update_menu_item(
    db: Session,
    owner: User,
    menu_item_id: str,
    payload: MenuItemUpdate,
) -> MenuItem:
    item = _get_owned_menu_item(db, owner, menu_item_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one field to update",
        )
    for field, value in updates.items():
        setattr(item, field, value)
    try:
        db.commit()
        db.refresh(item)
        return item
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Menu item could not be updated",
        ) from exc


def set_menu_item_availability(
    db: Session,
    owner: User,
    menu_item_id: str,
    is_available: bool,
) -> MenuItem:
    item = _get_owned_menu_item(db, owner, menu_item_id)
    item.is_available = is_available
    try:
        db.commit()
        db.refresh(item)
        return item
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Menu item availability could not be updated",
        ) from exc
