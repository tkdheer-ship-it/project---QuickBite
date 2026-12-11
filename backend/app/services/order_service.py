from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.models.enums import (
    OrderStatus,
    PaymentStatus,
    ReturnStatus,
    UserRole,
)
from app.models.menu_item import MenuItem
from app.models.order import Order, OrderItem
from app.models.restaurant import Restaurant
from app.models.review import Review
from app.models.user import User
from app.schemas.order import OrderCreate, OrderStatusUpdate
from app.schemas.review import ReviewCreate
from app.services.menu_service import get_owner_restaurant
from app.services.payment_service import add_mock_charge, add_refund_credit
from app.services.reminder_service import add_order_reminder, list_recent_reminders

ALLOWED_TRANSITIONS = {
    (OrderStatus.PLACED, OrderStatus.ACCEPTED): UserRole.OWNER,
    (OrderStatus.PLACED, OrderStatus.CANCELLED): UserRole.CUSTOMER,
    (OrderStatus.ACCEPTED, OrderStatus.PREPARING): UserRole.OWNER,
    (OrderStatus.ACCEPTED, OrderStatus.CANCELLED): UserRole.OWNER,
    (OrderStatus.PREPARING, OrderStatus.READY): UserRole.OWNER,
    (OrderStatus.PREPARING, OrderStatus.CANCELLED): UserRole.OWNER,
    (OrderStatus.READY, OrderStatus.ASSIGNED): UserRole.OWNER,
    (OrderStatus.READY, OrderStatus.CANCELLED): UserRole.OWNER,
    (OrderStatus.ASSIGNED, OrderStatus.OUT_FOR_DELIVERY): UserRole.DELIVERY,
    (OrderStatus.ASSIGNED, OrderStatus.CANCELLED): UserRole.OWNER,
    (OrderStatus.OUT_FOR_DELIVERY, OrderStatus.DELIVERED): UserRole.DELIVERY,
}

ACTIVE_ORDER_STATUSES = (
    OrderStatus.PLACED,
    OrderStatus.ACCEPTED,
    OrderStatus.PREPARING,
    OrderStatus.READY,
    OrderStatus.ASSIGNED,
    OrderStatus.OUT_FOR_DELIVERY,
)


def _order_query():
    return select(Order).options(selectinload(Order.items))


def create_order(db: Session, customer: User, payload: OrderCreate) -> Order:
    restaurant = db.get(Restaurant, payload.restaurant_id)
    if restaurant is None or not restaurant.is_active:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    requested_ids = [item.menu_item_id for item in payload.items]
    menu_items = db.scalars(
        select(MenuItem)
        .where(
            MenuItem.restaurant_id == payload.restaurant_id,
            MenuItem.id.in_(requested_ids),
        )
        .with_for_update()
    ).all()
    menu_by_id = {item.id: item for item in menu_items}
    if len(menu_by_id) != len(requested_ids):
        raise HTTPException(
            status_code=400,
            detail="One or more menu items do not belong to this restaurant",
        )
    if any(not menu_by_id[item_id].is_available for item_id in requested_ids):
        raise HTTPException(
            status_code=400,
            detail="One or more menu items are unavailable",
        )

    subtotal = sum(
        (
            menu_by_id[line.menu_item_id].price_inr * line.quantity
            for line in payload.items
        ),
        Decimal("0.00"),
    )
    order = Order(
        customer_id=customer.id,
        restaurant_id=payload.restaurant_id,
        status=OrderStatus.PLACED,
        delivery_address_text=payload.delivery_address_text,
        notes=payload.notes,
        subtotal_inr=subtotal,
        payment_status=PaymentStatus.MOCK_PAID,
        return_status=ReturnStatus.NONE,
        items=[
            OrderItem(
                menu_item_id=menu_by_id[line.menu_item_id].id,
                item_name_snapshot=menu_by_id[line.menu_item_id].name,
                unit_price_snapshot=menu_by_id[line.menu_item_id].price_inr,
                quantity=line.quantity,
            )
            for line in payload.items
        ],
    )

    try:
        db.add(order)
        db.flush()
        add_mock_charge(db, order, customer.id)
        add_order_reminder(
            db,
            order_id=order.id,
            restaurant_id=order.restaurant_id,
            message=f"New order {order.id} placed (Rs. {subtotal})",
        )
        db.commit()
        return db.scalar(_order_query().where(Order.id == order.id))
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Order could not be created due to a data conflict",
        ) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Order could not be created",
        ) from exc


