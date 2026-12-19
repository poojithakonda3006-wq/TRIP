from __future__ import annotations

from copy import deepcopy
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
import math
import os
import sqlite3
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, model_validator

app = FastAPI(
    title="TRIP API",
    version="0.1.0",
    description="Budget-aware, deterministic travel planning API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8010",
        "http://127.0.0.1:8010",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TripRequest(BaseModel):
    destination: str = Field(min_length=2, max_length=100)
    start_date: date
    end_date: date
    travelers: int = Field(default=1, ge=1, le=20)
    budget: str = Field(default="1000")
    currency: str = Field(default="USD", min_length=3, max_length=3)
    interests: list[str] = Field(default_factory=list, max_length=12)
    pace: Literal["relaxed", "balanced", "packed"] = "balanced"

    @model_validator(mode="after")
    def validate_dates_and_budget(self) -> "TripRequest":
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        try:
            value = Decimal(self.budget)
        except (InvalidOperation, ValueError) as exc:
            raise ValueError("budget must be a valid decimal value") from exc
        if not value.is_finite() or value <= 0:
            raise ValueError("budget must be greater than zero")
        if len(self.destination.strip()) < 2:
            raise ValueError("destination must contain at least two characters")
        return self


class Place(BaseModel):
    id: str
    name: str
    category: str
    description: str
    latitude: float
    longitude: float
    estimated_cost: str
    duration_minutes: int
    hidden_gem: bool = False
    source: str = "Curated travel catalog"


class ItineraryItem(BaseModel):
    time: str
    place: Place


class ItineraryDay(BaseModel):
    day: int
    date: date
    title: str
    items: list[ItineraryItem]
    estimated_cost: str
    travel_distance_km: float = 0.0
    estimated_end_time: str = "18:00"


class Alternative(BaseModel):
    id: str
    name: str
    description: str
    total_estimated_cost: str
    per_person_cost: str
    budget_remaining: str
    budget_utilization: float
    over_budget: bool
    feasibility_score: int
    tradeoffs: list[str]
    days: list[ItineraryDay]


class PlanResponse(BaseModel):
    trip_id: str
    destination: str
    currency: str
    generated_alternatives: list[Alternative]
    disclaimer: str


class SavedTrip(BaseModel):
    trip_id: str
    request: TripRequest
    alternative: Alternative


class SaveTripRequest(BaseModel):
    request: TripRequest
    alternative: Alternative


class Restaurant(BaseModel):
    id: str
    name: str
    destination: str
    category: str = "Local food"
    estimated_cost: str
    latitude: float
    longitude: float
    source: str


class ModifyItineraryRequest(BaseModel):
    alternative_id: str
    day: int = Field(ge=1)
    place_id: str
    remove: bool = False


class Expense(BaseModel):
    id: str = ""
    trip_id: str = ""
    category: str = Field(min_length=1, max_length=50)
    amount: str
    currency: str = Field(min_length=3, max_length=3)
    description: str = Field(default="", max_length=300)
    spent_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


CATALOG: dict[str, list[dict]] = {
    "kyoto": [
        {"id": "kyoto-1", "name": "Fushimi Inari Shrine", "category": "Culture", "description": "Famous hillside shrine known for its torii gates.", "latitude": 34.9671, "longitude": 135.7727, "estimated_cost": "0", "duration_minutes": 120},
        {"id": "kyoto-2", "name": "Kiyomizu-dera", "category": "Heritage", "description": "Historic temple overlooking the eastern hills of Kyoto.", "latitude": 34.9948, "longitude": 135.7850, "estimated_cost": "4", "duration_minutes": 90},
        {"id": "kyoto-3", "name": "Nishiki Market", "category": "Food", "description": "A compact local market for traditional snacks and ingredients.", "latitude": 35.0050, "longitude": 135.7649, "estimated_cost": "18", "duration_minutes": 75},
        {"id": "kyoto-4", "name": "Arashiyama Bamboo Grove", "category": "Nature", "description": "Bamboo grove on Kyoto's scenic western edge.", "latitude": 35.0168, "longitude": 135.6713, "estimated_cost": "0", "duration_minutes": 60},
        {"id": "kyoto-5", "name": "Otagi Nenbutsu-ji", "category": "Hidden gem", "description": "Quiet hillside temple with expressive stone figures.", "latitude": 35.0301, "longitude": 135.6587, "estimated_cost": "3", "duration_minutes": 75, "hidden_gem": True},
    ],
    "paris": [
        {"id": "paris-1", "name": "Eiffel Tower", "category": "Landmark", "description": "Paris landmark and panoramic city viewpoint.", "latitude": 48.8584, "longitude": 2.2945, "estimated_cost": "36", "duration_minutes": 120},
        {"id": "paris-2", "name": "Musee du Louvre", "category": "Museum", "description": "World-renowned art museum on the River Seine.", "latitude": 48.8606, "longitude": 2.3376, "estimated_cost": "22", "duration_minutes": 180},
        {"id": "paris-3", "name": "Montmartre", "category": "Culture", "description": "Historic hillside neighborhood with local ateliers.", "latitude": 48.8867, "longitude": 2.3431, "estimated_cost": "8", "duration_minutes": 120},
        {"id": "paris-4", "name": "Canal Saint-Martin", "category": "Hidden gem", "description": "Relaxed waterside district with neighborhood cafes.", "latitude": 48.8722, "longitude": 2.3644, "estimated_cost": "12", "duration_minutes": 90, "hidden_gem": True},
        {"id": "paris-5", "name": "Luxembourg Gardens", "category": "Nature", "description": "Formal gardens and a quiet central Paris retreat.", "latitude": 48.8462, "longitude": 2.3371, "estimated_cost": "0", "duration_minutes": 75},
    ],
    "bali": [
        {"id": "bali-1", "name": "Uluwatu Temple", "category": "Culture", "description": "Clifftop temple above the southern coastline.", "latitude": -8.8291, "longitude": 115.0849, "estimated_cost": "5", "duration_minutes": 90},
        {"id": "bali-2", "name": "Tegalalang Rice Terrace", "category": "Nature", "description": "Tiered rice fields in central Bali.", "latitude": -8.4312, "longitude": 115.2790, "estimated_cost": "3", "duration_minutes": 90},
        {"id": "bali-3", "name": "Tirta Empul", "category": "Culture", "description": "Historic Hindu water temple.", "latitude": -8.4157, "longitude": 115.3150, "estimated_cost": "4", "duration_minutes": 75},
        {"id": "bali-4", "name": "Sidemen Valley", "category": "Hidden gem", "description": "Quiet agricultural valley beneath Mount Agung.", "latitude": -8.4800, "longitude": 115.4550, "estimated_cost": "8", "duration_minutes": 120, "hidden_gem": True},
        {"id": "bali-5", "name": "Sanur Night Market", "category": "Food", "description": "Local evening market with affordable food stalls.", "latitude": -8.6778, "longitude": 115.2625, "estimated_cost": "10", "duration_minutes": 75},
    ],
}


RESTAURANT_CATALOG: dict[str, list[dict]] = {
    "kyoto": [
        {"id": "kyoto-food-1", "name": "Nishiki Market food stalls", "category": "Street food", "estimated_cost": "18", "latitude": 35.0050, "longitude": 135.7649},
        {"id": "kyoto-food-2", "name": "Gion neighborhood dining district", "category": "Local dining", "estimated_cost": "25", "latitude": 35.0037, "longitude": 135.7781},
    ],
    "paris": [
        {"id": "paris-food-1", "name": "Montmartre cafe district", "category": "Cafe", "estimated_cost": "16", "latitude": 48.8867, "longitude": 2.3431},
        {"id": "paris-food-2", "name": "Canal Saint-Martin food district", "category": "Local dining", "estimated_cost": "20", "latitude": 48.8722, "longitude": 2.3644},
    ],
    "bali": [
        {"id": "bali-food-1", "name": "Sanur Night Market", "category": "Street food", "estimated_cost": "10", "latitude": -8.6778, "longitude": 115.2625},
        {"id": "bali-food-2", "name": "Ubud local dining district", "category": "Local dining", "estimated_cost": "14", "latitude": -8.5069, "longitude": 115.2625},
    ],
}


saved_trips: dict[str, SavedTrip] = {}
expense_records: dict[str, list[Expense]] = {}


DATABASE_URL = os.getenv("TRIP_DATABASE_URL", "sqlite:///./trip.db")


def sqlite_path() -> str:
    if not DATABASE_URL.startswith("sqlite:///"):
        return ""
    value = DATABASE_URL.removeprefix("sqlite:///")
    if value == ":memory:":
        return ":memory:"
    return os.path.abspath(value)


def db_connection() -> sqlite3.Connection:
    path = sqlite_path()
    connection = sqlite3.connect(path or ":memory:")
    connection.row_factory = sqlite3.Row
    return connection


def init_storage() -> None:
    path = sqlite_path()
    if not path:
        return
    with db_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_trips (
                trip_id TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS trip_expenses (
                expense_id TEXT PRIMARY KEY,
                trip_id TEXT NOT NULL,
                payload TEXT NOT NULL,
                FOREIGN KEY(trip_id) REFERENCES saved_trips(trip_id)
            )
            """
        )


init_storage()


def money(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def get_catalog(destination: str) -> list[dict]:
    key = destination.lower().strip()
    for name, places in CATALOG.items():
        if key == name or key.startswith(name):
            return deepcopy(places)
    return []


def haversine_km(first: dict, second: dict) -> float:
    lat1 = math.radians(float(first["latitude"]))
    lon1 = math.radians(float(first["longitude"]))
    lat2 = math.radians(float(second["latitude"]))
    lon2 = math.radians(float(second["longitude"]))
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1
    value = math.sin(delta_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    return 6371.0 * 2 * math.atan2(math.sqrt(value), math.sqrt(max(0.0, 1 - value)))


def sequence_nearest_neighbor(places: list[dict]) -> list[dict]:
    if len(places) < 2:
        return places
    remaining = list(places)
    ordered: list[dict] = [remaining.pop(0)]
    while remaining:
        nearest = min(remaining, key=lambda place: haversine_km(ordered[-1], place))
        remaining.remove(nearest)
        ordered.append(nearest)
    return ordered


def route_distance_km(places: list[dict]) -> float:
    if len(places) < 2:
        return 0.0
    return sum(
        haversine_km(first, second)
        for first, second in zip(places, places[1:])
    )


def generate_alternatives(request: TripRequest) -> list[Alternative]:
    days = max(1, (request.end_date - request.start_date).days + 1)
    places = get_catalog(request.destination)
    if not places:
        raise HTTPException(
            status_code=404,
            detail=f"No verified destination catalog is configured for '{request.destination}'. "
                   "Try Kyoto, Paris or Bali, or connect an approved geographic place provider.",
        )
    budget = Decimal(request.budget)

    configs = [
        ("budget", "Budget-first", "Keeps paid attractions selective and prioritizes free experiences.", 1),
        ("balanced", "Balanced", "Balances signature sights, local food and hidden-gem discoveries.", 2),
        ("experience", "Experience-first", "Uses more of the daily plan for memorable activities.", 3),
    ]

    alternatives: list[Alternative] = []
    for style, name, description, _cost_factor in configs:
        itinerary_days: list[ItineraryDay] = []
        running_cost = Decimal("0")

        for day_number in range(1, days + 1):
            available = list(places)
            if request.interests:
                interest_matches = [
                    place for place in available
                    if any(
                        interest.lower() in place["category"].lower()
                        or (interest.lower() == "hidden gems" and place.get("hidden_gem", False))
                        for interest in request.interests
                    )
                ]
                if interest_matches:
                    available = interest_matches + [place for place in available if place not in interest_matches]
            if style == "budget":
                available.sort(key=lambda p: Decimal(p["estimated_cost"]))
                item_count = 2 if request.pace != "packed" else 3
            elif style == "experience":
                available.sort(key=lambda p: (not p.get("hidden_gem", False), p["estimated_cost"]), reverse=True)
                item_count = 4 if request.pace == "packed" else 3
            else:
                available.sort(key=lambda p: p["id"])
                item_count = 3 if request.pace != "relaxed" else 2

            selected = available[(day_number - 1) % len(available):][:item_count]
            if len(selected) < item_count:
                selected = (selected + available)[:item_count]
            selected = sequence_nearest_neighbor(selected)

            feasible_selected: list[dict] = []
            elapsed_minutes = 0
            for candidate in selected:
                next_elapsed = elapsed_minutes + int(candidate["duration_minutes"])
                if feasible_selected:
                    next_elapsed += 25
                if 540 + next_elapsed > 1080:
                    break
                feasible_selected.append(candidate)
                elapsed_minutes = next_elapsed
            selected = feasible_selected or [selected[0]]

            day_items: list[ItineraryItem] = []
            day_cost = Decimal("0")
            start_hour = 9
            elapsed_minutes = 0
            for item_index, data in enumerate(selected):
                cost = Decimal(data["estimated_cost"])
                if style == "budget":
                    cost *= Decimal("0.8")
                elif style == "experience":
                    cost *= Decimal("1.15")
                cost = cost.quantize(Decimal("0.01"))
                day_cost += cost
                place = Place(**data)
                absolute_minutes = start_hour * 60 + elapsed_minutes
                hour = absolute_minutes // 60
                minute = absolute_minutes % 60
                day_items.append(ItineraryItem(time=f"{hour:02d}:{minute:02d}", place=place))
                elapsed_minutes += int(data["duration_minutes"]) + (25 if item_index < len(selected) - 1 else 0)
            running_cost += day_cost
            distance_km = route_distance_km(selected)
            final_minutes = 9 * 60 + elapsed_minutes
            final_hour = min(23, final_minutes // 60)
            final_minute = final_minutes % 60
            itinerary_days.append(ItineraryDay(
                day=day_number,
                date=request.start_date.fromordinal(request.start_date.toordinal() + day_number - 1),
                title=f"Day {day_number}: {selected[0]['category']} and {selected[-1]['category']}",
                items=day_items,
                estimated_cost=money(day_cost),
                travel_distance_km=round(distance_km, 1),
                estimated_end_time=f"{final_hour:02d}:{final_minute:02d}",
            ))

        accommodation = Decimal("75") * Decimal(days - 1) if days > 1 else Decimal("0")
        transport = Decimal("18") * Decimal(max(1, days))
        total = running_cost + accommodation + transport
        per_person = total / Decimal(request.travelers)
        remaining = budget - total
        utilization = float((total / budget * Decimal("100")).quantize(Decimal("0.1")))
        feasibility = max(0, min(100, int(round(100 - abs(float(remaining) / float(budget) * 100) * 0.35))))
        if remaining < 0:
            feasibility = max(0, feasibility - 20)

        tradeoffs = []
        if remaining < 0:
            tradeoffs.append("Estimated cost exceeds budget; reduce paid activities or lower the pace.")
        else:
            tradeoffs.append(f"{money(remaining)} remains as a planning buffer.")
        tradeoffs.append("Prices and opening hours are estimates; verify before booking.")
        if style == "budget":
            tradeoffs.append("Prioritizes free and lower-cost stops.")
        elif style == "experience":
            tradeoffs.append("Includes more activities and may use a larger part of the budget.")

        alternatives.append(Alternative(
            id=f"{style}-{uuid4().hex[:8]}",
            name=name,
            description=description,
            total_estimated_cost=money(total),
            per_person_cost=money(per_person),
            budget_remaining=money(remaining),
            budget_utilization=utilization,
            over_budget=remaining < 0,
            feasibility_score=feasibility,
            tradeoffs=tradeoffs,
            days=itinerary_days,
        ))
    return alternatives


@app.get("/api/v1/health")
def health():
    return {
        "status": "ok",
        "database": "sqlite fallback" if sqlite_path() else "in-memory",
        "provider": "curated catalog",
    }


@app.post("/api/v1/trips/plan", response_model=PlanResponse)
def plan_trip(request: TripRequest):
    trip_id = uuid4().hex
    return PlanResponse(
        trip_id=trip_id,
        destination=request.destination,
        currency=request.currency.upper(),
        generated_alternatives=generate_alternatives(request),
        disclaimer="Planning estimates only. Verify prices, opening hours, availability and travel requirements before booking.",
    )


@app.post("/api/v1/trips/save", response_model=SavedTrip)
def save_trip(payload: SaveTripRequest):
    trip_id = uuid4().hex
    record = SavedTrip(trip_id=trip_id, request=payload.request, alternative=payload.alternative)
    saved_trips[trip_id] = record
    if sqlite_path():
        with db_connection() as connection:
            connection.execute(
                "INSERT INTO saved_trips(trip_id, payload, created_at) VALUES (?, ?, ?)",
                (trip_id, record.model_dump_json(), datetime.now(timezone.utc).isoformat()),
            )
    return record


@app.get("/api/v1/trips")
def list_trips():
    if sqlite_path():
        records: list[SavedTrip] = []
        with db_connection() as connection:
            rows = connection.execute(
                "SELECT payload FROM saved_trips ORDER BY created_at DESC"
            ).fetchall()
        for row in rows:
            records.append(SavedTrip.model_validate_json(row["payload"]))
        return records
    return list(saved_trips.values())


@app.get("/api/v1/trips/{trip_id}", response_model=SavedTrip)
def get_trip(trip_id: str):
    record = saved_trips.get(trip_id)
    if sqlite_path():
        with db_connection() as connection:
            row = connection.execute(
                "SELECT payload FROM saved_trips WHERE trip_id = ?", (trip_id,)
            ).fetchone()
        if row:
            record = SavedTrip.model_validate_json(row["payload"])
        else:
            record = None
    if not record:
        raise HTTPException(status_code=404, detail="Saved trip not found")
    return record


@app.get("/api/v1/restaurants")
def search_restaurants(destination: str = Query(min_length=2, max_length=100)):
    key = destination.lower().strip()
    matches: list[dict] = []
    for name, restaurants in RESTAURANT_CATALOG.items():
        if key == name or key.startswith(name):
            matches = deepcopy(restaurants)
            break
    return [
        Restaurant(
            id=item["id"],
            name=item["name"],
            destination=destination,
            category=item["category"],
            estimated_cost=item["estimated_cost"],
            latitude=item["latitude"],
            longitude=item["longitude"],
            source="Curated local-district catalog",
        )
        for item in matches
    ]


@app.post("/api/v1/trips/{trip_id}/expenses", response_model=Expense)
def add_expense(trip_id: str, payload: Expense):
    get_trip(trip_id)
    try:
        amount = Decimal(payload.amount)
    except (InvalidOperation, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Expense amount must be decimal") from exc
    if not amount.is_finite() or amount <= 0:
        raise HTTPException(status_code=422, detail="Expense amount must be greater than zero")

    expense = payload.model_copy(update={
        "id": uuid4().hex,
        "trip_id": trip_id,
        "amount": money(amount),
    })
    expense_records.setdefault(trip_id, []).append(expense)
    if sqlite_path():
        with db_connection() as connection:
            connection.execute(
                "INSERT INTO trip_expenses(expense_id, trip_id, payload) VALUES (?, ?, ?)",
                (expense.id, trip_id, expense.model_dump_json()),
            )
    return expense


@app.get("/api/v1/trips/{trip_id}/expenses", response_model=list[Expense])
def list_expenses(trip_id: str):
    get_trip(trip_id)
    if sqlite_path():
        with db_connection() as connection:
            rows = connection.execute(
                "SELECT payload FROM trip_expenses WHERE trip_id = ? ORDER BY rowid",
                (trip_id,),
            ).fetchall()
        return [Expense.model_validate_json(row["payload"]) for row in rows]
    return expense_records.get(trip_id, [])


@app.delete("/api/v1/trips/{trip_id}", status_code=204)
def delete_trip(trip_id: str):
    get_trip(trip_id)
    saved_trips.pop(trip_id, None)
    expense_records.pop(trip_id, None)
    if sqlite_path():
        with db_connection() as connection:
            connection.execute("DELETE FROM trip_expenses WHERE trip_id = ?", (trip_id,))
            connection.execute("DELETE FROM saved_trips WHERE trip_id = ?", (trip_id,))


@app.post("/api/v1/trips/{trip_id}/modify", response_model=SavedTrip)
def modify_saved_trip(trip_id: str, payload: ModifyItineraryRequest):
    record = get_trip(trip_id)
    if payload.alternative_id and record.alternative.id != payload.alternative_id:
        raise HTTPException(status_code=404, detail="Alternative not found in saved trip")
    day_index = payload.day - 1
    if day_index < 0 or day_index >= len(record.alternative.days):
        raise HTTPException(status_code=404, detail="Itinerary day not found")

    day = record.alternative.days[day_index]
    matching = [item for item in day.items if item.place.id == payload.place_id]
    if not matching:
        raise HTTPException(status_code=404, detail="Itinerary place not found")
    if payload.remove:
        day.items = [item for item in day.items if item.place.id != payload.place_id]
    else:
        catalog = get_catalog(record.request.destination)
        replacement = next(
            (place for place in catalog if place["id"] != payload.place_id),
            None,
        )
        if replacement is None:
            raise HTTPException(status_code=404, detail="No replacement place is available")
        replacement_place = Place(**deepcopy(replacement))
        for index, item in enumerate(day.items):
            if item.place.id == payload.place_id:
                day.items[index] = ItineraryItem(time=item.time, place=replacement_place)

    day_cost = sum(
        (Decimal(item.place.estimated_cost) for item in day.items),
        Decimal("0"),
    )
    day.estimated_cost = money(day_cost)
    total = sum(
        (sum((Decimal(item.place.estimated_cost) for item in itinerary_day.items), Decimal("0"))
         for itinerary_day in record.alternative.days),
        Decimal("0"),
    )
    days = len(record.alternative.days)
    total += Decimal("75") * Decimal(max(0, days - 1)) + Decimal("18") * Decimal(max(1, days))
    budget = Decimal(record.request.budget)
    remaining = budget - total
    record.alternative.total_estimated_cost = money(total)
    record.alternative.per_person_cost = money(total / Decimal(record.request.travelers))
    record.alternative.budget_remaining = money(remaining)
    record.alternative.budget_utilization = float((total / budget * Decimal("100")).quantize(Decimal("0.1")))
    record.alternative.over_budget = remaining < 0
    record.alternative.tradeoffs = [
        "Itinerary was modified by the traveler.",
        "Prices and opening hours are estimates; verify before booking.",
    ]

    saved_trips[trip_id] = record
    if sqlite_path():
        with db_connection() as connection:
            connection.execute(
                "UPDATE saved_trips SET payload = ? WHERE trip_id = ?",
                (record.model_dump_json(), trip_id),
            )
    return record

