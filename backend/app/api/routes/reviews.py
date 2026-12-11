from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.review import ReviewCreate, ReviewRead
from app.services.order_service import (
    create_review,
    get_visible_order,
    list_restaurant_reviews,
)
from app.utils.pagination import Page, PageQuery, page_response

router = APIRouter(tags=["reviews"])


@router.post(
    "/orders/{order_id}/review",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED,
)
def submit_order_review(
    order_id: str,
    payload: ReviewCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.CUSTOMER)),
):
    order = get_visible_order(db, user, order_id)
    return create_review(db, user, order, payload)


@router.get(
    "/restaurants/{restaurant_id}/reviews",
    response_model=Page[ReviewRead],
)
def get_restaurant_reviews(
    restaurant_id: str,
    pagination: PageQuery = Depends(),
    db: Session = Depends(get_db),
):
    reviews, total = list_restaurant_reviews(
        db,
        restaurant_id,
        page=pagination.page,
        limit=pagination.limit,
    )
    return page_response(reviews, total, pagination.page, pagination.limit)
