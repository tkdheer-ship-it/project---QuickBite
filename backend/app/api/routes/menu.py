from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.menu_item import (
    MenuItemAvailabilityUpdate,
    MenuItemCreate,
    MenuItemRead,
    MenuItemUpdate,
)
from app.services.menu_service import (
    create_menu_item,
    get_menu_item,
    list_restaurant_menu,
    set_menu_item_availability,
    update_menu_item,
)
from app.utils.pagination import Page, PageQuery, page_response

router = APIRouter(tags=["menu"])


@router.get(
    "/restaurants/{restaurant_id}/menu",
    response_model=Page[MenuItemRead],
)
def get_restaurant_menu(
    restaurant_id: str,
    pagination: PageQuery = Depends(),
    db: Session = Depends(get_db),
):
    items, total = list_restaurant_menu(
        db,
        restaurant_id,
        page=pagination.page,
        limit=pagination.limit,
        include_unavailable=False,
    )
    return page_response(items, total, pagination.page, pagination.limit)


@router.get("/menu/{menu_item_id}", response_model=MenuItemRead)
def get_menu_item_detail(
    menu_item_id: str,
    db: Session = Depends(get_db),
):
    return get_menu_item(db, menu_item_id)


@router.post(
    "/owner/menu",
    response_model=MenuItemRead,
    status_code=status.HTTP_201_CREATED,
)
def add_owner_menu_item(
    payload: MenuItemCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.OWNER)),
):
    return create_menu_item(db, user, payload)


@router.put("/owner/menu/{menu_item_id}", response_model=MenuItemRead)
def edit_owner_menu_item(
    menu_item_id: str,
    payload: MenuItemUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.OWNER)),
):
    return update_menu_item(db, user, menu_item_id, payload)


@router.patch(
    "/owner/menu/{menu_item_id}/availability",
    response_model=MenuItemRead,
)
def toggle_owner_menu_item_availability(
    menu_item_id: str,
    payload: MenuItemAvailabilityUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.OWNER)),
):
    return set_menu_item_availability(
        db,
        user,
        menu_item_id,
        payload.is_available,
    )
