"""
Tests for restocking API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Submitted restock orders live in server memory; isolate each test."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


class TestRestockRecommendations:
    """Test suite for the restocking recommendation endpoint."""

    def test_zero_budget_returns_no_lines(self, client):
        """Test that a zero budget recommends nothing."""
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200

        data = response.json()
        assert data["lines"] == []
        assert data["total_cost"] == 0
        assert data["remaining_budget"] == 0

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget is a bad request."""
        response = client.get("/api/restocking/recommendations?budget=-100")
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_recommendation_structure(self, client):
        """Test that recommended lines have the expected fields and types."""
        response = client.get("/api/restocking/recommendations?budget=100000")
        assert response.status_code == 200

        data = response.json()
        assert len(data["lines"]) > 0
        for line in data["lines"]:
            assert isinstance(line["sku"], str)
            assert isinstance(line["category"], str)
            assert isinstance(line["quantity"], int)
            assert isinstance(line["shortfall"], int)
            assert isinstance(line["unit_cost"], (int, float))
            assert isinstance(line["lead_time_days"], int)
            assert line["lead_time_days"] > 0

    def test_total_never_exceeds_budget(self, client):
        """Test that recommendations stay within the budget at every slider step."""
        for budget in range(0, 500001, 25000):
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert abs(data["total_cost"] + data["remaining_budget"] - budget) < 0.01

    def test_line_cost_calculation(self, client):
        """Test that line costs and the total are consistent with quantity and unit cost."""
        data = client.get("/api/restocking/recommendations?budget=100000").json()

        for line in data["lines"]:
            assert abs(line["line_cost"] - line["quantity"] * line["unit_cost"]) < 0.01
        assert abs(data["total_cost"] - sum(l["line_cost"] for l in data["lines"])) < 0.01

    def test_quantity_never_exceeds_shortfall(self, client):
        """Test that no item is ordered beyond its forecasted shortfall."""
        data = client.get("/api/restocking/recommendations?budget=500000").json()

        for line in data["lines"]:
            assert 0 < line["quantity"] <= line["shortfall"]

    def test_items_without_shortfall_are_skipped(self, client):
        """Test that SKUs whose stock covers forecasted demand are never recommended."""
        data = client.get("/api/restocking/recommendations?budget=500000").json()
        skus = {line["sku"] for line in data["lines"]}

        # Decreasing demand and well-stocked items have no shortfall
        assert "MTR-304" not in skus
        assert "PSU-501" not in skus

    def test_increasing_trend_ranked_first(self, client):
        """Test that growing demand is restocked before steady demand with a similar gap."""
        data = client.get("/api/restocking/recommendations?budget=500000").json()
        trends = [line["trend"] for line in data["lines"]]

        # Every increasing-trend line precedes every stable-trend line
        last_increasing = max(i for i, t in enumerate(trends) if t == "increasing")
        first_stable = min(i for i, t in enumerate(trends) if t == "stable")
        assert last_increasing < first_stable

    def test_larger_budget_never_recommends_less(self, client):
        """Test that raising the budget does not reduce total spend."""
        small = client.get("/api/restocking/recommendations?budget=20000").json()
        large = client.get("/api/restocking/recommendations?budget=200000").json()

        assert large["total_cost"] >= small["total_cost"]
        assert len(large["lines"]) >= len(small["lines"])


class TestRestockOrders:
    """Test suite for submitting and listing restocking orders."""

    def test_no_orders_initially(self, client):
        """Test that the list starts empty."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_order(self, client):
        """Test that submitting an order returns the recommended lines and lead time."""
        recommendation = client.get("/api/restocking/recommendations?budget=100000").json()

        response = client.post("/api/restocking/orders", json={"budget": 100000})
        assert response.status_code == 200

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert order["items"] == recommendation["lines"]
        assert abs(order["total_value"] - recommendation["total_cost"]) < 0.01

    def test_order_lead_time_is_longest_line(self, client):
        """Test that the order lead time equals the longest line lead time."""
        order = client.post("/api/restocking/orders", json={"budget": 100000}).json()

        assert order["lead_time_days"] == max(i["lead_time_days"] for i in order["items"])

    def test_expected_delivery_matches_lead_time(self, client):
        """Test that expected delivery is the order date plus the lead time."""
        from datetime import datetime, timedelta

        order = client.post("/api/restocking/orders", json={"budget": 100000}).json()

        order_date = datetime.fromisoformat(order["order_date"])
        expected = datetime.fromisoformat(order["expected_delivery"])
        assert expected - order_date == timedelta(days=order["lead_time_days"])

    def test_submitted_order_is_listed_newest_first(self, client):
        """Test that submitted orders appear in the list, newest first."""
        first = client.post("/api/restocking/orders", json={"budget": 50000}).json()
        second = client.post("/api/restocking/orders", json={"budget": 100000}).json()

        listed = client.get("/api/restocking/orders").json()
        assert [o["id"] for o in listed] == [second["id"], first["id"]]
        assert first["order_number"] != second["order_number"]

    def test_zero_budget_order_rejected(self, client):
        """Test that an order with no budget is a bad request."""
        response = client.post("/api/restocking/orders", json={"budget": 0})
        assert response.status_code == 400
        assert "detail" in response.json()
        assert client.get("/api/restocking/orders").json() == []

    def test_budget_too_low_for_any_item_rejected(self, client):
        """Test that a budget below the cheapest unit cost is a bad request."""
        response = client.post("/api/restocking/orders", json={"budget": 1})
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_missing_budget_is_validation_error(self, client):
        """Test that a request without a budget fails validation."""
        response = client.post("/api/restocking/orders", json={})
        assert response.status_code == 422
