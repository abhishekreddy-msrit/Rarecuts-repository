"""Smoke tests for foundational API endpoints."""

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health_returns_ok() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_order_tracking_returns_milestone_timeline() -> None:
    order_id = "shopify-order-98765"

    response = client.get(f"/api/v1/shopify-logic/order-tracking/{order_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["order_id"] == order_id
    assert body["current_status"] == "Shipped"
    assert [m["label"] for m in body["milestones"]] == [
        "Item Received",
        "Processing",
        "Shipped",
    ]
    assert all(m["completed"] for m in body["milestones"])
