from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.models.enums import (
    LedgerEntryType,
    OrderStatus,
    PaymentStatus,
    ReturnStatus,
)
from app.models.order import Order
from app.models.payment import PaymentLedger
from app.models.user import User
from app.schemas.payment import ReturnDecisionUpdate, ReturnRequestCreate
from app.services.menu_service import get_owner_restaurant
from app.services.reminder_service import add_order_reminder


def add_mock_charge(db: Session, order: Order, actor_id: str) -> PaymentLedger:
    entry = PaymentLedger(
        order_id=order.id,
        entry_type=LedgerEntryType.MOCK_CHARGE,
        amount_inr=order.subtotal_inr,
        note="Dummy payment - no gateway",
        created_by_user_id=actor_id,
    )
    db.add(entry)
    return entry


def add_refund_credit(
    db: Session,
    order: Order,
    actor_id: str,
    note: str,
) -> PaymentLedger:
    order.payment_status = PaymentStatus.REFUNDED
    entry = PaymentLedger(
        order_id=order.id,
        entry_type=LedgerEntryType.REFUND_CREDIT,
        amount_inr=order.subtotal_inr,
        note=note,
        created_by_user_id=actor_id,
    )
    db.add(entry)
    return entry


def get_order_payment_details(db: Session, order: Order) -> dict:
    entries = list(
        db.scalars(
            select(PaymentLedger)
            .where(PaymentLedger.order_id == order.id)
            .order_by(PaymentLedger.created_at.asc(), PaymentLedger.id.asc())
        ).all()
    )
    return {
        "order_id": order.id,
        "payment_status": order.payment_status,
        "subtotal_inr": order.subtotal_inr,
        "return_status": order.return_status,
        "return_reason": order.return_reason,
        "return_admin_note": order.return_admin_note,
        "ledger_entries": entries,
    }


def request_order_return(
    db: Session,
    customer: User,
    order: Order,
    payload: ReturnRequestCreate,
) -> Order:
    if order.customer_id != customer.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot request a return for this order",
        )
    if order.status != OrderStatus.DELIVERED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only delivered orders can be returned",
        )
    if order.return_status != ReturnStatus.NONE:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A return has already been submitted for this order",
        )

    # Use a conditional update so simultaneous requests cannot both succeed.
    claimed = db.execute(
        update(Order)
        .where(
            Order.id == order.id,
            Order.status == OrderStatus.DELIVERED,
            Order.return_status == ReturnStatus.NONE,
        )
        .values(return_status=ReturnStatus.REQUESTED, return_reason=payload.reason)
    )
    if claimed.rowcount != 1:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A return has already been submitted for this order",
        )
    order.return_status = ReturnStatus.REQUESTED
    order.return_reason = payload.reason
    add_order_reminder(
        db,
        order_id=order.id,
        restaurant_id=order.restaurant_id,
        message=f"Return requested for order {order.id}: {payload.reason[:120]}",
    )
    try:
        db.commit()
        return db.scalar(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.id == order.id)
        )
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Return request could not be submitted",
        ) from exc


def list_owner_returns(
    db: Session,
    owner: User,
    page: int,
    limit: int,
) -> tuple[list[Order], int]:
    restaurant = get_owner_restaurant(db, owner)
    filters = [
        Order.restaurant_id == restaurant.id,
        Order.return_status != ReturnStatus.NONE,
    ]
    total = db.scalar(select(func.count()).select_from(Order).where(*filters)) or 0
    orders = db.scalars(
        select(Order)
        .options(selectinload(Order.items))
        .where(*filters)
        .order_by(Order.updated_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    return list(orders), total


def decide_owner_return(
    db: Session,
    owner: User,
    order: Order,
    payload: ReturnDecisionUpdate,
) -> Order:
    restaurant = get_owner_restaurant(db, owner)
    if order.restaurant_id != restaurant.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not own this order",
        )
    if order.return_status != ReturnStatus.REQUESTED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Order does not have a pending return request",
        )

    # Claim the pending request atomically to prevent duplicate owner decisions.
    decided = db.execute(
        update(Order)
        .where(
            Order.id == order.id,
            Order.return_status == ReturnStatus.REQUESTED,
        )
        .values(
            return_status=payload.status,
            return_admin_note=payload.admin_note,
            **(
                {"payment_status": PaymentStatus.REFUND_PENDING}
                if payload.status == ReturnStatus.APPROVED
                else {}
            ),
        )
    )
    if decided.rowcount != 1:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Order does not have a pending return request",
        )
    order.return_status = payload.status
    order.return_admin_note = payload.admin_note
    if payload.status == ReturnStatus.APPROVED:
        order.payment_status = PaymentStatus.REFUND_PENDING
        reminder_msg = f"Return approved; refund pending for order {order.id}"
    else:
        reminder_msg = f"Return rejected for order {order.id}"

    add_order_reminder(
        db,
        order_id=order.id,
        restaurant_id=order.restaurant_id,
        message=reminder_msg,
    )
    try:
        db.commit()
        return db.scalar(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.id == order.id)
        )
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Return decision could not be saved",
        ) from exc
