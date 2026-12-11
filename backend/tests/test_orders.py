from decimal import Decimal

from sqlalchemy import select

from app.models.enums import LedgerEntryType, OrderStatus, PaymentStatus, ReturnStatus
from app.models.payment import PaymentLedger
from app.models.reminder import AdminReminder


def place_order(client, headers, **overrides):
    payload = {
        "restaurant_id": "R001",
        "items": [{"menu_item_id": "M001", "quantity": 2}],
        "delivery_address_text": "Room 12, North Block",
    }
    payload.update(overrides)
    return client.post("/orders", json=payload, headers=headers["customer"])


def test_order_uses_database_price_and_writes_ledger(client, auth_headers):
    response = place_order(
        client,
        auth_headers,
        subtotal_inr=1,
        items=[{"menu_item_id": "M001", "quantity": 2, "unit_price": 1}],
    )
    assert response.status_code == 422
    assert "details" in response.json()

    response = place_order(client, auth_headers)
    assert response.status_code == 201
    order = response.json()
    assert order["status"] == OrderStatus.PLACED.value
    assert Decimal(order["subtotal_inr"]) == Decimal("300.00")
    assert order["items"][0]["item_name_snapshot"] == "Masala Dosa"
    assert Decimal(order["items"][0]["unit_price_snapshot"]) == Decimal("150.00")
    assert order["payment_status"] == "mock_paid"

    db_override = client.app.dependency_overrides
    session_generator = next(iter(db_override.values()))()
    session = next(session_generator)
    ledger_entry = session.scalar(
        select(PaymentLedger).where(PaymentLedger.order_id == order["id"])
    )
    assert ledger_entry is not None
    assert ledger_entry.entry_type == LedgerEntryType.MOCK_CHARGE
    assert ledger_entry.note == "Dummy payment - no gateway"
    reminder = session.scalar(
        select(AdminReminder).where(AdminReminder.order_id == order["id"])
    )
    assert reminder is not None
    session_generator.close()


def test_order_rejects_unavailable_or_cross_restaurant_items(client, auth_headers):
    unavailable = place_order(
        client,
        auth_headers,
        items=[{"menu_item_id": "M005", "quantity": 1}],
    )
    assert unavailable.status_code == 400
    assert "details" in unavailable.json()

    wrong_restaurant = place_order(
        client,
        auth_headers,
        items=[{"menu_item_id": "M004", "quantity": 1}],
    )
    assert wrong_restaurant.status_code == 400


def test_order_transitions_enforce_role_and_ownership(client, auth_headers):
    response = place_order(client, auth_headers)
    order_id = response.json()["id"]

    wrong_owner = client.patch(
        f"/owner/orders/{order_id}/status",
        json={"status": "ACCEPTED"},
        headers=auth_headers["other_owner"],
    )
    assert wrong_owner.status_code == 403

    owner_cannot_cancel_placed = client.patch(
        f"/owner/orders/{order_id}/status",
        json={"status": "CANCELLED"},
        headers=auth_headers["owner"],
    )
    assert owner_cannot_cancel_placed.status_code == 403

    invalid_transition = client.patch(
        f"/owner/orders/{order_id}/status",
        json={"status": "READY"},
        headers=auth_headers["owner"],
    )
    assert invalid_transition.status_code == 409

    assert client.patch(
        f"/owner/orders/{order_id}/status",
        json={"status": "ACCEPTED"},
        headers=auth_headers["owner"],
    ).status_code == 200
    assert client.patch(
        f"/owner/orders/{order_id}/status",
        json={"status": "PREPARING"},
        headers=auth_headers["owner"],
    ).status_code == 200
    assert client.patch(
        f"/owner/orders/{order_id}/status",
        json={"status": "READY"},
        headers=auth_headers["owner"],
    ).status_code == 200

    missing_partner = client.patch(
        f"/owner/orders/{order_id}/status",
        json={"status": "ASSIGNED"},
        headers=auth_headers["owner"],
    )
    assert missing_partner.status_code == 400

    assigned = client.patch(
        f"/owner/orders/{order_id}/status",
        json={"status": "ASSIGNED", "delivery_partner_id": "delivery-1"},
        headers=auth_headers["owner"],
    )
    assert assigned.status_code == 200
    assert assigned.json()["delivery_partner_id"] == "delivery-1"

    out_for_delivery = client.patch(
        f"/delivery/orders/{order_id}/status",
        json={"status": "OUT_FOR_DELIVERY"},
        headers=auth_headers["delivery"],
    )
    assert out_for_delivery.status_code == 200

    cannot_cancel_out_for_delivery = client.patch(
        f"/owner/orders/{order_id}/status",
        json={"status": "CANCELLED"},
        headers=auth_headers["owner"],
    )
    assert cannot_cancel_out_for_delivery.status_code == 409

    delivered = client.patch(
        f"/delivery/orders/{order_id}/status",
        json={"status": "DELIVERED"},
        headers=auth_headers["delivery"],
    )
    assert delivered.status_code == 200
    assert delivered.json()["status"] == "DELIVERED"


