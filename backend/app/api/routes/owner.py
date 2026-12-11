from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.dashboard import OwnerDashboardRead
from app.schemas.menu_item import MenuItemRead
from app.schemas.order import OrderRead, OrderStatusUpdate
from app.schemas.payment import ReturnDecisionRequest, ReturnDecisionUpdate
from app.services.menu_service import get_owner_restaurant, list_restaurant_menu
from app.services.order_service import (
    get_owner_dashboard,
    get_visible_order,
    list_orders,
    transition_order,
)
from app.services.payment_service import decide_owner_return, list_owner_returns
from app.utils.pagination import Page, PageQuery, page_response

router = APIRouter(prefix="/owner", tags=["restaurant owner"])
restaurant_router = APIRouter(prefix="/restaurant", tags=["restaurant owner"])


@router.get("/dashboard", response_model=OwnerDashboardRead)
def owner_dashboard(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.OWNER)),
):
    return get_owner_dashboard(db, user)


@router.get("/menu", response_model=Page[MenuItemRead])
def get_owner_menu(
    pagination: PageQuery = Depends(),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.OWNER)),
):
    restaurant = get_owner_restaurant(db, user)
    items, total = list_restaurant_menu(
        db,
        restaurant.id,
        page=pagination.page,
        limit=pagination.limit,
        include_unavailable=True,
    )
    return page_response(items, total, pagination.page, pagination.limit)


@router.get("/orders", response_model=Page[OrderRead])
def get_owner_orders(
    pagination: PageQuery = Depends(),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.OWNER)),
):
    orders, total = list_orders(
        db,
        user,
        page=pagination.page,
        limit=pagination.limit,
    )
    return page_response(orders, total, pagination.page, pagination.limit)


@router.get("/delivery-partners", response_model=list[dict[str, str]])
def list_delivery_partners(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.OWNER)),
):
    get_owner_restaurant(db, user)
    partners = db.scalars(
        select(User).where(User.role == UserRole.DELIVERY).order_by(User.full_name)
    ).all()
    return [{"id": partner.id, "full_name": partner.full_name} for partner in partners]


@router.patch("/orders/{order_id}/status", response_model=OrderRead)
def update_owner_order_status(
    order_id: str,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.OWNER)),
):
    order = get_visible_order(db, user, order_id)
    return transition_order(db, order, user, payload)


@router.get("/returns", response_model=Page[OrderRead])
def get_owner_returns(
    pagination: PageQuery = Depends(),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.OWNER)),
):
    orders, total = list_owner_returns(
        db,
        user,
        page=pagination.page,
        limit=pagination.limit,
    )
    return page_response(orders, total, pagination.page, pagination.limit)


@router.patch("/returns/{order_id}", response_model=OrderRead)
def review_owner_return(
    order_id: str,
    payload: ReturnDecisionUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.OWNER)),
):
    order = get_visible_order(db, user, order_id)
    return decide_owner_return(db, user, order, payload)


@restaurant_router.post("/orders/{order_id}/return-decision", response_model=OrderRead)
def decide_return_request(
    order_id: str,
    payload: ReturnDecisionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.OWNER)),
):
    order = get_visible_order(db, user, order_id)
    decision_status = "approved" if payload.decision == "approve" else "rejected"
    return decide_owner_return(
        db,
        user,
        order,
        ReturnDecisionUpdate(status=decision_status, admin_note=payload.admin_note),
    )