def list_orders(
    db: Session,
    user: User,
    page: int,
    limit: int,
) -> tuple[list[Order], int]:
    statement = _order_query()
    if user.role == UserRole.CUSTOMER:
        statement = statement.where(Order.customer_id == user.id)
        count_statement = select(func.count()).select_from(Order).where(
            Order.customer_id == user.id
        )
    elif user.role == UserRole.OWNER:
        owned_restaurants = select(Restaurant.id).where(
            Restaurant.owner_user_id == user.id
        )
        statement = statement.where(Order.restaurant_id.in_(owned_restaurants))
        count_statement = select(func.count()).select_from(Order).where(
            Order.restaurant_id.in_(owned_restaurants)
        )
    else:
        statement = statement.where(Order.delivery_partner_id == user.id)
        count_statement = select(func.count()).select_from(Order).where(
            Order.delivery_partner_id == user.id
        )

    total = db.scalar(count_statement) or 0
    orders = db.scalars(
        statement.order_by(Order.placed_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    return list(orders), total


def get_visible_order(db: Session, user: User, order_id: str) -> Order:
    order = db.scalar(_order_query().where(Order.id == order_id))
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    is_allowed = False
    if user.role == UserRole.CUSTOMER:
        is_allowed = order.customer_id == user.id
    elif user.role == UserRole.DELIVERY:
        is_allowed = order.delivery_partner_id == user.id
    elif user.role == UserRole.OWNER:
        restaurant = db.get(Restaurant, order.restaurant_id)
        is_allowed = restaurant is not None and restaurant.owner_user_id == user.id

    if not is_allowed:
        raise HTTPException(status_code=403, detail="You cannot access this order")
    return order


def transition_order(
    db: Session,
    order: Order,
    actor: User,
    update: OrderStatusUpdate,
) -> Order:
    required_role = ALLOWED_TRANSITIONS.get((order.status, update.status))
    if required_role is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Order cannot transition from {order.status.value} to {update.status.value}",
        )
    if actor.role != required_role:
        raise HTTPException(
            status_code=403,
            detail="Your role cannot perform this order transition",
        )

    if actor.role == UserRole.CUSTOMER and order.customer_id != actor.id:
        raise HTTPException(status_code=403, detail="You cannot modify this order")
    if actor.role == UserRole.OWNER:
        restaurant = db.get(Restaurant, order.restaurant_id)
        if restaurant is None or restaurant.owner_user_id != actor.id:
            raise HTTPException(status_code=403, detail="You do not own this order")
    if actor.role == UserRole.DELIVERY and order.delivery_partner_id != actor.id:
        raise HTTPException(
            status_code=403,
            detail="This order is not assigned to you",
        )

    if update.status == OrderStatus.ASSIGNED:
        if not update.delivery_partner_id:
            raise HTTPException(
                status_code=400,
                detail="A delivery partner is required to assign this order",
            )
        partner = db.scalar(
            select(User).where(
                User.id == update.delivery_partner_id,
                User.role == UserRole.DELIVERY,
            )
        )
        if partner is None:
            raise HTTPException(
                status_code=400,
                detail="The selected delivery partner does not exist",
            )
        order.delivery_partner_id = partner.id
    elif update.delivery_partner_id is not None:
        raise HTTPException(
            status_code=400,
            detail="A delivery partner can only be set when assigning an order",
        )

    order.status = update.status
    if update.status == OrderStatus.CANCELLED:
        if order.payment_status == PaymentStatus.MOCK_PAID:
            add_refund_credit(
                db,
                order,
                actor_id=actor.id,
                note=f"Mock refund issued on cancellation by {actor.role.value.lower()}",
            )
        add_order_reminder(
            db,
            order_id=order.id,
            restaurant_id=order.restaurant_id,
            message=f"Order {order.id} cancelled by {actor.role.value.lower()}",
        )

    try:
        db.commit()
        return db.scalar(_order_query().where(Order.id == order.id))
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Order status could not be updated",
        ) from exc


def create_review(
    db: Session,
    customer: User,
    order: Order,
    payload: ReviewCreate,
) -> Review:
    if order.customer_id != customer.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only review your own orders",
        )
    if order.status != OrderStatus.DELIVERED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only delivered orders can be reviewed",
        )
    existing = db.scalar(select(Review).where(Review.order_id == order.id))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This order has already been reviewed",
        )

    review = Review(
        order_id=order.id,
        customer_id=customer.id,
        rating=payload.rating,
        comment=payload.comment,
    )
    try:
        db.add(review)
        db.commit()
        db.refresh(review)
        return review
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This order has already been reviewed",
        ) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Review could not be saved",
        ) from exc


