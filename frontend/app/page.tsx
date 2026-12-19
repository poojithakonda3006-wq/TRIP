"use client";

import dynamic from "next/dynamic";
import { FormEvent, useEffect, useMemo, useState } from "react";

const TripMap = dynamic(() => import("@/components/TripMap"), { ssr: false });

type Place = {
  id: string;
  name: string;
  category: string;
  description: string;
  latitude: number;
  longitude: number;
  estimated_cost: string;
  duration_minutes: number;
  hidden_gem: boolean;
  source: string;
  cost_note?: string | null;
};

type ItineraryItem = { time: string; place: Place };
type ItineraryDay = {
  day: number;
  date: string;
  title: string;
  items: ItineraryItem[];
  estimated_cost: string;
  travel_distance_km?: number;
  estimated_end_time?: string;
};
type Alternative = {
  id: string;
  name: string;
  description: string;
  total_estimated_cost: string;
  per_person_cost: string;
  budget_remaining: string;
  budget_utilization: number;
  over_budget: boolean;
  feasibility_score: number;
  tradeoffs: string[];
  days: ItineraryDay[];
};
type PlanResponse = {
  trip_id: string;
  destination: string;
  currency: string;
  generated_alternatives: Alternative[];
  available_places: Place[];
  disclaimer: string;
};

type SavedTrip = {
  trip_id: string;
  request: {
    destination: string;
    start_date: string;
    end_date: string;
    currency: string;
  };
  alternative: Alternative;
};

type Restaurant = {
  id: string;
  name: string;
  destination: string;
  category: string;
  estimated_cost: string | null;
  latitude: number;
  longitude: number;
  source: string;
};

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";
const CURATED_CATALOG_ALIASES: Record<string, string[]> = {
  kyoto: ["kyoto, japan"],
  paris: ["paris, france"],
  bali: ["bali, indonesia"],
  hyderabad: ["hyderabad, india", "hyderabad, telangana"],
};

function getCuratedCatalogKey(destination: string): string | undefined {
  const normalized = destination.trim().toLowerCase();
  return Object.entries(CURATED_CATALOG_ALIASES).find(
    ([name, aliases]) => normalized === name || aliases.includes(normalized),
  )?.[0];
}

