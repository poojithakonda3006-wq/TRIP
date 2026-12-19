# TRIP Project Documentation

## Product overview

TRIP is a budget-aware, global travel-planning prototype. It generates three itinerary alternatives, routes places geographically, compares estimated costs, finds curated local food districts, saves trips in SQLite, tracks actual expenses, and supports itinerary modifications.

## Architecture

- Frontend: Next.js App Router, TypeScript, Tailwind CSS, React Leaflet
- Backend: Python FastAPI
- Local persistence: SQLite
- Optional database target: Supabase PostgreSQL migration
- Place data: curated catalog for Kyoto, Paris, and Bali; generic destinations are rejected rather than fabricated

## Travel engine

The backend ranks deterministic alternatives:

- Budget-first favors low-cost stops.
- Balanced mixes signature, local, and hidden-gem places.
- Experience-first includes more activities.

Places are sequenced with a nearest-neighbor distance heuristic using Haversine distance. Daily schedules stop before 18:00 when visit durations and 25-minute transfers would exceed the feasible window.

## Budget method

Estimates include attraction/activity costs, a 75-unit accommodation estimate per night after the first day, and an 18-unit local-transport estimate per day. The values are planning estimates, not confirmed prices. Budget utilization, remaining budget, per-person cost, over-budget state, and a documented feasibility score are returned.

Feasibility starts at 100 minus 35 percent of the absolute budget variance ratio. Over-budget plans receive an additional 20-point penalty. The result is constrained to 0-100.

## API

- `GET /api/v1/health`
- `POST /api/v1/trips/plan`
- `POST /api/v1/trips/save`
- `GET /api/v1/trips`
- `GET /api/v1/trips/{trip_id}`
- `DELETE /api/v1/trips/{trip_id}`
- `POST /api/v1/trips/{trip_id}/modify`
- `GET /api/v1/restaurants`
- `POST /api/v1/trips/{trip_id}/expenses`
- `GET /api/v1/trips/{trip_id}/expenses`

## Setup

Backend:

```powershell
cd backend
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8010
```

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

Set `NEXT_PUBLIC_API_URL` in `frontend/.env.local` to the FastAPI URL.

## Testing

```powershell
cd backend
python -m pytest -q

cd ..\frontend
npm run lint
npm run build
```

## Database

SQLite is used by default and stored in `backend/trip.db`. Set `TRIP_DATABASE_URL=sqlite:///./trip.db` to configure it. The Supabase migration provides equivalent saved-trip and expense tables with RLS policies; production authentication must be configured before enabling it.

## Provider limitations

The implementation does not promise live destination, restaurant, opening-hour, route, currency, or price data. It uses a curated, explicitly labeled catalog and OpenStreetMap tiles for map display. External provider credentials are not fabricated.
