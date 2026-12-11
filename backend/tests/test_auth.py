from sqlalchemy import select

from app.models.user import User


def test_register_creates_customer_with_hashed_password(client):
    response = client.post(
        "/auth/register",
        json={
            "email": "new-customer@example.com",
            "password": "secure-pass-123",
            "full_name": "New Customer",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["user"]["role"] == "CUSTOMER"
    assert body["token_type"] == "bearer"
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]

    db_override = client.app.dependency_overrides
    session_generator = next(iter(db_override.values()))()
    session = next(session_generator)
    user = session.scalar(
        select(User).where(User.email == "new-customer@example.com")
    )
    assert user is not None
    assert user.password_hash != "secure-pass-123"
    session_generator.close()


def test_register_does_not_accept_privileged_role(client):
    response = client.post(
        "/auth/register",
        json={
            "email": "owner-attempt@example.com",
            "password": "secure-pass-123",
            "full_name": "Owner Attempt",
            "role": "OWNER",
        },
    )
    assert response.status_code == 422


def test_login_and_me_require_valid_credentials(client):
    bad_login = client.post(
        "/auth/login",
        json={"email": "customer@example.com", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    login = client.post(
        "/auth/login",
        json={
            "email": "CUSTOMER@example.com",
            "password": "customer-pass-1",
        },
    )
    assert login.status_code == 200
    me = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "customer@example.com"
