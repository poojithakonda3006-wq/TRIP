from datetime import date

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_plan_trip_returns_three_alternatives():
    response = client.post("/api/v1/trips/plan", json={
        "destination": "Kyoto",
        "start_date": "2026-06-01",
        "end_date": "2026-06-03",
        "travelers": 2,
        "budget": "600",
        "currency": "USD",
        "interests": ["culture", "food"],
        "pace": "balanced",
    })
    assert response.status_code == 200
    data = response.json()
    assert len(data["generated_alternatives"]) == 3
    assert all(len(item["days"]) == 3 for item in data["generated_alternatives"])


def test_invalid_date_range_is_rejected():
    response = client.post("/api/v1/trips/plan", json={
        "destination": "Paris",
        "start_date": "2026-06-05",
        "end_date": "2026-06-01",
        "travelers": 1,
        "budget": "800",
        "currency": "EUR",
    })
    assert response.status_code == 422


def test_unknown_destination_does_not_return_fabricated_coordinates():
    response = client.post("/api/v1/trips/plan", json={
        "destination": "Atlantis",
        "start_date": "2026-06-01",
        "end_date": "2026-06-03",
        "travelers": 1,
        "budget": "800",
        "currency": "USD",
    })
    assert response.status_code == 404
    assert "No verified destination catalog" in response.json()["detail"]


def test_budget_must_be_finite():
    response = client.post("/api/v1/trips/plan", json={
        "destination": "Kyoto",
        "start_date": "2026-06-01",
        "end_date": "2026-06-03",
        "travelers": 1,
        "budget": "NaN",
        "currency": "USD",
    })
    assert response.status_code == 422


def test_save_expense_and_restaurant_discovery():
    saved = client.post("/api/v1/trips/save", json={
        "request": {
            "destination": "Kyoto",
            "start_date": "2026-06-01",
            "end_date": "2026-06-03",
            "travelers": 2,
            "budget": "600",
            "currency": "USD",
            "interests": ["culture", "food"],
            "pace": "balanced",
        },
        "alternative": {
            "id": "balanced-test",
            "name": "Balanced",
            "description": "Test",
            "total_estimated_cost": "200.00",
            "per_person_cost": "100.00",
            "budget_remaining": "400.00",
            "budget_utilization": 33.3,
            "over_budget": False,
            "feasibility_score": 85,
            "tradeoffs": [],
            "days": [],
        },
    })
    assert saved.status_code == 200
    trip_id = saved.json()["trip_id"]

    expense = client.post(f"/api/v1/trips/{trip_id}/expenses", json={
        "category": "Food",
        "amount": "12.50",
        "currency": "USD",
        "description": "Lunch",
    })
    assert expense.status_code == 200
    assert expense.json()["amount"] == "12.50"

    restaurants = client.get("/api/v1/restaurants", params={"destination": "Kyoto"})
    assert restaurants.status_code == 200
    assert len(restaurants.json()) >= 1


def test_itinerary_has_route_and_time_feasibility_fields():
    response = client.post("/api/v1/trips/plan", json={
        "destination": "Kyoto",
        "start_date": "2026-06-01",
        "end_date": "2026-06-01",
        "travelers": 1,
        "budget": "100",
        "currency": "USD",
        "pace": "packed",
    })
    assert response.status_code == 200
    day = response.json()["generated_alternatives"][0]["days"][0]
    assert isinstance(day["travel_distance_km"], float)
    assert len(day["estimated_end_time"]) == 5
    assert day["estimated_end_time"] <= "18:00"


def test_modify_saved_trip_recalculates_budget():
    saved = client.post("/api/v1/trips/save", json={
        "request": {
            "destination": "Kyoto",
            "start_date": "2026-06-01",
            "end_date": "2026-06-02",
            "travelers": 2,
            "budget": "500",
            "currency": "USD",
        },
        "alternative": {
            "id": "balanced-test",
            "name": "Balanced",
            "description": "Test",
            "total_estimated_cost": "200.00",
            "per_person_cost": "100.00",
            "budget_remaining": "300.00",
            "budget_utilization": 40.0,
            "over_budget": False,
            "feasibility_score": 85,
            "tradeoffs": [],
            "days": [{
                "day": 1,
                "date": "2026-06-01",
                "title": "Day 1",
                "items": [{
                    "time": "09:00",
                    "place": {
                        "id": "kyoto-1",
                        "name": "Fushimi Inari Shrine",
                        "category": "Culture",
                        "description": "Test place",
                        "latitude": 34.9671,
                        "longitude": 135.7727,
                        "estimated_cost": "0",
                        "duration_minutes": 120,
                        "hidden_gem": False,
                        "source": "Curated travel catalog",
                    },
                }],
                "estimated_cost": "0.00",
                "travel_distance_km": 0.0,
                "estimated_end_time": "11:00",
            }],
        },
    })
    trip_id = saved.json()["trip_id"]
    modified = client.post(f"/api/v1/trips/{trip_id}/modify", json={
        "alternative_id": "balanced-test",
        "day": 1,
        "place_id": "kyoto-1",
        "remove": True,
    })
    assert modified.status_code == 200
    assert modified.json()["alternative"]["days"][0]["items"] == []
    assert modified.json()["alternative"]["over_budget"] is False