export default function Home() {
  const [destination, setDestination] = useState("Kyoto");
  const [startDate, setStartDate] = useState("2027-06-01");
  const [endDate, setEndDate] = useState("2027-06-05");
  const [travelers, setTravelers] = useState(2);
  const [budget, setBudget] = useState("1200");
  const [currency, setCurrency] = useState("USD");
  const [pace, setPace] = useState("balanced");
  const [interests, setInterests] = useState<string[]>(["culture", "food"]);
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);
  const [savedTrips, setSavedTrips] = useState<SavedTrip[]>([]);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [restaurantsFor, setRestaurantsFor] = useState("");
  const [places, setPlaces] = useState<Place[]>([]);
  const [placesFor, setPlacesFor] = useState("");
  const [placesError, setPlacesError] = useState("");
  const [restaurantsError, setRestaurantsError] = useState("");
  const [searchingPlaces, setSearchingPlaces] = useState(false);
  const normalizedDestination = destination.trim().toLowerCase();
  const catalogKey = getCuratedCatalogKey(destination);
  const isHyderabad = catalogKey === "hyderabad";
  const visiblePlaces = (catalogKey && placesFor === catalogKey)
    || placesFor === normalizedDestination
    ? places
    : [];
  const visibleRestaurants = (catalogKey && restaurantsFor === catalogKey)
    || restaurantsFor === normalizedDestination
    ? restaurants
    : [];

  useEffect(() => {
    fetch(`${API_URL}/api/v1/trips`)
      .then((response) => (response.ok ? response.json() : []))
      .then((trips: SavedTrip[]) => setSavedTrips(trips))
      .catch(() => setSavedTrips([]));
  }, []);

  useEffect(() => {
    if (!catalogKey) return;
    const controller = new AbortController();
    fetch(`${API_URL}/api/v1/restaurants?destination=${encodeURIComponent(catalogKey)}`, {
      signal: controller.signal,
    })
      .then((response) => (response.ok ? response.json() : []))
      .then((items: Restaurant[]) => {
        setRestaurants(items);
        setRestaurantsFor(catalogKey);
        setRestaurantsError("");
      })
      .catch((caught: unknown) => {
        if (!controller.signal.aborted) {
          setRestaurants([]);
          setRestaurantsError(caught instanceof Error ? caught.message : "Could not load local food places.");
        }
      });
    return () => controller.abort();
  }, [catalogKey, normalizedDestination]);

  useEffect(() => {
    if (!catalogKey) return;
    const controller = new AbortController();
    fetch(`${API_URL}/api/v1/places?destination=${encodeURIComponent(catalogKey)}`, {
      signal: controller.signal,
    })
      .then((response) => {
        if (!response.ok) throw new Error(`Place lookup failed (${response.status}).`);
        return response.json();
      })
      .then((items: Place[]) => {
        setPlaces(items);
        setPlacesFor(catalogKey);
        setPlacesError(items.length ? "" : `No mapped places were found for ${catalogKey}.`);
      })
      .catch((caught: unknown) => {
        if (!controller.signal.aborted) {
          setPlaces([]);
          setPlacesError(caught instanceof Error ? caught.message : "Could not load places.");
        }
      });
    return () => controller.abort();
  }, [catalogKey, normalizedDestination]);

  const selected = useMemo(
    () => plan?.generated_alternatives.find((item) => item.id === selectedId) ?? plan?.generated_alternatives[1] ?? null,
    [plan, selectedId],
  );

  const mapItems = selected?.days.flatMap((day) => day.items.map((item) => item.place)) ?? [];

  async function createPlan(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setSaved(false);
    try {
      const response = await fetch(`${API_URL}/api/v1/trips/plan`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          destination,
          start_date: startDate,
          end_date: endDate,
          travelers,
          budget,
          currency,
          interests,
          pace,
        }),
      });
      if (!response.ok) {
        const body = await response.json();
        const detail = typeof body.detail === "string"
          ? body.detail
          : body.detail?.[0]?.msg;
        throw new Error(detail ?? "The trip could not be generated.");
      }
      const data: PlanResponse = await response.json();
      setPlan(data);
      setPlaces(data.available_places);
      setPlacesFor(catalogKey ?? normalizedDestination);
      setPlacesError(data.available_places.length ? "" : `No mapped places were found for ${destination}.`);
      setSelectedId(data.generated_alternatives[1]?.id ?? data.generated_alternatives[0]?.id ?? null);
      if (!catalogKey) {
        try {
          const restaurantsResponse = await fetch(
            `${API_URL}/api/v1/restaurants?destination=${encodeURIComponent(destination.trim())}`,
          );
          if (!restaurantsResponse.ok) {
            throw new Error(`Food discovery failed (${restaurantsResponse.status}).`);
          }
          setRestaurants(await restaurantsResponse.json());
          setRestaurantsFor(normalizedDestination);
          setRestaurantsError("");
        } catch (caught) {
          setRestaurantsError(caught instanceof Error ? caught.message : "Could not load local food places.");
        }
      }
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to reach the planning service.");
    } finally {
      setLoading(false);
    }
  }

  async function discoverPlaces() {
    const searchDestination = destination.trim();
    if (searchDestination.length < 2) return;
    const resultKey = catalogKey ?? normalizedDestination;
    setSearchingPlaces(true);
    setPlacesError("");
    setRestaurantsError("");
    try {
      const placesResponse = await fetch(
        `${API_URL}/api/v1/places?destination=${encodeURIComponent(searchDestination)}`,
      );
      if (!placesResponse.ok) {
        const body = await placesResponse.json();
        const detail = typeof body.detail === "string" ? body.detail : null;
        throw new Error(detail ?? `Place search failed (${placesResponse.status}).`);
      }
      const foundPlaces: Place[] = await placesResponse.json();
      setPlaces(foundPlaces);
      setPlacesFor(resultKey);
      if (foundPlaces.length === 0) {
        setPlacesError(`No mapped places were found for ${searchDestination}. Try a city or neighborhood.`);
      }

      try {
        const restaurantsResponse = await fetch(
          `${API_URL}/api/v1/restaurants?destination=${encodeURIComponent(searchDestination)}`,
        );
        if (!restaurantsResponse.ok) {
          throw new Error(`Food discovery failed (${restaurantsResponse.status}).`);
        }
        setRestaurants(await restaurantsResponse.json());
        setRestaurantsFor(resultKey);
      } catch (caught) {
        setRestaurantsError(caught instanceof Error ? caught.message : "Could not load local food places.");
      }
    } catch (caught) {
      setPlacesError(caught instanceof Error ? caught.message : "Could not load place data.");
    } finally {
      setSearchingPlaces(false);
    }
  }

  async function savePlan() {
    if (!plan || !selected) return;
    setError("");
    try {
      const response = await fetch(`${API_URL}/api/v1/trips/save`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          request: {
            destination,
            start_date: startDate,
            end_date: endDate,
            travelers,
            budget,
            currency,
            interests,
            pace,
          },
          alternative: selected,
        }),
      });
      if (!response.ok) throw new Error("The trip could not be saved.");
      setSaved(true);
      const tripsResponse = await fetch(`${API_URL}/api/v1/trips`);
      if (tripsResponse.ok) setSavedTrips(await tripsResponse.json());
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to save the trip.");
    }
  }

  async function openSavedTrip(trip: SavedTrip) {
    setDestination(trip.request.destination);
    const savedPlaces = trip.alternative.days.flatMap((day) => day.items.map((item) => item.place));
    const savedDestination = trip.request.destination.trim().toLowerCase();
    const savedCatalogKey = getCuratedCatalogKey(trip.request.destination);
    setPlaces(savedPlaces);
    setPlacesFor(savedCatalogKey ?? savedDestination);
    setPlacesError("");
    setRestaurants([]);
    setRestaurantsFor("");
    setRestaurantsError("");
    setPlan({
      trip_id: trip.trip_id,
      destination: trip.request.destination,
      currency: trip.request.currency,
      generated_alternatives: [trip.alternative],
      available_places: Array.from(new Map(savedPlaces.map((place) => [place.id, place])).values()),
      disclaimer: "Planning estimates only. Verify prices, opening hours, availability and travel requirements before booking.",
    });
    setSelectedId(trip.alternative.id);
    setSaved(true);
    try {
      const response = await fetch(
        `${API_URL}/api/v1/restaurants?destination=${encodeURIComponent(trip.request.destination)}`,
      );
      if (!response.ok) throw new Error(`Food discovery failed (${response.status}).`);
      setRestaurants(await response.json());
      setRestaurantsFor(savedCatalogKey ?? savedDestination);
    } catch (caught) {
      setRestaurantsError(caught instanceof Error ? caught.message : "Could not load local food places.");
    }
    document.getElementById("planner")?.scrollIntoView({ behavior: "smooth" });
  }

  function toggleInterest(value: string) {
    setInterests((current) =>
      current.includes(value) ? current.filter((item) => item !== value) : [...current, value],
    );
  }

  return (
    <main className="min-h-screen bg-[#f4f1ea] text-[#15372d]">
      <nav className="mx-auto flex max-w-[1440px] items-center justify-between px-6 py-5 lg:px-10">
        <button className="flex items-center gap-2 text-[20px] font-bold tracking-tight" aria-label="TRIP home">
          <span className="grid h-9 w-9 place-items-center rounded-full bg-[#15372d] text-white">T</span>
          TRIP
        </button>
        <div className="hidden items-center gap-8 text-sm font-semibold md:flex">
          <a href="#discover">Discover</a>
          <a href="#planner">Plan a trip</a>
          <a href="#saved">My trips</a>
        </div>
        <button className="rounded-full border border-[#15372d]/20 px-4 py-2 text-sm font-semibold">Sign in</button>
      </nav>

      <section className="mx-auto grid max-w-[1440px] gap-8 px-6 pb-10 lg:grid-cols-[430px_1fr] lg:px-10" id="planner">
        <aside className="rounded-[28px] bg-[#fcfbf7] p-6 shadow-[0_16px_50px_rgba(21,55,45,.08)] lg:p-8">
          <p className="mb-2 text-xs font-bold uppercase tracking-[0.18em] text-[#7d8e84]">Trip planner</p>
          <h1 className="max-w-sm text-4xl font-semibold leading-[1.05] tracking-[-0.04em]">
            Where to next?
          </h1>
          <form onSubmit={createPlan} className="mt-7 space-y-5">
            <label className="block text-sm font-bold">
              Destination
              <input
                value={destination}
                onChange={(event) => {
                  const value = event.target.value;
                  setDestination(value);
                  setPlaces([]);
                  setPlacesError("");
                  setRestaurants([]);
                  if (value.trim().toLowerCase().startsWith("hyderabad")) setCurrency("INR");
                }}
                className="mt-2 h-12 w-full rounded-xl border border-[#d9ded8] bg-white px-4 outline-none transition focus:border-[#cf6f45] focus:ring-2 focus:ring-[#cf6f45]/10"
                placeholder="Hyderabad, Kyoto, Paris, Bali..."
                required
              />
              <button
                type="button"
                onClick={discoverPlaces}
                disabled={searchingPlaces || destination.trim().length < 2}
                className="mt-2 text-xs font-bold text-[#9a5d3d] underline underline-offset-2 disabled:opacity-50"
              >
                {searchingPlaces ? "Finding places..." : "Browse places for this destination"}
              </button>
            </label>
            {(placesError || restaurantsError) && (
              <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">
                {placesError || restaurantsError}
              </p>
            )}
            <div className="grid grid-cols-2 gap-3">
              <label className="text-sm font-bold">Starts
                <input type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} className="mt-2 h-12 w-full rounded-xl border border-[#d9ded8] bg-white px-3 text-sm outline-none" required />
              </label>
              <label className="text-sm font-bold">Ends
                <input type="date" value={endDate} onChange={(event) => setEndDate(event.target.value)} className="mt-2 h-12 w-full rounded-xl border border-[#d9ded8] bg-white px-3 text-sm outline-none" required />
              </label>
            </div>
            <div className="grid grid-cols-[1fr_1fr_100px] gap-3">
              <label className="text-sm font-bold">Travelers
                <input type="number" min="1" max="20" value={travelers} onChange={(event) => setTravelers(Number(event.target.value))} className="mt-2 h-12 w-full rounded-xl border border-[#d9ded8] bg-white px-3" />
              </label>
              <label className="text-sm font-bold">Budget
                <input type="number" min="1" value={budget} onChange={(event) => setBudget(event.target.value)} className="mt-2 h-12 w-full rounded-xl border border-[#d9ded8] bg-white px-3" />
              </label>
              <label className="text-sm font-bold">Currency
                <select value={currency} disabled={isHyderabad} onChange={(event) => setCurrency(event.target.value)} className="mt-2 h-12 w-full rounded-xl border border-[#d9ded8] bg-white px-2 disabled:bg-[#eef1ec]">
                  {["USD", "EUR", "GBP", "JPY", "INR"].map((code) => <option key={code}>{code}</option>)}
                </select>
              </label>
            </div>
            {isHyderabad && <p className="-mt-3 text-xs text-[#65766d]">Hyderabad planning estimates are shown in INR. Entry fees and meals are not included.</p>}
            <fieldset>
              <legend className="mb-2 text-sm font-bold">Your interests</legend>
              <div className="flex flex-wrap gap-2">
                {["culture", "food", "nature", "hidden gems"].map((interest) => (
                  <button
                    type="button"
                    key={interest}
                    onClick={() => toggleInterest(interest)}
                    className={`rounded-full border px-3 py-2 text-xs font-bold capitalize ${interests.includes(interest) ? "border-[#cf6f45] bg-[#cf6f45] text-white" : "border-[#d9ded8] bg-white"}`}
                  >
                    {interest}
                  </button>
                ))}
              </div>
            </fieldset>
            <label className="block text-sm font-bold">Travel pace
              <select value={pace} onChange={(event) => setPace(event.target.value)} className="mt-2 h-12 w-full rounded-xl border border-[#d9ded8] bg-white px-4">
                <option value="relaxed">Relaxed</option>
                <option value="balanced">Balanced</option>
                <option value="packed">Packed</option>
              </select>
            </label>
            {error && <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}
            <button type="submit" disabled={loading} className="h-12 w-full rounded-xl bg-[#15372d] text-sm font-bold text-white transition hover:bg-[#1d4a3d] disabled:opacity-60">
              {loading ? "Building your journey..." : "Create my itinerary"}
            </button>
          </form>
        </aside>

        <div className="min-h-[650px] overflow-hidden rounded-[28px] bg-[#dfe8df]">
          {plan && selected ? (
            <div className="grid h-full lg:grid-cols-[1fr_390px]">
              <div className="relative h-[320px] lg:h-full">
                <TripMap items={mapItems} />
                <div className="absolute left-5 top-5 z-[1000] rounded-full bg-white/95 px-4 py-2 text-xs font-bold shadow">
                  {plan.destination} · {selected.days.length} days
                </div>
              </div>
              <section className="overflow-y-auto bg-[#fcfbf7] p-5">
                <div className="mb-4 flex gap-2">
                  {plan.generated_alternatives.map((alternative) => (
                    <button
                      key={alternative.id}
                      onClick={() => setSelectedId(alternative.id)}
                      className={`rounded-full px-3 py-2 text-xs font-bold ${selected.id === alternative.id ? "bg-[#15372d] text-white" : "border border-[#d9ded8] bg-white"}`}
                    >
                      {alternative.name}
                    </button>
                  ))}
                </div>
                <div className="rounded-2xl bg-[#e8eee8] p-4">
                  <div className="flex items-end justify-between">
                    <div>
                      <p className="text-xs font-bold uppercase tracking-wider text-[#78877f]">Estimated total</p>
                      <p className="mt-1 text-3xl font-semibold">{plan.currency} {selected.total_estimated_cost}</p>
                    </div>
                    <span className={`rounded-full px-3 py-1 text-xs font-bold ${selected.over_budget ? "bg-red-100 text-red-700" : "bg-[#cfdfd2] text-[#315745]"}`}>
                      {selected.feasibility_score}% feasible
                    </span>
                  </div>
                  <div className="mt-4 h-2 overflow-hidden rounded-full bg-white">
                    <div className="h-full rounded-full bg-[#cf6f45]" style={{ width: `${Math.min(selected.budget_utilization, 100)}%` }} />
                  </div>
                  <p className="mt-2 text-xs text-[#65766d]">{selected.budget_utilization}% of budget · {selected.per_person_cost} per person</p>
                </div>

                <div className="mt-5 space-y-3">
                  {selected.days.map((day) => (
                    <article key={day.day} className="rounded-2xl border border-[#e2e5df] bg-white p-4">
                      <div className="flex justify-between">
                        <div>
                          <p className="text-xs font-bold text-[#cf6f45]">DAY {day.day}</p>
                          <h2 className="mt-1 font-bold">{day.title}</h2>
                        </div>
                        <div className="text-right">
                          <p className="text-xs font-bold text-[#78877f]">{plan.currency} {day.estimated_cost}</p>
                          {day.travel_distance_km !== undefined && (
                            <p className="mt-1 text-[10px] text-[#78877f]">{day.travel_distance_km} km · until {day.estimated_end_time}</p>
                          )}
                        </div>
                      </div>
                      <div className="mt-3 space-y-3 border-l border-[#d9ded8] pl-4">
                        {day.items.map((item) => (
                          <div key={item.place.id} className="relative">
                            <span className="absolute -left-[21px] top-1 h-2 w-2 rounded-full bg-[#cf6f45]" />
                            <div className="flex items-start justify-between gap-2">
                              <div>
                                <p className="text-xs font-bold text-[#78877f]">{item.time} · {item.place.category}</p>
                                <p className="text-sm font-bold">{item.place.name}</p>
                                {item.place.cost_note && <p className="mt-1 text-[10px] text-[#78877f]">{item.place.cost_note}</p>}
                              </div>
                              {item.place.hidden_gem && <span className="rounded-full bg-[#f6e9df] px-2 py-1 text-[10px] font-bold text-[#9a5d3d]">Hidden gem</span>}
                            </div>
                          </div>
                        ))}
                      </div>
                    </article>
                  ))}
                </div>
                <button onClick={savePlan} className="mt-4 h-12 w-full rounded-xl border border-[#15372d] text-sm font-bold">
                  {saved ? "Trip saved" : "Save this itinerary"}
                </button>
                <p className="mt-3 text-[11px] leading-relaxed text-[#7a867f]">{plan.disclaimer}</p>
              </section>
            </div>
          ) : (
            <div className="relative h-full min-h-[650px] overflow-hidden bg-[linear-gradient(135deg,#b9cbbd,#dce4d5)]">
              <div className="absolute inset-0 opacity-30" style={{ backgroundImage: "radial-gradient(circle at 20% 30%, white 0 2px, transparent 3px)", backgroundSize: "34px 34px" }} />
              <div className="absolute left-1/2 top-1/2 w-[80%] -translate-x-1/2 -translate-y-1/2 text-center">
                <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#587060]">A better way to explore</p>
                <h2 className="mt-3 text-5xl font-semibold leading-[1.05] tracking-[-0.05em]">Plan less.<br />Experience more.</h2>
                <p className="mx-auto mt-5 max-w-md text-sm leading-6 text-[#587060]">Compare budget-aware routes and discover places beyond the usual checklist.</p>
              </div>
            </div>
          )}
        </div>
      </section>

      {(visiblePlaces.length > 0 || visibleRestaurants.length > 0 || (catalogKey && placesError) || restaurantsError) && (
        <section id="discover" className="mx-auto max-w-[1440px] px-6 pb-12 lg:px-10">
          {placesError && <p role="alert" className="mb-4 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{placesError}</p>}
          {visiblePlaces.length > 0 && (
            <div className="rounded-[28px] bg-[#fcfbf7] p-6 lg:p-8">
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#7d8e84]">
                {visiblePlaces.some((place) => place.source.includes("OpenStreetMap")) ? "Global mapped places" : "Curated places"}
              </p>
              <h2 className="mt-2 text-2xl font-semibold">Explore {destination}</h2>
              <p className="mt-2 text-sm text-[#65766d]">
                {visiblePlaces.some((place) => place.source.includes("OpenStreetMap"))
                  ? "Nearby mapped places from OpenStreetMap. Coverage may be incomplete; verify access, hours and ticket prices."
                  : "A curated selection, not a complete list. Map pins are approximate; check current access, hours and ticket prices before visiting."}
              </p>
              {visiblePlaces.some((place) => place.source.includes("OpenStreetMap")) && (
                <p className="mt-1 text-xs text-[#7d8e84]">
                  Data © <a className="underline" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a> (ODbL).
                </p>
              )}
              <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {visiblePlaces.map((place) => (
                  <article key={place.id} className="rounded-2xl border border-[#e2e5df] bg-white p-4">
                    <p className="text-xs font-bold text-[#cf6f45]">{place.category}</p>
                    <h3 className="mt-1 font-bold">{place.name}</h3>
                    <p className="mt-2 text-sm leading-5 text-[#65766d]">{place.description}</p>
                    {place.cost_note && <p className="mt-2 text-xs text-[#65766d]">{place.cost_note}</p>}
                    <p className="mt-2 text-[10px] text-[#7d8e84]">{place.source} · {place.latitude.toFixed(4)}, {place.longitude.toFixed(4)}</p>
                  </article>
                ))}
              </div>
            </div>
          )}
          {visibleRestaurants.length > 0 && (
            <div className="mt-5 rounded-[28px] bg-[#15372d] p-6 text-white lg:p-8">
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#b9cbbd]">Local discovery</p>
              <h2 className="mt-2 text-2xl font-semibold">
                {visibleRestaurants.some((restaurant) => restaurant.source.includes("OpenStreetMap"))
                  ? "Restaurants and cafes nearby"
                  : "Food districts to consider"}
              </h2>
              <p className="mt-2 text-sm text-[#b9cbbd]">
                {visibleRestaurants.some((restaurant) => restaurant.source.includes("OpenStreetMap"))
                  ? "Mapped business listings may be outdated. Verify that each place is open and check current prices."
                  : "These are areas, not verified individual restaurant listings."}
              </p>
              {visibleRestaurants.some((restaurant) => restaurant.source.includes("OpenStreetMap")) && (
                <p className="mt-1 text-xs text-[#b9cbbd]">
                  Data © <a className="underline" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a> (ODbL).
                </p>
              )}
              {restaurantsError && <p role="alert" className="mt-3 text-sm text-red-200">{restaurantsError}</p>}
              <div className="mt-5 grid gap-3 md:grid-cols-2">
                {visibleRestaurants.map((restaurant) => (
                  <article key={restaurant.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                    <p className="text-xs text-[#b9cbbd]">{restaurant.category} · {restaurant.estimated_cost ? `estimated ${plan?.currency ?? currency} ${restaurant.estimated_cost}` : "price not verified"}</p>
                    <h3 className="mt-1 font-bold">{restaurant.name}</h3>
                    <p className="mt-2 text-xs text-[#b9cbbd]">{restaurant.source}</p>
                  </article>
                ))}
              </div>
            </div>
          )}
        </section>
      )}

      <section id="saved" className="mx-auto max-w-[1440px] px-6 pb-12 lg:px-10">
        <div className="rounded-[28px] bg-[#fcfbf7] p-6 lg:p-8">
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#7d8e84]">My trips</p>
          <h2 className="mt-2 text-2xl font-semibold">Saved itineraries</h2>
          {savedTrips.length === 0 ? (
            <p className="mt-4 text-sm text-[#65766d]">No trips saved yet.</p>
          ) : (
            <div className="mt-5 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
              {savedTrips.map((trip) => (
                <button key={trip.trip_id} type="button" onClick={() => openSavedTrip(trip)} className="rounded-2xl border border-[#dfe4dd] bg-white p-4 text-left transition hover:border-[#cf6f45]">
                  <p className="text-xs font-bold text-[#cf6f45]">{trip.request.start_date} — {trip.request.end_date}</p>
                  <h3 className="mt-1 font-bold">{trip.request.destination}</h3>
                  <p className="mt-2 text-sm text-[#65766d]">{trip.alternative.name} · {trip.alternative.days.length} days</p>
                  <p className="mt-1 text-sm font-bold">{trip.alternative.total_estimated_cost}</p>
                </button>
              ))}
            </div>
          )}
        </div>
      </section>
    </main>
  );
}
