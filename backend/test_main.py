import atexit
import os
from pathlib import Path
import tempfile
from datetime import date

from fastapi.testclient import TestClient

_test_database = tempfile.NamedTemporaryFile(prefix="trip-tests-", suffix=".sqlite3", delete=False)
_test_database_path = Path(_test_database.name)
_test_database.close()
os.environ["TRIP_DATABASE_URL"] = f"sqlite:///{_test_database_path.as_posix()}"


def _remove_test_database():
    for path in (
        _test_database_path,
        Path(f"{_test_database_path}-wal"),
        Path(f"{_test_database_path}-shm"),
    ):
        try:
            path.unlink()
        except FileNotFoundError:
            pass


atexit.register(_remove_test_database)

import main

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


def test_unknown_destination_does_not_return_fabricated_coordinates(monkeypatch):
    monkeypatch.setattr(
        main.open_street_map_provider,
        "discover",
        lambda destination: {"places": [], "restaurants": []},
    )
    response = client.post("/api/v1/trips/plan", json={
        "destination": "Atlantis",
        "start_date": "2026-06-01",
        "end_date": "2026-06-03",
        "travelers": 1,
        "budget": "800",
        "currency": "USD",
    })
    assert response.status_code == 404
    assert "No mapped attractions were found" in response.json()["detail"]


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


def test_hyderabad_catalog_contains_curated_places_with_coordinates():
    response = client.get("/api/v1/places", params={"destination": "Hyderabad"})
    assert response.status_code == 200
    places = response.json()
    assert len(places) >= 15
    assert len({place["id"] for place in places}) == len(places)
    assert {"Charminar", "Golconda Fort", "Qutb Shahi Tombs"} <= {
        place["name"] for place in places
    }
    by_name = {place["name"]: place for place in places}
    assert "Telangana Tourism" in by_name["Charminar"]["source"]
    assert "approximate map pin" in by_name["Salar Jung Museum"]["source"]
    assert all(17.2 <= place["latitude"] <= 17.6 for place in places)
    assert all(78.2 <= place["longitude"] <= 78.7 for place in places)
    assert all(place["cost_note"] for place in places)
    assert all(place["estimated_cost"] == "0" for place in places)


def test_hyderabad_plan_requires_inr_and_discloses_estimate_limits():
    request = {
        "destination": "Hyderabad",
        "start_date": "2026-06-01",
        "end_date": "2026-06-03",
        "travelers": 2,
        "budget": "15000",
        "interests": ["culture", "food"],
        "pace": "balanced",
    }
    usd_response = client.post(
        "/api/v1/trips/plan",
        json={**request, "currency": "USD"},
    )
    assert usd_response.status_code == 422

    inr_response = client.post(
        "/api/v1/trips/plan",
        json={**request, "currency": "INR"},
    )
    assert inr_response.status_code == 200
    data = inr_response.json()
    assert data["currency"] == "INR"
    assert "attraction entry" in data["disclaimer"]

    restaurants = client.get("/api/v1/restaurants", params={"destination": "Hyderabad"})
    assert restaurants.status_code == 200
    assert restaurants.json()
    assert all(item["estimated_cost"] is None for item in restaurants.json())


def test_global_places_and_restaurants_are_cached(monkeypatch):
    discovered = {
        "places": [{
            "id": "osm-way-123",
            "name": "Riverside Museum",
            "category": "Culture",
            "description": "A mapped museum.",
            "latitude": 51.5,
            "longitude": -0.1,
            "estimated_cost": "0",
            "duration_minutes": 120,
            "hidden_gem": False,
            "source": "OpenStreetMap contributors (ODbL)",
            "cost_note": "Admission is not verified.",
        }],
        "restaurants": [{
            "id": "osm-node-456",
            "name": "Riverside Cafe",
            "destination": "London Test",
            "category": "Cafe",
            "estimated_cost": None,
            "latitude": 51.51,
            "longitude": -0.11,
            "source": "OpenStreetMap contributors (ODbL)",
        }],
    }
    calls = []

    def discover(destination):
        calls.append(destination)
        return discovered

    monkeypatch.setattr(main.open_street_map_provider, "discover", discover)

    places = client.get("/api/v1/places", params={"destination": "London Test"})
    assert places.status_code == 200
    assert places.json()[0]["name"] == "Riverside Museum"
    assert places.json()[0]["source"] == "OpenStreetMap contributors (ODbL)"

    restaurants = client.get("/api/v1/restaurants", params={"destination": "London Test"})
    assert restaurants.status_code == 200
    assert restaurants.json()[0]["name"] == "Riverside Cafe"
    assert restaurants.json()[0]["destination"] == "London Test"
    assert restaurants.json()[0]["estimated_cost"] is None
    assert calls == ["London Test"]


def test_global_provider_normalizes_and_sorts_mapped_results(monkeypatch):
    provider = main.OpenStreetMapPlaceProvider()
    monkeypatch.setattr(
        provider,
        "_geocode",
        lambda destination: {"latitude": 0.0, "longitude": 0.0},
    )
    monkeypatch.setattr(provider, "_request_json", lambda *args, **kwargs: {
        "elements": [
            {
                "type": "way",
                "id": 2,
                "center": {"lat": 0.02, "lon": 0.02},
                "tags": {"name": "Far Museum", "tourism": "museum"},
            },
            {
                "type": "node",
                "id": 3,
                "lat": 0.001,
                "lon": 0.001,
                "tags": {"name": "Near Cafe", "amenity": "cafe"},
            },
            {
                "type": "node",
                "id": 1,
                "lat": 0.001,
                "lon": 0.0,
                "tags": {"name:en": "Near Museum", "name": "Museo", "tourism": "museum"},
            },
            {"type": "node", "id": 4, "tags": {"tourism": "museum", "name": "Missing coordinates"}},
        ],
    })

    result = provider.discover("Test City")

    assert [place["name"] for place in result["places"]] == ["Near Museum", "Far Museum"]
    assert result["places"][0]["id"] == "osm-node-1"
    assert result["places"][0]["source"] == "OpenStreetMap contributors (ODbL)"
    assert [restaurant["name"] for restaurant in result["restaurants"]] == ["Near Cafe"]
    assert result["restaurants"][0]["category"] == "Cafe"


def test_global_provider_failure_is_reported_as_service_unavailable(monkeypatch):
    def fail(destination):
        raise main.GlobalPlaceProviderError("Map provider is unavailable.")

    monkeypatch.setattr(main.open_street_map_provider, "discover", fail)

    response = client.get("/api/v1/places", params={"destination": "Failure Test"})

    assert response.status_code == 503
    assert response.json()["detail"] == "Map provider is unavailable."
