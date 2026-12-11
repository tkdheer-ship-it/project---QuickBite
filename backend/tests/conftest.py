from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.db.session import Base
from app.main import app
from app.models.enums import UserRole
from app.models.menu_item import MenuItem
from app.models.restaurant import Restaurant
from app.models.user import User
from app.core.security import hash_password


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "local-test-secret-that-is-long-enough-123")
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_session = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    def override_get_db():
        with test_session() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with test_session() as session:
        customer = User(
            id="customer-1",
            email="customer@example.com",
            password_hash=hash_password("customer-pass-1"),
            full_name="Test Customer",
            role=UserRole.CUSTOMER,
        )
        owner = User(
            id="owner-1",
            email="owner@example.com",
            password_hash=hash_password("owner-pass-1"),
            full_name="Test Owner",
            role=UserRole.OWNER,
        )
        other_owner = User(
            id="owner-2",
            email="other-owner@example.com",
            password_hash=hash_password("owner-pass-2"),
            full_name="Other Owner",
            role=UserRole.OWNER,
        )
        delivery = User(
            id="delivery-1",
            email="delivery@example.com",
            password_hash=hash_password("delivery-pass-1"),
            full_name="Test Delivery",
            role=UserRole.DELIVERY,
        )
        session.add_all([customer, owner, other_owner, delivery])
        session.flush()
        dosa = Restaurant(
            id="R001",
            name="Dosa District",
            description="South Indian favourites.",
            address_text="Campus Market",
            is_active=True,
            owner_user_id=owner.id,
        )
        pizza = Restaurant(
            id="R002",
            name="Pizza Hut",
            description="Freshly baked pizzas.",
            address_text="Main Road",
            is_active=True,
            owner_user_id=other_owner.id,
        )
        session.add_all([dosa, pizza])
        session.flush()
        owner.restaurant_id = dosa.id
        other_owner.restaurant_id = pizza.id
        session.add_all(
            [
                MenuItem(
                    id="M001",
                    restaurant_id="R001",
                    name="Masala Dosa",
                    description="Crispy dosa",
                    price_inr=Decimal("150.00"),
                    is_available=True,
                ),
                MenuItem(
                    id="M004",
                    restaurant_id="R002",
                    name="Margherita Pizza",
                    description="Tomato and cheese",
                    price_inr=Decimal("249.00"),
                    is_available=True,
                ),
                MenuItem(
                    id="M005",
                    restaurant_id="R001",
                    name="Unavailable Special",
                    description="Not orderable",
                    price_inr=Decimal("80.00"),
                    is_available=False,
                ),
            ]
        )
        session.commit()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def auth_headers(client):
    headers = {}
    for role, email, password in [
        ("customer", "customer@example.com", "customer-pass-1"),
        ("owner", "owner@example.com", "owner-pass-1"),
        ("other_owner", "other-owner@example.com", "owner-pass-2"),
        ("delivery", "delivery@example.com", "delivery-pass-1"),
    ]:
        response = client.post(
            "/auth/login",
            json={"email": email, "password": password},
        )
        assert response.status_code == 200
        headers[role] = {
            "Authorization": f"Bearer {response.json()['access_token']}"
        }
    return headers
