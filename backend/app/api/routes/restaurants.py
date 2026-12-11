from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.restaurant import RestaurantRead
from app.services.menu_service import get_restaurant, list_restaurants
from app.utils.pagination import Page, PageQuery, page_response

router = APIRouter(prefix="/restaurants", tags=["restaurants"])


@router.get("", response_model=Page[RestaurantRead])
def get_restaurants(
    pagination: PageQuery = Depends(),
    db: Session = Depends(get_db),
):
    restaurants, total = list_restaurants(
        db,
        page=pagination.page,
        limit=pagination.limit,
    )
    return page_response(restaurants, total, pagination.page, pagination.limit)


@router.get("/{restaurant_id}", response_model=RestaurantRead)
def get_restaurant_detail(
    restaurant_id: str,
    db: Session = Depends(get_db),
):
    return get_restaurant(db, restaurant_id)
