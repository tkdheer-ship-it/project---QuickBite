from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.dashboard import DeliveryDashboardRead
from app.schemas.order import OrderRead, OrderStatusUpdate
from app.services.order_service import (
    get_delivery_dashboard,
    get_visible_order,
    list_orders,
    transition_order,
)
from app.utils.pagination import Page, PageQuery, page_response

router = APIRouter(prefix="/delivery", tags=["delivery partner"])


@router.get("/dashboard", response_model=DeliveryDashboardRead)
def delivery_dashboard(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.DELIVERY)),
):
    return get_delivery_dashboard(db, user)


@router.get("/orders", response_model=Page[OrderRead])
def get_delivery_orders(
    pagination: PageQuery = Depends(),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.DELIVERY)),
):
    orders, total = list_orders(
        db,
        user,
        page=pagination.page,
        limit=pagination.limit,
    )
    return page_response(orders, total, pagination.page, pagination.limit)


@router.patch("/orders/{order_id}/status", response_model=OrderRead)
def update_delivery_order_status(
    order_id: str,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.DELIVERY)),
):
    order = get_visible_order(db, user, order_id)
    return transition_order(db, order, user, payload)
