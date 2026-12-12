import pytest


ALLOWED_ORIGINS = [
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    "http://127.0.0.1:5501",
    "http://localhost:5501",
]


@pytest.mark.parametrize("origin", ALLOWED_ORIGINS)
def test_development_origins_are_allowed(client, origin):
    response = client.get("/restaurants", headers={"Origin": origin})

    assert response.headers["access-control-allow-origin"] == origin
    assert "access-control-allow-credentials" not in response.headers


def test_unlisted_origin_is_not_allowed(client):
    response = client.get(
        "/restaurants",
        headers={"Origin": "http://evil.example"},
    )

    assert "access-control-allow-origin" not in response.headers


def test_options_preflight_allows_authorized_order_request(client):
    response = client.options(
        "/orders",
        headers={
            "Origin": "http://127.0.0.1:5500",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5500"
    assert "POST" in response.headers["access-control-allow-methods"]
    allowed_headers = response.headers["access-control-allow-headers"].lower()
    assert "authorization" in allowed_headers
    assert "content-type" in allowed_headers


def test_cors_headers_are_added_to_error_responses(client):
    response = client.get(
        "/route-that-does-not-exist",
        headers={"Origin": "http://127.0.0.1:5500"},
    )

    assert response.status_code == 404
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5500"
