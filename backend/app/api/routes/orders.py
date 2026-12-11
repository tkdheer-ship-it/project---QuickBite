from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.enums import OrderStatus, UserRole
from app.models.user import User
from app.schemas.order import DeliveryAddressUpdate, OrderCreate, OrderRead, OrderStatusUpdate
from app.schemas.payment import OrderPaymentRead, ReturnRequestCreate
from app.services.order_service import (
    create_order,
    get_visible_order,
    list_orders,
    transition_order,
)
from app.services.payment_service import (
    get_order_payment_details,
    request_order_return,
)
from app.utils.pagination import Page, PageQuery, page_response

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def place_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role != UserRole.CUSTOMER:
        raise HTTPException(
            status_code=403,
            detail="Only customers can place orders",
        )
    return create_order(db, user, payload)


@router.get("", response_model=Page[OrderRead])
def get_orders(
    pagination: PageQuery = Depends(),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    orders, total = list_orders(
        db,
        user,
        page=pagination.page,
        limit=pagination.limit,
    )
    return page_response(orders, total, pagination.page, pagination.limit)


@router.get("/{order_id}", response_model=OrderRead)
def get_order(
    order_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return get_visible_order(db, user, order_id)


@router.patch("/{order_id}/status", response_model=OrderRead)
def update_order_status(
    order_id: str,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = get_visible_order(db, user, order_id)
    return transition_order(db, order, user, payload)


@router.post("/{order_id}/cancel", response_model=OrderRead)
def cancel_order(
    order_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role != UserRole.CUSTOMER:
        raise HTTPException(
            status_code=403,
            detail="Only customers can use this cancellation route",
        )
    order = get_visible_order(db, user, order_id)
    return transition_order(
        db,
        order,
        user,
        OrderStatusUpdate(status=OrderStatus.CANCELLED),
    )


@router.patch("/{order_id}/address", response_model=OrderRead)
def update_delivery_address(
    order_id: str,
    payload: DeliveryAddressUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role != UserRole.CUSTOMER:
        raise HTTPException(status_code=403, detail="Only customers can update delivery addresses")
    order = get_visible_order(db, user, order_id)
    if order.status != OrderStatus.PLACED:
        raise HTTPException(status_code=409, detail="Delivery address can only be changed while the order is PLACED")
    order.delivery_address_text = payload.delivery_address_text
    try:
        db.commit()
        return get_visible_order(db, user, order_id)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Delivery address could not be updated") from exc


@router.get("/{order_id}/payment", response_model=OrderPaymentRead)
def get_order_payment(
    order_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = get_visible_order(db, user, order_id)
    return get_order_payment_details(db, order)


@router.post("/{order_id}/return-request", response_model=OrderRead)
def submit_return_request(
    order_id: str,
    payload: ReturnRequestCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role != UserRole.CUSTOMER:
        raise HTTPException(
            status_code=403,
            detail="Only customers can request order returns",
        )
    order = get_visible_order(db, user, order_id)
    return request_order_return(db, user, order, payload)
