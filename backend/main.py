from __future__ import annotations

from copy import deepcopy
from contextlib import contextmanager
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
import logging
import math
import os
import sqlite3
import threading
import time
from typing import Iterator, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import httpx
from pydantic import BaseModel, Field, model_validator

logger = logging.getLogger(__name__)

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
    cost_note: str | None = None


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
    available_places: list[Place]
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
    estimated_cost: str | None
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
    "hyderabad": [
        {"id": "hyderabad-1", "name": "Charminar", "category": "Heritage", "description": "Hyderabad's landmark monument, surrounded by the historic bazaar quarter.", "latitude": 17.3616, "longitude": 78.4747, "estimated_cost": "0", "duration_minutes": 90, "source": "Telangana Tourism; OpenStreetMap", "cost_note": "Admission price not verified or included."},
        {"id": "hyderabad-2", "name": "Golconda Fort", "category": "Heritage", "description": "Hilltop fort complex known for its gateways, ramparts and historic acoustics.", "latitude": 17.3833, "longitude": 78.4011, "estimated_cost": "0", "duration_minutes": 180, "source": "Telangana Tourism; OpenStreetMap", "cost_note": "Admission price not verified or included."},
        {"id": "hyderabad-3", "name": "Qutb Shahi Tombs", "category": "Heritage", "description": "Garden setting with the mausoleums of the Qutb Shahi rulers near Golconda.", "latitude": 17.3949, "longitude": 78.3957, "estimated_cost": "0", "duration_minutes": 120, "source": "Telangana Tourism; OpenStreetMap", "cost_note": "Admission price not verified or included."},
        {"id": "hyderabad-4", "name": "Chowmahalla Palace", "category": "Culture", "description": "Historic palace complex associated with the Nizams of Hyderabad.", "latitude": 17.3578, "longitude": 78.4717, "estimated_cost": "0", "duration_minutes": 120, "source": "Telangana Tourism; OpenStreetMap", "cost_note": "Admission price not verified or included."},
        {"id": "hyderabad-5", "name": "Falaknuma Palace", "category": "Heritage", "description": "Hilltop palace landmark in the southern part of Hyderabad.", "latitude": 17.3313, "longitude": 78.4676, "estimated_cost": "0", "duration_minutes": 120, "source": "Telangana Tourism; OpenStreetMap", "cost_note": "Visit access and admission price not verified or included."},
        {"id": "hyderabad-6", "name": "Salar Jung Museum", "category": "Museum", "description": "Museum on the Musi River with collections spanning art and decorative objects.", "latitude": 17.3714, "longitude": 78.4804, "estimated_cost": "0", "duration_minutes": 150, "source": "OpenStreetMap", "cost_note": "Admission price not verified or included."},
        {"id": "hyderabad-7", "name": "Mecca Masjid", "category": "Culture", "description": "Historic mosque in the old city, a short walk from Charminar.", "latitude": 17.3603, "longitude": 78.4736, "estimated_cost": "0", "duration_minutes": 45, "source": "Telangana Tourism; OpenStreetMap", "cost_note": "Check visitor access and local guidance before visiting."},
        {"id": "hyderabad-8", "name": "Laad Bazaar", "category": "Food", "description": "Traditional bazaar near Charminar with shops and local street-food options.", "latitude": 17.3612, "longitude": 78.4745, "estimated_cost": "0", "duration_minutes": 90, "source": "Telangana Tourism; OpenStreetMap", "cost_note": "Shopping and food purchases are not included."},
        {"id": "hyderabad-9", "name": "Birla Mandir", "category": "Culture", "description": "Hilltop temple overlooking the city and Hussain Sagar.", "latitude": 17.4062, "longitude": 78.4691, "estimated_cost": "0", "duration_minutes": 75, "source": "OpenStreetMap", "cost_note": "Check visitor access and local guidance before visiting."},
        {"id": "hyderabad-10", "name": "Hussain Sagar Lake", "category": "Nature", "description": "Central lake and waterfront landmark between Hyderabad and Secunderabad.", "latitude": 17.4239, "longitude": 78.4738, "estimated_cost": "0", "duration_minutes": 75, "source": "OpenStreetMap", "cost_note": "Boat rides and other activities are not included."},
        {"id": "hyderabad-11", "name": "Lumbini Park", "category": "Nature", "description": "Public park on the Hussain Sagar waterfront.", "latitude": 17.4123, "longitude": 78.4735, "estimated_cost": "0", "duration_minutes": 75, "source": "OpenStreetMap", "cost_note": "Admission and activity prices not verified or included."},
        {"id": "hyderabad-12", "name": "Nehru Zoological Park", "category": "Nature", "description": "Large zoological park in the southern part of the city.", "latitude": 17.3507, "longitude": 78.4511, "estimated_cost": "0", "duration_minutes": 210, "source": "OpenStreetMap", "cost_note": "Admission and activity prices not verified or included."},
        {"id": "hyderabad-13", "name": "Shilparamam", "category": "Culture", "description": "Arts-and-crafts village and cultural venue in Madhapur.", "latitude": 17.4526, "longitude": 78.3781, "estimated_cost": "0", "duration_minutes": 120, "source": "OpenStreetMap", "cost_note": "Admission and event prices not verified or included."},
        {"id": "hyderabad-14", "name": "Ramoji Film City", "category": "Experience", "description": "Film-studio and entertainment complex on the outskirts of Hyderabad.", "latitude": 17.2543, "longitude": 78.6808, "estimated_cost": "0", "duration_minutes": 360, "source": "OpenStreetMap", "cost_note": "Entry packages and transport are not verified or included."},
        {"id": "hyderabad-15", "name": "Kasu Brahmananda Reddy National Park", "category": "Nature", "description": "Urban national park and green space in Jubilee Hills.", "latitude": 17.4199, "longitude": 78.4255, "estimated_cost": "0", "duration_minutes": 120, "source": "OpenStreetMap", "cost_note": "Entry rules and fees not verified or included."},
        {"id": "hyderabad-16", "name": "Taramati Baradari", "category": "Heritage", "description": "Historic pavilion complex near Golconda with views over the surrounding area.", "latitude": 17.3811, "longitude": 78.3731, "estimated_cost": "0", "duration_minutes": 75, "source": "Telangana Tourism; OpenStreetMap", "cost_note": "Admission and event prices not verified or included."},
        {"id": "hyderabad-17", "name": "Paigah Tombs", "category": "Heritage", "description": "Historic tomb complex noted for its carved stonework and architecture.", "latitude": 17.3316, "longitude": 78.4898, "estimated_cost": "0", "duration_minutes": 75, "source": "OpenStreetMap", "cost_note": "Admission price not verified or included."},
        {"id": "hyderabad-18", "name": "Chilkur Balaji Temple", "category": "Culture", "description": "Temple on the outskirts of Hyderabad near Osman Sagar.", "latitude": 17.3587, "longitude": 78.2987, "estimated_cost": "0", "duration_minutes": 90, "source": "OpenStreetMap", "cost_note": "Check visitor access and local guidance before visiting."},
        {"id": "hyderabad-19", "name": "Durgam Cheruvu", "category": "Nature", "description": "Urban lake and waterfront recreation area near Madhapur.", "latitude": 17.4346, "longitude": 78.3913, "estimated_cost": "0", "duration_minutes": 90, "source": "OpenStreetMap", "cost_note": "Boating and activity prices are not verified or included."},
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
    "hyderabad": [
        {"id": "hyderabad-food-1", "name": "Charminar and Laad Bazaar street-food area", "category": "Street food", "estimated_cost": None, "latitude": 17.3612, "longitude": 78.4745},
        {"id": "hyderabad-food-2", "name": "Old City dining area", "category": "Local dining", "estimated_cost": None, "latitude": 17.3605, "longitude": 78.4755},
        {"id": "hyderabad-food-3", "name": "Madhapur and Hitech City dining area", "category": "Local dining", "estimated_cost": None, "latitude": 17.4483, "longitude": 78.3908},
    ],
}

