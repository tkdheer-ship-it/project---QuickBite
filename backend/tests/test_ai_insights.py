from app.api.routes.ai import ai_limiter


def test_ai_insights_authentication_and_prompt_types(client, auth_headers, monkeypatch):
    from app.services import ai_service

    ai_limiter._requests.clear()
    seen = []
    def fake_gemini(prompt_type, question, context):
        seen.append((prompt_type, question, context))
        return f"Mock {prompt_type} answer"

    monkeypatch.setattr(ai_service, "_ask_gemini", fake_gemini)
    own_order_response = client.post(
        "/orders",
        json={"restaurant_id": "R001", "items": [{"menu_item_id": "M001", "quantity": 2}], "delivery_address_text": "Home"},
        headers=auth_headers["customer"],
    )
    assert own_order_response.status_code == 201, own_order_response.json()
    own_order = own_order_response.json()
    other = client.post(
        "/auth/register",
        json={"email": "ai-other@example.com", "password": "other-pass-2", "full_name": "Other"},
    ).json()
    other_headers = {"Authorization": f"Bearer {other['access_token']}"}
    other_order_response = client.post(
        "/orders",
        json={"restaurant_id": "R001", "items": [{"menu_item_id": "M001", "quantity": 1}], "delivery_address_text": "Elsewhere"},
        headers=other_headers,
    )
    assert other_order_response.status_code == 201, other_order_response.json()

    assert client.post("/ai/orders/insights", json={"prompt_type": "summary"}).status_code == 401
    assert client.post("/ai/orders/insights", json={"prompt_type": "summary"}, headers=auth_headers["owner"]).status_code == 403

    summary = client.post("/ai/orders/insights", json={"prompt_type": "summary"}, headers=auth_headers["customer"])
    insights = client.post("/ai/orders/insights", json={"prompt_type": "insights", "question": "What did I order?"}, headers=auth_headers["customer"])
    assert summary.status_code == insights.status_code == 200
    assert summary.json()["answer"] == "Mock summary answer"
    assert insights.json()["answer"] == "Mock insights answer"
    assert summary.json()["orders_considered"] == 1
    assert seen[0][2][0]["order_id"] == own_order["id"]
    assert seen[0][2][0]["items"] == [{"name": "Masala Dosa", "quantity": 2, "unit_price_inr": "150.00"}]
    assert seen[0][2][0]["total_inr"] == "300.00"
    assert seen[1][:2] == ("insights", "What did I order?")
    other_order_id = other_order_response.json()["id"]
    assert all([order["order_id"] for order in context] == [own_order["id"]] for _, _, context in seen)
    assert all(order["order_id"] != other_order_id for _, _, context in seen for order in context)


def test_ai_insights_rate_limit_is_per_customer(client, auth_headers, monkeypatch):
    from app.services import ai_service

    ai_limiter._requests.clear()
    monkeypatch.setattr(ai_service, "generate_order_insight", lambda db, customer, prompt_type, question: ("OK", 0))
    for _ in range(10):
        response = client.post("/ai/orders/insights", json={"prompt_type": "summary"}, headers=auth_headers["customer"])
        assert response.status_code == 200
    limited = client.post("/ai/orders/insights", json={"prompt_type": "summary"}, headers=auth_headers["customer"])
    assert limited.status_code == 429
    assert limited.headers["retry-after"] == "3600"
    other_customer = client.post(
        "/auth/register",
        json={"email": "rate-other@example.com", "password": "other-pass-3", "full_name": "Other"},
    ).json()
    response = client.post(
        "/ai/orders/insights",
        json={"prompt_type": "summary"},
        headers={"Authorization": f"Bearer {other_customer['access_token']}"},
    )
    assert response.status_code == 200


def test_ai_insights_validation_and_empty_history(client, auth_headers, monkeypatch):
    from app.services import ai_service

    ai_limiter._requests.clear()
    monkeypatch.setattr(ai_service, "_ask_gemini", lambda *args: (_ for _ in ()).throw(AssertionError("Gemini should not be called")))
    assert client.post("/ai/orders/insights", json={"prompt_type": "other"}, headers=auth_headers["customer"]).status_code == 422
    response = client.post("/ai/orders/insights", json={"prompt_type": "summary"}, headers=auth_headers["customer"])
    assert response.status_code == 200
    assert response.json()["orders_considered"] == 0
    assert "no orders" in response.json()["answer"].lower()


def test_ai_provider_missing_key_returns_configuration_error(client, auth_headers, monkeypatch):
    ai_limiter._requests.clear()
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client.post(
        "/orders",
        json={"restaurant_id": "R001", "items": [{"menu_item_id": "M001", "quantity": 1}], "delivery_address_text": "Home"},
        headers=auth_headers["customer"],
    )
    response = client.post("/ai/orders/insights", json={"prompt_type": "summary"}, headers=auth_headers["customer"])
    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["details"]


def test_ai_provider_authentication_failure_is_not_reported_as_unavailable(client, auth_headers, monkeypatch):
    import io
    import json
    from urllib.error import HTTPError
    from app.services import ai_service

    ai_limiter._requests.clear()
    monkeypatch.setenv("GEMINI_API_KEY", "invalid-test-key")
    error = HTTPError("https://generativelanguage.googleapis.com", 401, "Unauthorized", {}, io.BytesIO(json.dumps({"error": {"status": "UNAUTHENTICATED"}}).encode()))
    monkeypatch.setattr(ai_service, "urlopen", lambda *args, **kwargs: (_ for _ in ()).throw(error))
    client.post(
        "/orders",
        json={"restaurant_id": "R001", "items": [{"menu_item_id": "M001", "quantity": 1}], "delivery_address_text": "Home"},
        headers=auth_headers["customer"],
    )
    response = client.post("/ai/orders/insights", json={"prompt_type": "summary"}, headers=auth_headers["customer"])
    assert response.status_code == 502
    assert "rejected its API key" in response.json()["details"]


def test_ai_provider_timeout_has_specific_status(client, auth_headers, monkeypatch):
    from app.services import ai_service

    ai_limiter._requests.clear()
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(ai_service, "urlopen", lambda *args, **kwargs: (_ for _ in ()).throw(TimeoutError("provider timeout")))
    client.post(
        "/orders",
        json={"restaurant_id": "R001", "items": [{"menu_item_id": "M001", "quantity": 1}], "delivery_address_text": "Home"},
        headers=auth_headers["customer"],
    )
    response = client.post("/ai/orders/insights", json={"prompt_type": "summary"}, headers=auth_headers["customer"])
    assert response.status_code == 504
    assert "did not respond in time" in response.json()["details"]
