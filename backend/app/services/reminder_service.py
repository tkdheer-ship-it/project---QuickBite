from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reminder import AdminReminder


def add_order_reminder(
    db: Session,
    order_id: str,
    restaurant_id: str,
    message: str,
) -> AdminReminder:
    reminder = AdminReminder(
        order_id=order_id,
        restaurant_id=restaurant_id,
        message=message,
    )
    db.add(reminder)
    return reminder


def list_recent_reminders(
    db: Session,
    restaurant_id: str,
    limit: int = 10,
) -> list[AdminReminder]:
    return list(
        db.scalars(
            select(AdminReminder)
            .where(AdminReminder.restaurant_id == restaurant_id)
            .order_by(AdminReminder.created_at.desc())
            .limit(limit)
        ).all()
    )
