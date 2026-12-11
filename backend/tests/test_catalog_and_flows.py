from decimal import Decimal

from app.models.enums import LedgerEntryType, PaymentStatus, ReturnStatus


def _deliver_order(client, auth_headers) -> str:
    order_id = client.post(
        "/orders",
        json={
            "restaurant_id": "R001",
            "items": [{"menu_item_id": "M001", "quantity": 1}],
            "delivery_address_text": "Hostel B, Room 204",
        },
        headers=auth_headers["customer"],
    ).json()["id"]
    for status in ("ACCEPTED", "PREPARING", "READY"):
        assert (
            client.patch(
                f"/owner/orders/{order_id}/status",
                json={"status": status},
                headers=auth_headers["owner"],
            ).status_code
            == 200
        )
    assert (
        client.patch(
            f"/owner/orders/{order_id}/status",
            json={"status": "ASSIGNED", "delivery_partner_id": "delivery-1"},
            headers=auth_headers["owner"],
        ).status_code
        == 200
    )
    for status in ("OUT_FOR_DELIVERY", "DELIVERED"):
        assert (
            client.patch(
                f"/delivery/orders/{order_id}/status",
                json={"status": status},
                headers=auth_headers["delivery"],
            ).status_code
            == 200
        )
    return order_id


def test_restaurants_and_menu_visibility_and_owner_crud(client, auth_headers):
    partners = client.get("/owner/delivery-partners", headers=auth_headers["owner"])
    assert partners.status_code == 200
    assert partners.json() == [{"id": "delivery-1", "full_name": "Test Delivery"}]

    forbidden_partners = client.get("/owner/delivery-partners", headers=auth_headers["customer"])
    assert forbidden_partners.status_code == 403

    restaurants = client.get("/restaurants?page=1&limit=10")
    assert restaurants.status_code == 200
    assert restaurants.json()["total"] == 2

    dosa = client.get("/restaurants/R001")
    assert dosa.status_code == 200
    assert dosa.json()["name"] == "Dosa District"

    public_menu = client.get("/restaurants/R001/menu")
    assert public_menu.status_code == 200
    assert [item["id"] for item in public_menu.json()["items"]] == ["M001"]

    hidden_item = client.get("/menu/M005")
    assert hidden_item.status_code == 404

    owner_menu = client.get("/owner/menu", headers=auth_headers["owner"])
    assert owner_menu.status_code == 200
    assert owner_menu.json()["total"] == 2

    created = client.post(
        "/owner/menu",
        json={
            "name": "Ghee Roast Dosa",
            "description": "Rich crispy dosa",
            "price_inr": "180.00",
        },
        headers=auth_headers["owner"],
    )
    assert created.status_code == 201
    new_id = created.json()["id"]

    updated = client.put(
        f"/owner/menu/{new_id}",
        json={"price_inr": "195.00", "name": "Special Ghee Roast"},
        headers=auth_headers["owner"],
    )
    assert updated.status_code == 200
    assert Decimal(updated.json()["price_inr"]) == Decimal("195.00")

    toggled_off = client.patch(
        f"/owner/menu/{new_id}/availability",
        json={"is_available": False},
        headers=auth_headers["owner"],
    )
    assert toggled_off.status_code == 200
    assert toggled_off.json()["is_available"] is False
    assert client.get(f"/menu/{new_id}").status_code == 404

    toggled_on = client.patch(
        f"/owner/menu/{new_id}/availability",
        json={"is_available": True},
        headers=auth_headers["owner"],
    )
    assert toggled_on.status_code == 200
    assert toggled_on.json()["is_available"] is True
    assert client.get(f"/menu/{new_id}").status_code == 200

    forbidden = client.put(
        f"/owner/menu/{new_id}",
        json={"price_inr": "10.00"},
        headers=auth_headers["other_owner"],
    )
    assert forbidden.status_code == 403


def test_dashboards_reviews_and_returns_flow(client, auth_headers):
    order_id = _deliver_order(client, auth_headers)

    owner_dash = client.get("/owner/dashboard", headers=auth_headers["owner"])
    assert owner_dash.status_code == 200
    assert owner_dash.json()["delivered_orders"] == 1
    assert Decimal(owner_dash.json()["total_revenue_inr"]) == Decimal("150.00")

    delivery_dash = client.get("/delivery/dashboard", headers=auth_headers["delivery"])
    assert delivery_dash.status_code == 200
    assert delivery_dash.json()["delivered_count"] == 1

    review = client.post(
        f"/orders/{order_id}/review",
        json={"rating": 5, "comment": "Hot and crispy!"},
        headers=auth_headers["customer"],
    )
    assert review.status_code == 201
    assert review.json()["rating"] == 5

    duplicate_review = client.post(
        f"/orders/{order_id}/review",
        json={"rating": 4, "comment": "Again"},
        headers=auth_headers["customer"],
    )
    assert duplicate_review.status_code == 409

    restaurant_reviews = client.get("/restaurants/R001/reviews")
    assert restaurant_reviews.status_code == 200
    assert restaurant_reviews.json()["total"] == 1

    ret_req = client.post(
        f"/orders/{order_id}/return-request",
        json={"reason": "Wrong chutney packed"},
        headers=auth_headers["customer"],
    )
    assert ret_req.status_code == 200
    assert ret_req.json()["return_status"] == ReturnStatus.REQUESTED.value
    assert ret_req.json()["payment_status"] == PaymentStatus.MOCK_PAID.value

    returns_list = client.get("/owner/returns", headers=auth_headers["owner"])
    assert returns_list.status_code == 200
    assert returns_list.json()["total"] == 1

    approved = client.post(
        f"/restaurant/orders/{order_id}/return-decision",
        json={"decision": "approve", "admin_note": "Approved mock refund"},
        headers=auth_headers["owner"],
    )
    assert approved.status_code == 200
    assert approved.json()["return_status"] == ReturnStatus.APPROVED.value
    assert approved.json()["payment_status"] == PaymentStatus.REFUND_PENDING.value

    duplicate_decision = client.post(
        f"/restaurant/orders/{order_id}/return-decision",
        json={"decision": "reject"},
        headers=auth_headers["owner"],
    )
    assert duplicate_decision.status_code == 409

    payment = client.get(f"/orders/{order_id}/payment", headers=auth_headers["customer"])
    assert payment.status_code == 200
    assert [e["entry_type"] for e in payment.json()["ledger_entries"]] == [
        LedgerEntryType.MOCK_CHARGE.value,
    ]
