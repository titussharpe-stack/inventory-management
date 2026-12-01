"""
Tests for task and purchase order endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def reset_state():
    """Restore in-memory tasks and purchase orders after each test."""
    tasks_before = list(main.tasks)
    pos_before = list(main.purchase_orders)
    yield
    main.tasks[:] = tasks_before
    main.purchase_orders[:] = pos_before


def make_po(backlog_item_id, **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Supply",
        "quantity": 100,
        "unit_cost": 12.5,
        "expected_delivery_date": "2025-12-15",
        "notes": "rush",
    }
    payload.update(overrides)
    return payload


class TestTasks:
    def test_get_tasks_returns_list(self, client):
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_toggle_delete_task(self, client):
        created = client.post(
            "/api/tasks",
            json={"title": "Check stock", "priority": "high", "dueDate": "2025-12-01"},
        )
        assert created.status_code == 201
        task = created.json()
        assert task["title"] == "Check stock"
        assert task["status"] == "pending"
        assert task["id"] >= 1000

        assert task in client.get("/api/tasks").json()

        toggled = client.patch(f"/api/tasks/{task['id']}")
        assert toggled.status_code == 200
        assert toggled.json()["status"] == "completed"
        assert client.patch(f"/api/tasks/{task['id']}").json()["status"] == "pending"

        assert client.delete(f"/api/tasks/{task['id']}").status_code == 200
        assert task["id"] not in [t["id"] for t in client.get("/api/tasks").json()]

    def test_create_task_blank_title_rejected(self, client):
        response = client.post(
            "/api/tasks", json={"title": "   ", "priority": "low", "dueDate": "2025-12-01"}
        )
        assert response.status_code == 400

    def test_unknown_task_returns_404(self, client):
        assert client.patch("/api/tasks/999999").status_code == 404
        assert client.delete("/api/tasks/999999").status_code == 404


class TestPurchaseOrders:
    def test_create_and_fetch_purchase_order(self, client):
        backlog = client.get("/api/backlog").json()
        item = next(b for b in backlog if not b["has_purchase_order"])

        created = client.post("/api/purchase-orders", json=make_po(item["id"]))
        assert created.status_code == 201
        po = created.json()
        assert po["backlog_item_id"] == item["id"]
        assert po["status"] == "Pending"
        assert po["id"].startswith("PO-")

        fetched = client.get(f"/api/purchase-orders/{item['id']}")
        assert fetched.status_code == 200
        assert fetched.json() == po

        updated = client.get("/api/backlog").json()
        assert next(b for b in updated if b["id"] == item["id"])["has_purchase_order"] is True

    def test_duplicate_purchase_order_rejected(self, client):
        item = client.get("/api/backlog").json()[0]
        first = client.post("/api/purchase-orders", json=make_po(item["id"]))
        if first.status_code == 201:
            assert client.post("/api/purchase-orders", json=make_po(item["id"])).status_code == 409

    def test_unknown_backlog_item_returns_404(self, client):
        assert client.post("/api/purchase-orders", json=make_po("nope")).status_code == 404
        assert client.get("/api/purchase-orders/nope").status_code == 404

    def test_invalid_quantity_or_cost_rejected(self, client):
        item = client.get("/api/backlog").json()[0]
        assert client.post("/api/purchase-orders", json=make_po(item["id"], quantity=0)).status_code in (400, 409)
        assert client.post("/api/purchase-orders", json=make_po(item["id"], unit_cost=-1)).status_code in (400, 409)
