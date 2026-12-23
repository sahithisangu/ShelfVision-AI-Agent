import pytest
from fastapi.testclient import TestClient

import backend.data as data
from backend.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "DB_PATH", tmp_path / "shelfvision-test.db")
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_seed_inventory(client):
    assert client.get("/health").status_code == 200
    response = client.get("/inventory")
    assert response.status_code == 200
    assert {item["product"] for item in response.json()["items"]} == {
        "Atta", "Rice", "Oil", "Sugar"
    }


def test_inventory_create_update_and_delete(client):
    created = client.post("/inventory", json={
        "product": "Tea", "stock_units": 10,
        "daily_demand_units": 2, "unit": "packs"
    })
    assert created.status_code == 201
    assert created.json()["item"]["product"] == "Tea"

    duplicate = client.post("/inventory", json={
        "product": "Tea", "stock_units": 4,
        "daily_demand_units": 1, "unit": "packs"
    })
    assert duplicate.status_code == 409

    updated = client.put("/inventory/Tea", json={"stock_units": 7})
    assert updated.status_code == 200
    assert updated.json()["item"]["stock_units"] == 7
    null_update = client.put("/inventory/Tea", json={"unit": None})
    assert null_update.status_code == 400
    unchanged = client.get("/inventory").json()["items"]
    tea = next(item for item in unchanged if item["product"] == "Tea")
    assert tea["stock_units"] == 7

    deleted = client.delete("/inventory/Tea")
    assert deleted.status_code == 200
    assert client.put("/inventory/Tea", json={"stock_units": 3}).status_code == 404


def test_restock_order_is_saved_and_requires_approval(client):
    draft = client.post("/restock/draft")
    assert draft.status_code == 201
    order = draft.json()
    assert order["approval_required"] is True
    assert order["status"] == "draft_pending_owner_approval"

    fetched = client.get(f"/orders/{order['order_id']}")
    assert fetched.status_code == 200

    approved = client.post(f"/orders/{order['order_id']}/approve")
    assert approved.status_code == 200
    assert approved.json()["order"]["status"] == "approved_in_demo"
    assert "No purchase order" in approved.json()["message"]


def test_owner_confirmation_does_not_invent_stock(client):
    response = client.post("/voice/confirm", json={"product": "Sugar", "answer": "yes"})
    assert response.status_code == 200
    item = response.json()["updated_item"]
    assert item["stock_units"] == 6
    assert item["confidence"] == "owner-confirmed"