CATALOG_ALIASES = {
    "kyoto": {"kyoto, japan"},
    "paris": {"paris, france"},
    "bali": {"bali, indonesia"},
    "hyderabad": {"hyderabad, india", "hyderabad, telangana"},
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


@contextmanager
def db_connection() -> Iterator[sqlite3.Connection]:
    path = sqlite_path()
    connection = sqlite3.connect(path or ":memory:")
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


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
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS place_catalog_cache (
                cache_key TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                expires_at REAL NOT NULL
            )
            """
        )


init_storage()


def money(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def get_catalog(destination: str) -> list[dict]:
    key = destination.lower().strip()
    for name, places in CATALOG.items():
        if key == name or key in CATALOG_ALIASES.get(name, set()):
            catalog = deepcopy(places)
            if name == "hyderabad":
                official_ids = {
                    "hyderabad-1",
                    "hyderabad-2",
                    "hyderabad-3",
                    "hyderabad-4",
                    "hyderabad-5",
                }
                for place in catalog:
                    place["source"] = (
                        "Telangana Tourism; approximate map pin"
                        if place["id"] in official_ids
                        else "Curated Hyderabad catalog; approximate map pin"
                    )
            return catalog
    return []


def is_hyderabad(destination: str) -> bool:
    key = destination.lower().strip()
    return key == "hyderabad" or key in CATALOG_ALIASES["hyderabad"]


def haversine_km(first: dict, second: dict) -> float:
    lat1 = math.radians(float(first["latitude"]))
    lon1 = math.radians(float(first["longitude"]))
    lat2 = math.radians(float(second["latitude"]))
    lon2 = math.radians(float(second["longitude"]))
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1
    value = math.sin(delta_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    return 6371.0 * 2 * math.atan2(math.sqrt(value), math.sqrt(max(0.0, 1 - value)))


class GlobalPlaceProviderError(RuntimeError):
    pass


class OpenStreetMapPlaceProvider:
    def __init__(self) -> None:
        self.geocoder_url = os.getenv(
            "TRIP_GEOCODER_URL",
            "https://nominatim.openstreetmap.org/search",
        )
        self.overpass_url = os.getenv(
            "TRIP_OVERPASS_URL",
            "https://overpass-api.de/api/interpreter",
        )
        self.user_agent = os.getenv(
            "TRIP_OSM_USER_AGENT",
            "TRIP travel planner/0.1 (https://github.com/poojithakonda3006-wq/TRIP)",
        )
        self._geocoder_lock = threading.Lock()
        self._last_geocoder_request = 0.0

    def _request_json(
        self,
        method: Literal["GET", "POST"],
        url: str,
        *,
        params: dict | None = None,
        data: dict | None = None,
    ) -> dict | list:
        try:
            with httpx.Client(
                timeout=httpx.Timeout(30.0, connect=5.0),
                headers={
                    "User-Agent": self.user_agent,
                    "Referer": "https://github.com/poojithakonda3006-wq/TRIP",
                },
            ) as client:
                if method == "GET":
                    response = client.get(url, params=params)
                else:
                    response = client.post(url, data=data)
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("OpenStreetMap %s request failed: %s", method, exc)
            raise GlobalPlaceProviderError(
                "Global place data is temporarily unavailable. Please try again later."
            ) from exc

    def _geocode(self, destination: str) -> dict | None:
        with self._geocoder_lock:
            delay = 1.0 - (time.monotonic() - self._last_geocoder_request)
            if delay > 0:
                time.sleep(delay)
            self._last_geocoder_request = time.monotonic()
            results = self._request_json(
                "GET",
                self.geocoder_url,
                params={
                    "q": destination,
                    "format": "jsonv2",
                    "limit": 1,
                    "addressdetails": 1,
                },
            )
        if not isinstance(results, list) or not results:
            return None

        result = results[0]
        if not isinstance(result, dict):
            return None
        locality_types = {
            "city",
            "town",
            "village",
            "municipality",
            "suburb",
            "quarter",
            "neighbourhood",
            "neighborhood",
            "hamlet",
            "locality",
        }
        if result.get("addresstype") not in locality_types:
            return None
        try:
            latitude = float(result["lat"])
            longitude = float(result["lon"])
        except (KeyError, TypeError, ValueError) as exc:
            raise GlobalPlaceProviderError(
                "The global geocoder returned an invalid location."
            ) from exc
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise GlobalPlaceProviderError(
                "The global geocoder returned out-of-range coordinates."
            )
        return {
            "latitude": latitude,
            "longitude": longitude,
            "display_name": result.get("display_name", destination),
        }

    def discover(self, destination: str) -> dict[str, list[dict]]:
        location = self._geocode(destination)
        if location is None:
            return {"places": [], "restaurants": []}

        latitude = location["latitude"]
        longitude = location["longitude"]
        query = f"""
            [out:json][timeout:25];
            (
              nwr(around:8000,{latitude:.6f},{longitude:.6f})["name"]["tourism"~"^(attraction|museum|gallery|artwork|zoo|aquarium|theme_park|viewpoint)$"];
              nwr(around:8000,{latitude:.6f},{longitude:.6f})["name"]["historic"~"^(castle|monument|archaeological_site|memorial|ruins)$"];
              nwr(around:8000,{latitude:.6f},{longitude:.6f})["name"]["leisure"~"^(park|garden|nature_reserve)$"];
              nwr(around:8000,{latitude:.6f},{longitude:.6f})["name"]["amenity"~"^(restaurant|cafe|fast_food)$"];
            );
            out center;
        """
        response = self._request_json(
            "POST",
            self.overpass_url,
            data={"data": query},
        )
        if not isinstance(response, dict) or not isinstance(response.get("elements"), list):
            raise GlobalPlaceProviderError(
                "The global place service returned an invalid response."
            )
        if response.get("remark"):
            logger.warning("OpenStreetMap Overpass returned an error: %s", response["remark"])
            raise GlobalPlaceProviderError(
                "Global place data is temporarily unavailable. Please try again later."
            )

        places: list[dict] = []
        restaurants: list[dict] = []
        seen_ids: set[str] = set()
        center = {"latitude": latitude, "longitude": longitude}
        for element in response["elements"]:
            if not isinstance(element, dict):
                continue
            tags = element.get("tags")
            if not isinstance(tags, dict) or not tags.get("name"):
                continue
            coordinates = element.get("center", element)
            try:
                place_latitude = float(coordinates["lat"])
                place_longitude = float(coordinates["lon"])
            except (KeyError, TypeError, ValueError):
                continue
            if not (-90 <= place_latitude <= 90 and -180 <= place_longitude <= 180):
                continue

            element_type = element.get("type", "node")
            element_id = f"osm-{element_type}-{element.get('id')}"
            if element_id in seen_ids:
                continue
            seen_ids.add(element_id)

            amenity = tags.get("amenity")
            if amenity in {"restaurant", "cafe", "fast_food"}:
                restaurants.append({
                    "id": element_id,
                    "name": tags.get("name:en") or tags["name"],
                    "destination": destination,
                    "category": amenity.replace("_", " ").title(),
                    "estimated_cost": None,
                    "latitude": place_latitude,
                    "longitude": place_longitude,
                    "source": "OpenStreetMap contributors (ODbL)",
                })
                continue

            tourism = tags.get("tourism")
            historic = tags.get("historic")
            leisure = tags.get("leisure")
            if historic:
                category = "Heritage"
                visit_minutes = 90
            elif leisure:
                category = "Nature"
                visit_minutes = 90
            elif tourism in {"museum", "gallery", "artwork"}:
                category = "Culture"
                visit_minutes = 120 if tourism == "museum" else 90
            else:
                category = "Attraction"
                visit_minutes = 90
            places.append({
                "id": element_id,
                "name": tags.get("name:en") or tags["name"],
                "category": category,
                "description": (
                    f"OpenStreetMap lists this as a {category.lower()} place. "
                    "Confirm visitor access and opening hours before visiting."
                ),
                "latitude": place_latitude,
                "longitude": place_longitude,
                "estimated_cost": "0",
                "duration_minutes": visit_minutes,
                "hidden_gem": False,
                "source": "OpenStreetMap contributors (ODbL)",
                "cost_note": (
                    "Admission, opening hours and activity fees are not verified "
                    "or included in the budget estimate."
                ),
            })

        places.sort(key=lambda place: haversine_km(center, place))
        restaurants.sort(key=lambda place: haversine_km(center, place))
        return {"places": places[:60], "restaurants": restaurants[:40]}


open_street_map_provider = OpenStreetMapPlaceProvider()
GLOBAL_PLACE_CACHE_TTL_SECONDS = 24 * 60 * 60
global_place_cache: dict[str, tuple[float, dict[str, list[dict]]]] = {}
global_place_cache_lock = threading.Lock()


def _read_global_place_cache(cache_key: str) -> dict[str, list[dict]] | None:
    now = time.time()
    if sqlite_path() and sqlite_path() != ":memory:":
        with db_connection() as connection:
            row = connection.execute(
                "SELECT payload, expires_at FROM place_catalog_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
        if row and row["expires_at"] > now:
            return json.loads(row["payload"])
        return None

    cached = global_place_cache.get(cache_key)
    if cached and cached[0] > now:
        return deepcopy(cached[1])
    return None


def _write_global_place_cache(cache_key: str, data: dict[str, list[dict]]) -> None:
    expires_at = time.time() + GLOBAL_PLACE_CACHE_TTL_SECONDS
    if sqlite_path() and sqlite_path() != ":memory:":
        with db_connection() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO place_catalog_cache(cache_key, payload, expires_at)
                VALUES (?, ?, ?)
                """,
                (cache_key, json.dumps(data), expires_at),
            )
        return
    global_place_cache[cache_key] = (expires_at, deepcopy(data))