def test_customer_can_update_address_only_while_placed(client, auth_headers):
    order_id = place_order(client, auth_headers).json()["id"]
    updated = client.patch(
        f"/orders/{order_id}/address",
        json={"delivery_address_text": "Updated address, Block C"},
        headers=auth_headers["customer"],
    )
    assert updated.status_code == 200
    assert updated.json()["delivery_address_text"] == "Updated address, Block C"

    assert client.patch(
        f"/owner/orders/{order_id}/status",
        json={"status": "ACCEPTED"},
        headers=auth_headers["owner"],
    ).status_code == 200
    locked = client.patch(
        f"/orders/{order_id}/address",
        json={"delivery_address_text": "Too late"},
        headers=auth_headers["customer"],
    )
    assert locked.status_code == 409

    other_customer = client.post(
        "/auth/register",
        json={"email": "other@example.com", "password": "other-pass-1", "full_name": "Other Customer"},
    )
    other_headers = {"Authorization": f"Bearer {other_customer.json()['access_token']}"}
    forbidden = client.patch(
        f"/orders/{order_id}/address",
        json={"delivery_address_text": "Not yours"},
        headers=other_headers,
    )
    assert forbidden.status_code == 403


def test_customer_can_only_cancel_own_placed_order_and_receives_refund(client, auth_headers):
    response = place_order(client, auth_headers)
    order_id = response.json()["id"]

    cancelled = client.post(
        f"/orders/{order_id}/cancel",
        headers=auth_headers["customer"],
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
    assert cancelled.json()["payment_status"] == PaymentStatus.REFUNDED.value

    payment = client.get(
        f"/orders/{order_id}/payment",
        headers=auth_headers["customer"],
    )
    assert payment.status_code == 200
    entries = payment.json()["ledger_entries"]
    assert [entry["entry_type"] for entry in entries] == [
        LedgerEntryType.MOCK_CHARGE.value,
        LedgerEntryType.REFUND_CREDIT.value,
    ]


def test_owner_can_cancel_accepted_order(client, auth_headers):
    order_id = place_order(client, auth_headers).json()["id"]
    assert (
        client.patch(
            f"/owner/orders/{order_id}/status",
            json={"status": "ACCEPTED"},
            headers=auth_headers["owner"],
        ).status_code
        == 200
    )

    customer_cancel_accepted = client.post(
        f"/orders/{order_id}/cancel",
        headers=auth_headers["customer"],
    )
    assert customer_cancel_accepted.status_code == 403

    owner_cancel = client.patch(
        f"/owner/orders/{order_id}/status",
        json={"status": "CANCELLED"},
        headers=auth_headers["owner"],
    )
    assert owner_cancel.status_code == 200
    assert owner_cancel.json()["status"] == "CANCELLED"
    assert owner_cancel.json()["payment_status"] == PaymentStatus.REFUNDED.value