def list_restaurant_reviews(
    db: Session,
    restaurant_id: str,
    page: int,
    limit: int,
) -> tuple[list[Review], int]:
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None or not restaurant.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Restaurant not found",
        )

    total = (
        db.scalar(
            select(func.count())
            .select_from(Review)
            .join(Order, Review.order_id == Order.id)
            .where(Order.restaurant_id == restaurant_id)
        )
        or 0
    )
    reviews = db.scalars(
        select(Review)
        .join(Order, Review.order_id == Order.id)
        .where(Order.restaurant_id == restaurant_id)
        .order_by(Review.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    return list(reviews), total


def get_owner_dashboard(db: Session, owner: User) -> dict:
    restaurant = get_owner_restaurant(db, owner)
    rid = restaurant.id

    total_orders = (
        db.scalar(
            select(func.count()).select_from(Order).where(Order.restaurant_id == rid)
        )
        or 0
    )
    active_orders = (
        db.scalar(
            select(func.count())
            .select_from(Order)
            .where(
                Order.restaurant_id == rid,
                Order.status.in_(ACTIVE_ORDER_STATUSES),
            )
        )
        or 0
    )
    delivered_orders = (
        db.scalar(
            select(func.count())
            .select_from(Order)
            .where(
                Order.restaurant_id == rid,
                Order.status == OrderStatus.DELIVERED,
            )
        )
        or 0
    )
    cancelled_orders = (
        db.scalar(
            select(func.count())
            .select_from(Order)
            .where(
                Order.restaurant_id == rid,
                Order.status == OrderStatus.CANCELLED,
            )
        )
        or 0
    )
    pending_returns = (
        db.scalar(
            select(func.count())
            .select_from(Order)
            .where(
                Order.restaurant_id == rid,
                Order.return_status == ReturnStatus.REQUESTED,
            )
        )
        or 0
    )
    total_revenue = db.scalar(
        select(func.coalesce(func.sum(Order.subtotal_inr), Decimal("0.00"))).where(
            Order.restaurant_id == rid,
            Order.status != OrderStatus.CANCELLED,
            Order.payment_status == PaymentStatus.MOCK_PAID,
        )
    ) or Decimal("0.00")
    total_menu_items = (
        db.scalar(
            select(func.count())
            .select_from(MenuItem)
            .where(MenuItem.restaurant_id == rid)
        )
        or 0
    )
    available_menu_items = (
        db.scalar(
            select(func.count())
            .select_from(MenuItem)
            .where(
                MenuItem.restaurant_id == rid,
                MenuItem.is_available.is_(True),
            )
        )
        or 0
    )
    recent_reminders = list_recent_reminders(db, rid, limit=10)

    return {
        "restaurant": restaurant,
        "total_orders": total_orders,
        "active_orders": active_orders,
        "delivered_orders": delivered_orders,
        "cancelled_orders": cancelled_orders,
        "pending_returns": pending_returns,
        "total_revenue_inr": total_revenue,
        "available_menu_items": available_menu_items,
        "total_menu_items": total_menu_items,
        "recent_reminders": recent_reminders,
    }


def get_delivery_dashboard(db: Session, partner: User) -> dict:
    assigned_count = (
        db.scalar(
            select(func.count())
            .select_from(Order)
            .where(
                Order.delivery_partner_id == partner.id,
                Order.status == OrderStatus.ASSIGNED,
            )
        )
        or 0
    )
    out_for_delivery_count = (
        db.scalar(
            select(func.count())
            .select_from(Order)
            .where(
                Order.delivery_partner_id == partner.id,
                Order.status == OrderStatus.OUT_FOR_DELIVERY,
            )
        )
        or 0
    )
    delivered_count = (
        db.scalar(
            select(func.count())
            .select_from(Order)
            .where(
                Order.delivery_partner_id == partner.id,
                Order.status == OrderStatus.DELIVERED,
            )
        )
        or 0
    )
    active_orders = list(
        db.scalars(
            _order_query()
            .where(
                Order.delivery_partner_id == partner.id,
                Order.status.in_(
                    (OrderStatus.ASSIGNED, OrderStatus.OUT_FOR_DELIVERY)
                ),
            )
            .order_by(Order.placed_at.desc())
        ).all()
    )
    return {
        "assigned_count": assigned_count,
        "out_for_delivery_count": out_for_delivery_count,
        "delivered_count": delivered_count,
        "active_orders": active_orders,
    }