def get_global_place_data(destination: str) -> dict[str, list[dict]]:
    cache_key = "osm:" + " ".join(destination.casefold().split())
    with global_place_cache_lock:
        cached = _read_global_place_cache(cache_key)
        if cached is not None:
            return cached
        try:
            data = open_street_map_provider.discover(destination)
        except GlobalPlaceProviderError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        _write_global_place_cache(cache_key, data)
        return data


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


def generate_alternatives(request: TripRequest, places: list[dict]) -> list[Alternative]:
    days = max(1, (request.end_date - request.start_date).days + 1)
    if not places:
        raise HTTPException(
            status_code=404,
            detail=(
                f"No mapped attractions were found for '{request.destination}'. "
                "Enter a city or neighborhood with mapped places and try again."
            ),
        )
    budget = Decimal(request.budget)
    is_global_catalog = all(
        place.get("source") == "OpenStreetMap contributors (ODbL)"
        for place in places
    )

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
                if not is_global_catalog:
                    available.sort(key=lambda p: Decimal(p["estimated_cost"]))
                item_count = 2 if request.pace != "packed" else 3
            elif style == "experience":
                if not is_global_catalog:
                    available.sort(key=lambda p: (not p.get("hidden_gem", False), p["estimated_cost"]), reverse=True)
                item_count = 4 if request.pace == "packed" else 3
            else:
                if not is_global_catalog:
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

        if is_hyderabad(request.destination):
            accommodation = Decimal("2500") * Decimal(max(0, days - 1))
            transport = Decimal("500") * Decimal(max(1, days))
        else:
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
        if is_hyderabad(request.destination):
            tradeoffs.append("Uses assumed INR 2,500 per room-night and INR 500/day for local transport; attraction tickets and meals are excluded.")
        elif is_global_catalog:
            tradeoffs.append("Global place data has no verified prices; attraction fees and meals are excluded, and lodging/transport are planning allowances.")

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
    if is_hyderabad(request.destination) and request.currency.upper() != "INR":
        raise HTTPException(
            status_code=422,
            detail="Hyderabad estimates use INR. Select INR to plan this destination.",
        )
    places = get_catalog(request.destination)
    is_global_catalog = not places
    if is_global_catalog:
        places = get_global_place_data(request.destination)["places"]
    trip_id = uuid4().hex
    return PlanResponse(
        trip_id=trip_id,
        destination=request.destination,
        currency=request.currency.upper(),
        generated_alternatives=generate_alternatives(request, places),
        available_places=[Place(**place) for place in places],
        disclaimer=(
            "Planning estimates only. Verify prices, opening hours, availability and travel requirements before booking. "
            "Hyderabad estimates use assumed INR 2,500 per room-night and INR 500/day for local transport; "
            "attraction entry, meals and activity fees are not verified or included."
            if is_hyderabad(request.destination)
            else (
                "Global place data is sourced from OpenStreetMap contributors (ODbL) and may be incomplete. "
                "Admission, restaurant and activity prices are not verified or included; the remaining trip-cost "
                "figures are planning allowances. Verify access, opening hours and prices before booking."
                if is_global_catalog
                else "Planning estimates only. Verify prices, opening hours, availability and travel requirements before booking."
            )
        ),
    )


@app.get("/api/v1/places", response_model=list[Place])
def list_places(destination: str = Query(min_length=2, max_length=100)):
    catalog = get_catalog(destination)
    if not catalog:
        catalog = get_global_place_data(destination)["places"]
    return [Place(**place) for place in catalog]


@app.post("/api/v1/trips/save", response_model=SavedTrip)
def save_trip(payload: SaveTripRequest):
    if is_hyderabad(payload.request.destination) and payload.request.currency.upper() != "INR":
        raise HTTPException(
            status_code=422,
            detail="Hyderabad estimates use INR. Select INR to save this trip.",
        )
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
    catalog_name = next(
        (
            name for name in RESTAURANT_CATALOG
            if key == name or key in CATALOG_ALIASES.get(name, set())
        ),
        None,
    )
    matches = (
        deepcopy(RESTAURANT_CATALOG[catalog_name])
        if catalog_name
        else get_global_place_data(destination)["restaurants"]
    )
    return [
        Restaurant(
            id=item["id"],
            name=item["name"],
            destination=destination,
            category=item["category"],
            estimated_cost=item.get("estimated_cost"),
            latitude=item["latitude"],
            longitude=item["longitude"],
            source=item.get("source", "Curated local-district catalog"),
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
    if is_hyderabad(record.request.destination):
        total += Decimal("2500") * Decimal(max(0, days - 1)) + Decimal("500") * Decimal(max(1, days))
    else:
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

