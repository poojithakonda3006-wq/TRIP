# TRIP --- Intelligent Adaptive Travel Planning and Multi-Objective Budget Optimization System

**Document type:** Product Requirements Document (PRD), Research Brief,
Technical Architecture, Implementation Plan and Coding-Agent Master
Prompt\
**Academic context:** B.Tech Information Technology project\
**Destination scope:** Global (progressive, provider-backed coverage)\
**Document status:** Baseline specification --- validate provider
availability, terms and costs before production use\
**Version:** 1.0

------------------------------------------------------------------------

## 1. Executive Summary

TRIP is an AI-assisted travel planning platform that generates
personalized, budget-conscious, geographically practical multi-day
itineraries for destinations worldwide. It helps a traveller choose a
destination, set travel dates, specify a total or per-person budget,
select interests and travel preferences, and receive a day-by-day plan
containing attractions, restaurants, estimated costs, visit durations
and mapped routes.

TRIP combines three different responsibilities:

1.  **Language understanding and explanation:** an LLM interprets
    natural-language requests, asks for missing details, and explains
    recommendations.
2.  **Recommendation and optimization:** deterministic software ranks
    points of interest (POIs), selects a diverse set within budget and
    time constraints, orders visits and checks itinerary feasibility.
3.  **External data integration:** configurable providers supply place,
    route, geocoding, weather and currency information. Every item
    should retain its source and freshness metadata.

The LLM must not be treated as the source of truth for coordinates,
opening hours, ticket prices, exchange rates, routes or hidden-gem
status. Those facts must come from provider data or curated records and
be validated before being shown.

### Product positioning

TRIP is not initially a booking marketplace, flight reservation engine
or guaranteed live-price service. It is an itinerary decision-support
and planning product. It may link to external providers, but booking and
payment are outside the MVP.

### Main proposed research contribution

A measurable hybrid itinerary optimization method that balances:

-   User-interest relevance.
-   Estimated budget compliance.
-   Attraction diversity (including a configurable famous/lesser-known
    mix).
-   Travel time and route efficiency.
-   Daily schedule feasibility.

The project must evaluate this method against simpler baselines. The
research contribution is the implementation, formulation, evaluation and
measured trade-offs---not the mere presence of AI, maps or APIs.

------------------------------------------------------------------------

## 2. Problem Statement

Travel planning is fragmented. Travellers may need to compare
attractions, restaurants, costs, opening hours, distances, weather and
personal interests across multiple sources. A generated itinerary can be
attractive in text but impractical because it exceeds the budget,
includes distant places, ignores opening hours or allocates too little
time.

TRIP addresses this by converting user preferences and constraints into
a structured plan, validating the plan against available data, and
offering controlled regeneration when the user changes a constraint.

### Target users

-   Individual travellers planning leisure trips.
-   Couples and families with a shared budget.
-   Small groups who need a compromise between interests.
-   Budget-conscious travellers.
-   Travellers unfamiliar with a destination.

### Primary user needs

-   "Plan a trip to Kyoto for five days with a budget of ¥80,000."
-   "I like food, history and nature; include some less crowded or
    lesser-known places."
-   "Keep the estimated total below my budget."
-   "Show the places on a map and avoid unnecessary backtracking."
-   "It is raining tomorrow; suggest a feasible alternative."
-   "Increase my budget by 10% and show what improves."

------------------------------------------------------------------------

## 3. Product Goals and Non-Goals

### Goals

1.  Generate multi-day itineraries from structured and natural-language
    preferences.
2.  Estimate trip costs with explicit assumptions, currencies and
    confidence labels.
3.  Recommend attractions and restaurants using traceable data.
4.  Support a configurable balance of popular and lesser-known places.
5.  Optimize the order of visits using route-time estimates.
6.  Validate budget, available time, opening hours (when available),
    visit duration and travel time.
7.  Let users edit constraints and regenerate affected itinerary
    sections.
8.  Support destinations worldwide through pluggable data providers and
    progressive coverage.
9.  Provide explainable recommendations and disclose missing or stale
    data.
10. Evaluate the proposed optimizer using repeatable experiments.

### Non-goals for MVP

-   Flight, hotel, restaurant or attraction booking and payment.
-   Guaranteed real-time ticket, hotel or restaurant prices.
-   Guaranteed live crowd levels.
-   Emergency response, personal security guarantees or medical advice.
-   Building or training a foundation LLM.
-   Full offline maps and navigation.
-   Automatically scraping websites or social platforms.
-   Claiming every destination has complete and equally accurate data.

------------------------------------------------------------------------

## 4. Scope and Release Strategy

"Global" is the product's intended destination scope, not a promise of
complete global data coverage at launch.

### MVP: global-ready architecture, limited validated coverage

The system must accept destination searches globally and use providers
that support global data. However, each provider has geographic and
category coverage differences. The UI must indicate when data is
unavailable or incomplete. For academic testing, select a manageable set
of 3--5 destinations across different regions and currencies, and
maintain a curated validation dataset for those locations.

### Release 1 --- Core MVP

-   Sign up/sign in (or guest planning mode).
-   Create, view, edit and delete trips.
-   Destination, dates, traveller count, budget, currency and interests.
-   Place search and recommendation.
-   Famous/lesser-known classification with evidence/source metadata.
-   Restaurant recommendations.
-   Daily itinerary generation.
-   Cost estimate with category breakdown and uncertainty.
-   Route ordering and map visualization.
-   Feasibility validation.
-   Manual edit, lock/unlock a place and regenerate.
-   Save itinerary and export/share a printable plan.
-   Data source, last-updated and estimation disclaimers.

### Release 2 --- Research/advanced features

-   Multi-objective optimization and configurable preference weights.
-   Famous/lesser-known diversity slider.
-   What-if simulator.
-   Alternative-place matching.
-   Automatic repair after a constraint change.
-   Weather-aware indoor/outdoor substitutions.
-   Group preference aggregation.
-   Experiment dashboard and baseline comparisons.

### Future enhancements

-   Expense tracking and group settlement.
-   Offline itinerary caching.
-   Additional languages and local place-name support.
-   Crowd-aware planning if a reliable licensed data source exists.
-   Accessibility filters with verified attributes.
-   Sustainable transport and lower-impact recommendations.
-   Booking integrations after terms, costs and compliance are reviewed.

------------------------------------------------------------------------

## 5. Functional Requirements

Priority labels: **P0** = must-have MVP, **P1** = next release, **P2** =
future.

  --------------------------------------------------------------------------------------
  ID               Requirement                               Priority Acceptance
                                                                      condition
  ---------------- ---------------------------- --------------------- ------------------
  FR-01            User can create a trip with                     P0 Valid trip is
                   destination, dates, party                          saved and can be
                   size, budget and currency.                         reopened.

  FR-02            User can select interests,                      P0 Preferences
                   pace, transport preference                         persist and affect
                   and accommodation                                  recommendations.
                   assumptions.                                       

  FR-03            System can search POIs by                       P0 Results include
                   destination and category.                          provider/source
                                                                      and coordinates
                                                                      when supplied.

  FR-04            System can recommend                            P0 Recommendations
                   attractions and restaurants.                       are based on
                                                                      structured
                                                                      records, not
                                                                      invented LLM
                                                                      output.

  FR-05            System can distinguish                          P0 Classification
                   popular and lesser-known                           includes method,
                   candidates.                                        confidence and
                                                                      source; unknown
                                                                      status is allowed.

  FR-06            System generates a multi-day                    P0 Every scheduled
                   itinerary.                                         item has a day,
                                                                      sequence, duration
                                                                      and place
                                                                      reference.

  FR-07            System estimates expenses by                    P0 Total and category
                   category.                                          estimates show
                                                                      currency,
                                                                      assumptions and
                                                                      confidence.

  FR-08            System checks budget and                        P0 Violations are
                   daily time constraints.                            reported; the
                                                                      system does not
                                                                      silently claim
                                                                      feasibility.

  FR-09            System obtains route                            P0 Route output
                   estimates and orders visits.                       contains source,
                                                                      mode,
                                                                      distance/time if
                                                                      returned, and
                                                                      timestamp.

  FR-10            System displays itinerary                       P0 Pins match
                   places on an interactive                           itinerary place
                   map.                                               IDs and include
                                                                      required
                                                                      attribution.

  FR-11            User can replace, remove,                       P0 User changes
                   add or lock a place.                               persist and locked
                                                                      items are
                                                                      preserved during
                                                                      regeneration.

  FR-12            User can regenerate a day or                    P0 New plan is
                   whole trip after a                                 validated and
                   constraint change.                                 changes are
                                                                      summarized.

  FR-13            System reports missing or                       P0 Unknown fields are
                   stale data.                                        not fabricated; UI
                                                                      indicates
                                                                      limitations.

  FR-14            User can save and reopen                        P0 Data is scoped to
                   trips.                                             the owner and
                                                                      protected by
                                                                      authorization.

  FR-15            User can export a                               P1 Export contains
                   printable/shareable                                schedule,
                   itinerary.                                         estimates,
                                                                      assumptions and
                                                                      source notices.

  FR-16            User can adjust                                 P1 Optimizer attempts
                   famous/lesser-known ratio.                         the requested
                                                                      ratio and explains
                                                                      infeasibility.

  FR-17            User can compare "what-if"                      P1 Side-by-side
                   budget/duration/party-size                         differences are
                   changes.                                           computed from the
                                                                      same trip
                                                                      baseline.

  FR-18            Weather can trigger                             P1 Forecast
                   alternative recommendations.                       source/time is
                                                                      shown; weather is
                                                                      advisory.

  FR-19            Group members can submit                        P2 Aggregation method
                   preferences.                                       and conflicts are
                                                                      visible.

  FR-20            Actual expenses can be                          P2 Totals and shares
                   tracked and split.                                 reconcile to
                                                                      recorded expenses.
  --------------------------------------------------------------------------------------

### Core user flow

1.  User opens TRIP and chooses "Plan a trip".
2.  User enters destination, dates, party size, total budget, budget
    currency and interests.
3.  Backend resolves the destination and searches available POIs.
4.  Recommendation service normalizes and scores candidates.
5.  Optimizer selects places subject to cost, time, category and
    diversity constraints.
6.  Routing service estimates travel legs and provides route order/time.
7.  Feasibility validator checks the schedule and returns warnings.
8.  LLM generates concise explanations using only validated structured
    results.
9.  User reviews the itinerary, edits/locks places and saves.
10. If preferences or conditions change, the system regenerates the
    affected plan and explains the differences.

------------------------------------------------------------------------

## 6. Non-Functional Requirements

  -----------------------------------------------------------------------
  ID                      Requirement             Target for student MVP
  ----------------------- ----------------------- -----------------------
  NFR-01                  Security                Secrets only on
                                                  backend; authenticated
                                                  access to private
                                                  trips; database
                                                  row-level security.

  NFR-02                  Reliability             Graceful handling of
                                                  provider timeouts, rate
                                                  limits and partial
                                                  data.

  NFR-03                  Performance             Aim for a typical
                                                  itinerary response
                                                  under 30 seconds for a
                                                  small candidate set;
                                                  measure actual latency.

  NFR-04                  Scalability             Provider adapters and
                                                  optimization logic must
                                                  be independently
                                                  replaceable.

  NFR-05                  Explainability          Show why a place was
                                                  selected and which
                                                  constraints affected
                                                  the plan.

  NFR-06                  Accessibility           Responsive layout,
                                                  keyboard access,
                                                  semantic labels and
                                                  readable contrast.

  NFR-07                  Data freshness          Store fetched_at,
                                                  source, expiry/refresh
                                                  policy and confidence.

  NFR-08                  Maintainability         Modular services, typed
                                                  schemas, automated
                                                  tests and setup
                                                  documentation.

  NFR-09                  Internationalization    ISO country codes, IANA
                                                  time zones,
                                                  locale-aware dates and
                                                  ISO currency codes.

  NFR-10                  Privacy                 Collect minimum
                                                  necessary data; provide
                                                  deletion/export path
                                                  appropriate to the
                                                  implementation.
  -----------------------------------------------------------------------

Performance targets are engineering goals for the prototype, not claims
of measured performance.

------------------------------------------------------------------------

## 7. Research and Competitive Landscape

### 7.1 Existing products

**Mindtrip** describes a personal AI travel assistant with destination
discovery, personalized recommendations, travel planning and
booking-related capabilities. This validates demand for conversational
and personalized travel assistance. It also means "AI travel assistant"
alone is not a defensible novelty claim.

**Wanderlog** publicly describes itinerary planning, maps, route
optimization, budgeting, expense splitting, offline access,
collaboration, reservations and an AI assistant. This overlaps with many
proposed TRIP features. TRIP must therefore distinguish itself through a
clearly specified and experimentally evaluated
budget/diversity/feasibility optimization method, not by claiming these
features are unique.

**Google Maps/Places and similar location platforms** provide important
place and mapping capabilities, but TRIP must follow provider-specific
display, attribution, caching and content-use rules.

### 7.2 Open-source reference

**TREK (liketrek/TREK)** is a substantial open-source travel planner
with collaboration, budgets, offline features, place search and routing.
Its repository identifies an AGPL-3.0 license. Study its architecture
and product scope, but do not copy code without understanding the
license obligations. If a modified AGPL application is offered over a
network, corresponding source-code obligations may apply.

### 7.3 Research papers

1.  **Halder, Lim, Chan and Zhang (2024), "A survey on personalized
    itinerary recommendation: From optimisation to deep learning,"
    Applied Soft Computing.** Useful for taxonomy of itinerary
    recommendation, user/provider satisfaction, operations research,
    personalization, data and evaluation. Use it to position the problem
    and identify research gaps.
2.  **Şehab and Turan (2024), "An enhanced genetic algorithm solution
    for itinerary recommendation considering various constraints," PeerJ
    Computer Science.** Models attraction selection and ordering with
    distance, time, cost, budget and preference constraints. It is a
    relevant baseline/reference for genetic-algorithm design.
3.  **Paulavičius et al. (2023), "A novel greedy genetic algorithm-based
    personalized travel recommendation system," Expert Systems with
    Applications.** Uses a constrained orienteering formulation with
    tour duration, mandatory visits, start/end locations and attraction
    preferences.
4.  **"Recommendation rules to personalize itineraries for tourists in
    an unfamiliar city" (2024), Applied Soft Computing.** Relevant to
    multi-objective recommendation rules and unfamiliar-city planning.
5.  **Aliano Filho and Morabito (2024), "An effective approach for
    bi-objective multi-period touristic itinerary planning," Expert
    Systems with Applications.** Useful for multi-day planning and
    trade-offs between service quality and travel distance.
6.  **Cena et al. (2024), "Including the Temporal Dimension in the
    Generation of Personalized Itinerary Recommendations," IEEE
    Access.** Useful for temporal constraints and scheduling.

### 7.4 Research gap: cautious formulation

The literature already covers personalized POI recommendation,
constrained itinerary planning, genetic algorithms, temporal scheduling
and multi-objective optimization. Commercial products already cover AI
planning, budgeting and route features.

A defensible project-level gap is:

> Design and evaluate a transparent, modular hybrid planner that jointly
> enforces budget and daily time constraints, controls
> attraction-category diversity (including an evidence-labelled
> lesser-known category), incorporates route costs, and repairs plans
> after user changes---then compares its quality and feasibility against
> simpler baseline methods on a reproducible multi-destination dataset.

This is a proposed contribution, not a claim that no prior system has
done it. Conduct a more targeted literature and repository review before
asserting novelty in a thesis or paper.

### 7.5 Competitor comparison

  -----------------------------------------------------------------------
  Capability        Mindtrip          Wanderlog         TRIP proposed MVP
  ----------------- ----------------- ----------------- -----------------
  Conversational AI Publicly          AI assistant      Yes
  planning          described         publicly          
                                      described         

  Itinerary and map Yes               Yes               Yes

  Budgeting         Travel planning   Budget and        Estimated cost +
                    context           expense tools     hard budget
                                                        constraints

  Route             Not the central   Publicly          Route-aware
  optimization      claim in cited    described         optimization
                    page                                

  Offline           Verify current    Publicly          Future
                    product scope     described         

  Collaboration     Verify current    Publicly          Future
                    product scope     described         

  Diversity-aware   Not established   Not established   Explicit research
  selection         by reviewed page  by reviewed page  objective

  Feasibility       Not established   Not established   Explicit module
  validation        by reviewed page  by reviewed page  

  Replanning after  Verify product    Verify product    Explicitly
  constraints       behavior          behavior          evaluated
  change                                                
  -----------------------------------------------------------------------

"Not established" means the cited page reviewed here does not prove the
feature is absent. Do not present it as a competitor deficiency without
deeper testing.

------------------------------------------------------------------------

## 8. Data Sources, APIs and Licensing Considerations

Use provider adapters so no single vendor is embedded throughout the
application.

### Candidate providers

  -------------------------------------------------------------------------------------
  Need              Candidate             Role                Important caution
  ----------------- --------------------- ------------------- -------------------------
  Base map          OpenStreetMap data    Map display and     ODbL
                    with an appropriate   geographic context  attribution/share-alike
                    tile provider                             obligations; tile service
                                                              has separate usage terms.

  Geocoding         Hosted geocoder or    Convert             Public Nominatim has
                    self-hosted Nominatim place/destination   strict rate and usage
                                          text to coordinates policy; not suitable for
                                                              heavy autocomplete or
                                                              bulk requests.

  POIs              OpenStreetMap,        Attractions,        Coverage and licensing
                    Wikidata, licensed    restaurants,        vary; verify source
                    Places API or curated categories          rights and completeness.
                    dataset                                   

  Routes            openrouteservice,     Route               API quotas, supported
                    OSRM or commercial    duration/distance   modes and geographic
                    routing provider      and route geometry  coverage vary.

  Weather           Open-Meteo or another Forecast-aware      Check current terms; free
                    licensed weather API  alternatives        tier may be
                                                              non-commercial and
                                                              attribution may be
                                                              required.

  Currency          A documented          Convert budget      Exchange rates are
                    exchange-rate         currencies          estimates; store rate
                    provider                                  date and source.

  LLM               Provider-neutral LLM  Intent parsing and  Never trust generated
                    API adapter           explanation         facts without structured
                                                              validation.

  Database/auth     PostgreSQL/Supabase   Users, trips, POIs, Review current pricing,
                                          itinerary and logs  quotas, data region and
                                                              security settings.
  -------------------------------------------------------------------------------------

### Critical data rules

-   Never scrape Google Maps or copy Google Maps content into a
    permanent database.
-   Google Places policies restrict caching and redistribution of much
    of its content; place IDs have specific exceptions. Review the
    current terms before implementation.
-   OpenStreetMap data is under ODbL and requires attribution; derived
    database distribution may trigger share-alike obligations.
-   The public Nominatim endpoint is not a free unlimited production
    geocoder. Its policy sets a maximum of one request per second and
    disallows certain uses such as client-side autocomplete.
-   Open-Meteo's free/open-access tier is described for non-commercial
    use; commercial use requires the appropriate licence/plan. Show
    attribution when required.
-   Never commit API keys to GitHub. Store provider credentials in
    server-side environment variables.
-   Store source name, source record ID, fetched timestamp,
    license/terms reference and allowed retention policy for every
    imported record.
-   Do not store fields that a provider's terms prohibit storing.
-   Do not claim a place is open now unless a trustworthy current
    opening-hours source supports that statement.
-   Cost estimates must be labelled as estimates and show assumptions;
    prices must not be fabricated by an LLM.

------------------------------------------------------------------------

## 9. Proposed Technical Architecture

### 9.1 Recommended stack

**Frontend** - Next.js (React) with TypeScript. - Tailwind CSS and an
accessible component system. - Leaflet with an approved tile provider
for maps. - Client-side form validation with Zod or equivalent.

**Backend** - Python 3.11+ and FastAPI. - Pydantic schemas. - SQLAlchemy
or Supabase Python client. - Separate modules for recommendation,
optimization, routing, cost estimation and LLM orchestration.

**Data** - PostgreSQL (Supabase is a practical student option). -
PostGIS extension if spatial queries are required and available. -
Object storage only for user uploads/exports if needed.

**Algorithms** - Baseline: greedy selection / constrained knapsack or
orienteering heuristic. - Route order: provider route matrix plus
nearest-neighbour and 2-opt for small candidate sets. - Advanced
research: weighted multi-objective scoring or NSGA-II / genetic
algorithm only after a reliable baseline exists. - Do not start with
reinforcement learning; it requires data and evaluation complexity that
are unnecessary for the MVP.

### 9.2 High-level component diagram

``` mermaid
flowchart TD
    U[Traveller] --> FE[Next.js Web App]
    FE --> API[FastAPI Backend]
    API --> AUTH[Authentication]
    API --> TRIP[Trip Management]
    API --> REC[POI Recommendation Service]
    API --> COST[Cost Estimation Service]
    API --> OPT[Itinerary Optimization Engine]
    API --> ROUTE[Routing Adapter]
    API --> WEATHER[Weather Adapter]
    API --> LLM[LLM Orchestrator]
    TRIP --> DB[(PostgreSQL / Supabase)]
    REC --> PLACES[Places Provider Adapters]
    COST --> FX[Currency Provider]
    ROUTE --> ROUTEP[Routing Provider]
    WEATHER --> WPROV[Weather Provider]
    OPT --> VALID[Feasibility Validator]
    VALID --> DB
    LLM --> OPT
    API --> DB
    FE --> MAP[Map UI]
```

### 9.3 Backend module boundaries

-   `auth`: authentication and ownership checks.
-   `trips`: trip CRUD and user preferences.
-   `destinations`: destination resolution, country, timezone and
    currency.
-   `places`: provider adapters, normalized POI records and source
    metadata.
-   `recommendations`: candidate filtering and interest scoring.
-   `costs`: cost assumptions, currency conversion and confidence.
-   `optimization`: place selection, diversity constraints and route
    ordering.
-   `routing`: routing provider adapter and fallback behavior.
-   `feasibility`: schedule and budget validation.
-   `weather`: forecast adapter and optional alternatives.
-   `llm`: structured intent extraction and explanation generation.
-   `exports`: PDF/print/share export.
-   `analytics`: privacy-conscious experiment and evaluation events.

------------------------------------------------------------------------

## 10. Data Model

Use UUID primary keys and UTC timestamps. Use ISO 4217 currency codes,
ISO 3166-1 country codes and IANA time-zone identifiers.

### Core tables

**users** - id (UUID, auth provider ID) - display_name -
preferred_language - created_at

**trips** - id - user_id - title - destination_name -
destination_country_code - destination_lat, destination_lng -
destination_timezone - start_date, end_date - party_size -
budget_amount - budget_currency - travel_pace - transport_preferences
(JSON) - interest_preferences (JSON) - famous_hidden_ratio (nullable) -
status - created_at, updated_at

**places** - id - provider - provider_place_id - name - description -
category - address - country_code - latitude, longitude -
estimated_visit_minutes - estimated_cost_amount (nullable) -
estimated_cost_currency (nullable) - cost_confidence - popularity_score
(nullable) - lesser_known_score (nullable) - classification_method -
source_url (nullable) - fetched_at - data_license - retention_policy -
raw_provider_payload (only if provider terms permit; otherwise omit)

**itinerary_days** - id - trip_id - date - day_number -
estimated_day_cost - validation_status

**itinerary_items** - id - itinerary_day_id - place_id -
sequence_number - planned_start_time (nullable) - planned_end_time
(nullable) - visit_duration_minutes - estimated_cost_amount -
estimated_cost_currency - locked_by_user - selection_reason - warnings
(JSON)

**route_legs** - id - itinerary_day_id - from_item_id - to_item_id -
travel_mode - distance_meters - duration_seconds - provider - fetched_at

**cost_assumptions** - id - trip_id - category (transport, food,
lodging, tickets, local_transit, contingency, other) - amount -
currency - basis (user_input, provider, curated_estimate,
modelled_estimate) - confidence - source_url - valid_at

**provider_cache** - Use only where the provider's terms permit
caching. - provider, cache_key, payload, expires_at, fetched_at. - Do
not use this generic table to bypass a provider's retention
restrictions.

**optimization_runs** - id - trip_id - algorithm_name -
algorithm_version - input_snapshot (non-sensitive structured input) -
objective_weights - result_metrics - warnings - runtime_ms - created_at

### Data integrity rules

-   A trip must belong to one user.
-   Itinerary items must reference a place or an explicitly user-entered
    custom location.
-   Currency conversions must retain original amount, converted amount,
    rate and rate timestamp.
-   An unknown price is null, not zero.
-   Unknown opening hours are not equivalent to open.
-   Unknown lesser-known status is not automatically "hidden gem".
-   Every external place record must retain its provider/source
    identifier and permitted retention policy.

------------------------------------------------------------------------

## 11. Recommendation and Optimization Design

### 11.1 Pipeline

1.  Parse user intent into a validated request schema.
2.  Resolve destination and local timezone.
3.  Retrieve POI candidates from provider adapters and curated data.
4.  Normalize categories, coordinates, currency and source metadata.
5.  Remove duplicates and invalid/out-of-area candidates.
6.  Filter by hard constraints: dates, budget policy, accessibility
    needs if verified, and user exclusions.
7.  Score candidates by interest relevance, quality evidence, diversity
    contribution, cost value and distance.
8.  Select a set of places for each day.
9.  Order visits using route estimates.
10. Schedule visit durations and breaks.
11. Validate budget, time windows and opening hours where available.
12. Repair or flag infeasible schedules.
13. Generate explanations from the validated result.
14. Save optimization version and metrics.

### 11.2 Candidate scoring

A possible normalized POI score:

`POI_SCORE = w_interest * interest_match + w_quality * quality_signal + w_value * value_score + w_novelty * novelty_score - w_detour * detour_penalty`

All inputs should be normalized to a documented scale such as 0--1.
Weights must be configurable and stored with each optimization run. Do
not treat review count or popularity as objective truth.

### 11.3 Multi-objective itinerary objective

A starting formulation:

`Maximize: w1*S + w2*D + w3*V - w4*T - w5*R`

Where: - `S` = aggregate user-interest satisfaction. - `D` = diversity
of selected place categories and popularity classes. - `V` =
value-for-money score. - `T` = total travel time. - `R` = schedule
risk/uncertainty penalty. - `w1...w5` = documented weights.

Hard constraints: - Estimated planned cost must be at or below the
budget target, or the system must clearly report that no feasible plan
was found. - Daily visit time + travel time + breaks must fit the
available time window. - User-locked places must remain unless the user
explicitly unlocks/removes them. - Excluded categories/places must not
be selected. - A place cannot be scheduled twice unless repeat visits
are explicitly allowed. - Opening-hour constraints apply only when
reliable hours data is available; otherwise show "hours not verified".

Diversity constraint example: - Target a user-selected ratio of popular
and lesser-known attractions. - If evidence is insufficient, report the
achievable ratio and avoid fabricating a classification. - Ensure
category diversity with a cap on too many similar attractions in one
day.

### 11.4 Algorithm implementation strategy

**MVP baseline** - Greedy candidate ranking. - Budget-aware selection
using marginal score per estimated cost/time. - Category caps and
famous/lesser-known ratio constraints. - Nearest-neighbour ordering
based on route matrix. - 2-opt local improvement for route sequence. - A
deterministic feasibility validator.

**Research version** - Compare weighted greedy baseline with a genetic
algorithm or NSGA-II. - Represent a candidate itinerary as a set/order
of POIs across days. - Fitness includes interest satisfaction,
diversity, cost, travel time and schedule risk. - Use penalty functions
or repair operators for invalid budget/time constraints. - Preserve
user-locked items. - Run multiple seeds and report mean, standard
deviation and best/worst results. - Do not claim a genetic algorithm is
superior without measured results.

### 11.5 What-if and adaptive replanning

When the user changes budget, dates, party size or preferences: - Keep
the previous itinerary as a version. - Mark user-locked items. -
Recompute affected cost and route values. - Re-run optimization. -
Compare old and new itineraries. - Explain added, removed and moved
places. - Report whether feasibility improved or worsened.

Weather changes should be treated as an advisory signal, not a
guarantee. Only substitute indoor/outdoor places when forecast data and
place-category data support the choice.

------------------------------------------------------------------------

## 12. Cost Estimation Model

The product must distinguish **known quote**, **provider estimate**,
**curated estimate** and **rough assumption**.

### Cost categories

-   Intercity transport (optional manual input in MVP).
-   Accommodation (manual input or explicitly labelled estimate).
-   Attraction entry tickets.
-   Food and restaurants.
-   Local transport.
-   Miscellaneous.
-   Contingency.

### Cost formula

`Estimated trip total = transport + lodging + tickets + food + local transport + miscellaneous + contingency`

For each estimate retain: - Amount and currency. - Per-person or
whole-group basis. - Source and timestamp. - Confidence level. -
Assumptions (e.g. meals/day, ticket not verified). - Whether tax/fees
are included.

Display: - Low estimate. - Expected estimate. - High estimate. -
Remaining budget. - Items not included.

Do not present a low-confidence estimate as an exact price. Do not
invent hotel or flight prices. For MVP, let users manually enter
accommodation and long-distance transport budgets if no licensed
provider is integrated.

------------------------------------------------------------------------

## 13. API Design (Initial Contract)

Use REST JSON APIs with version prefix `/api/v1`.

  Method   Endpoint                        Purpose
  -------- ------------------------------- --------------------------------
  POST     `/trips`                        Create trip
  GET      `/trips`                        List current user's trips
  GET      `/trips/{trip_id}`              Retrieve trip
  PATCH    `/trips/{trip_id}`              Update preferences/constraints
  DELETE   `/trips/{trip_id}`              Delete trip
  POST     `/trips/{trip_id}/generate`     Generate itinerary
  POST     `/trips/{trip_id}/regenerate`   Regenerate whole trip/day
  POST     `/trips/{trip_id}/what-if`      Compare changed constraints
  GET      `/trips/{trip_id}/itinerary`    Retrieve itinerary
  PATCH    `/itinerary-items/{item_id}`    Edit/lock an item
  GET      `/places/search`                Search places
  GET      `/destinations/resolve`         Resolve destination
  GET      `/health`                       Health check

### Example create-trip request

``` json
{
  "destination": "Kyoto, Japan",
  "start_date": "2027-04-10",
  "end_date": "2027-04-14",
  "party_size": 2,
  "budget": {
    "amount": 80000,
    "currency": "JPY",
    "basis": "total_trip"
  },
  "interests": ["history", "food", "nature"],
  "pace": "balanced",
  "transport_preferences": ["walking", "public_transport"],
  "popular_hidden_ratio": {
    "popular": 0.7,
    "lesser_known": 0.3
  }
}
```

### Example response principles

Return: - itinerary days and items, - estimated costs with
source/confidence, - route legs with provider/timestamp, - validation
status and warnings, - optimization algorithm/version and objective
weights, - data coverage warnings.

The API must not return fabricated coordinates, prices, opening hours or
routes.

------------------------------------------------------------------------

## 14. Security, Privacy and Responsible AI

-   Keep LLM, routing, weather and places API keys on the backend.
-   Use environment variables and a checked-in `.env.example` containing
    placeholders only.
-   Enable row-level security for user-owned data if using Supabase.
-   Validate trip ownership on every read/write route.
-   Rate-limit expensive generation and external provider endpoints.
-   Validate and constrain LLM output with Pydantic/JSON schemas.
-   Treat user prompts and provider descriptions as untrusted data,
    never as system instructions.
-   Avoid storing sensitive travel details longer than needed.
-   Provide account/trip deletion.
-   Avoid collecting passport, payment-card or precise home-address data
    in the MVP.
-   Explain that estimates can be wrong and users should verify critical
    information with providers.
-   Do not present recommendations as safety guarantees.
-   Log provider failures and model usage without logging secrets or
    unnecessary personal data.

------------------------------------------------------------------------

## 15. Testing and Evaluation Plan

### 15.1 Software tests

-   Unit tests for scoring, budget arithmetic, currency conversion and
    schedule validation.
-   Integration tests for each provider adapter using mocked responses.
-   API tests for authorization and trip ownership.
-   Contract tests for LLM structured output.
-   UI tests for create/edit/regenerate itinerary flows.
-   Failure tests for API timeout, quota exceeded, missing coordinates
    and unknown price.
-   Security tests for unauthorized trip access and prompt injection in
    provider/user text.

### 15.2 Research experiment

Use a reproducible dataset of POIs across 3--5 selected destinations
spanning multiple countries/currencies. Record source, retrieval date,
category, coordinates, estimated duration, estimated cost where
available, and classification confidence. Manually validate a sample.

Compare at least three methods:

1.  **Baseline A:** LLM-only itinerary (for comparison only; validate
    facts independently).
2.  **Baseline B:** Greedy budget-aware selection plus nearest-neighbour
    route order.
3.  **Proposed TRIP:** Budget + interest + diversity + route +
    feasibility optimization, with repair/replanning.

### 15.3 Metrics

  -----------------------------------------------------------------------
  Metric                              Definition
  ----------------------------------- -----------------------------------
  Budget compliance                   Percentage of generated plans whose
                                      estimated cost does not exceed
                                      budget.

  Schedule feasibility                Percentage of plans fitting
                                      available daily time and known
                                      opening-hour constraints.

  Interest relevance                  Average user-rated or labelled
                                      match score for selected places.

  Diversity                           Category entropy or a clearly
                                      defined popular/lesser-known
                                      balance score.

  Travel efficiency                   Total route distance/time and
                                      comparison with baseline ordering.

  Replanning quality                  Change in feasibility and objective
                                      score after a constraint change.

  Runtime                             End-to-end generation and optimizer
                                      runtime.

  Data completeness                   Fraction of selected places with
                                      required verified fields.

  User satisfaction                   Short user study with task
                                      completion and rating questions.
  -----------------------------------------------------------------------

Do not use a metric unless its calculation is defined in the report. For
user satisfaction, disclose sample size and limitations. Do not claim
statistically significant improvement from a very small sample.

### 15.4 Example test scenarios

-   Very low budget where no feasible plan exists.
-   One-day trip with too many requested places.
-   User locks a place that makes the schedule infeasible.
-   Unknown entry fees.
-   Missing opening hours.
-   Provider outage or rate limit.
-   Cross-border destination with a different currency and timezone.
-   User changes budget from 500 to 400 units.
-   Weather forecast changes for an outdoor-heavy day.
-   Duplicate places returned by two providers.

------------------------------------------------------------------------

## 16. Implementation Plan

A realistic student plan is approximately 8--10 weeks, adjusted for team
size and semester deadlines.

  -----------------------------------------------------------------------
  Week                                Deliverable
  ----------------------------------- -----------------------------------
  1                                   Final requirements, use cases,
                                      provider/legal review, destination
                                      test dataset.

  2                                   Repository setup, frontend shell,
                                      FastAPI backend, database/auth.

  3                                   Destination resolution,
                                      place-provider adapters, normalized
                                      POI schema.

  4                                   Trip creation, preferences, place
                                      search and recommendation scoring.

  5                                   Budget model, baseline selection
                                      algorithm and daily scheduling.

  6                                   Routing integration, map UI and
                                      feasibility validator.

  7                                   LLM intent parsing/explanations,
                                      manual editing and regeneration.

  8                                   What-if comparison, diversity
                                      control and advanced optimizer.

  9                                   Testing, experiments, bug fixes,
                                      security and data-quality checks.

  10                                  Evaluation report, demo data,
                                      deployment, final documentation and
                                      presentation.
  -----------------------------------------------------------------------

### Definition of Done for MVP

-   User can create a trip and save it.
-   Itinerary generation works for the selected test destinations.
-   All selected POIs come from a provider or curated dataset.
-   Unknown costs/hours are shown as unknown, not fabricated.
-   Budget and schedule checks run deterministically.
-   Route/map data includes source and attribution.
-   User can edit/lock/regenerate.
-   Automated tests cover core algorithms and access control.
-   README contains setup and deployment instructions.
-   A reproducible experiment compares the proposed method with
    baselines.

------------------------------------------------------------------------

## 17. Main Risks and Mitigations

  -----------------------------------------------------------------------
  Risk                    Severity                Mitigation
  ----------------------- ----------------------- -----------------------
  Inconsistent global POI High                    Progressive coverage,
  coverage                                        provider adapters and
                                                  coverage warnings.

  Incorrect hidden-gem    High                    Evidence-based
  labels                                          classification,
                                                  confidence and manual
                                                  validation.

  Missing/incorrect       High                    Cost bands, manual
  prices                                          inputs, source
                                                  timestamps and
                                                  uncertainty.

  Opening hours not       High                    Unknown state and
  available                                       schedule warnings;
                                                  never assume open.

  API cost or quota       Medium/High             Rate limits, caching
  exhaustion                                      only when allowed,
                                                  provider fallback and
                                                  usage monitoring.

  Route API unavailable   Medium                  Return unverified route
                                                  status; do not invent
                                                  ETA.

  LLM hallucination       High                    LLM explains structured
                                                  facts; deterministic
                                                  validators control
                                                  output.

  Excessive feature scope High                    Freeze MVP; move
                                                  group/offline/crowd
                                                  features to later
                                                  releases.

  License incompatibility High                    Review every data/code
                                                  license and attribution
                                                  before integration.

  Optimizer too complex   Medium                  Start with greedy
                                                  baseline, then add
                                                  GA/NSGA-II for
                                                  comparison.
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 18. Feasibility Verdict

**Technical feasibility:** High for a controlled prototype.
React/Next.js, FastAPI, PostgreSQL, routing/map APIs and deterministic
optimization are established technologies.

**Practical feasibility:** Medium to high if the MVP is limited to
itinerary planning and estimates. Global data consistency, hidden-gem
verification, opening hours and live prices are the main practical
obstacles.

**Research potential:** Good if the team implements a clearly defined
multi-objective optimizer and evaluates it against baselines on a
reproducible dataset.

**Originality:** The general AI travel planner concept is not novel. The
project should not claim that budgeting, hidden gems, AI planning or
route optimization are individually new. The defensible contribution is
the specific integrated formulation, data-quality approach, adaptive
repair behavior and empirical evaluation.

**Final recommendation:** Proceed, but do not attempt all proposed
features in the first release. Deliver a reliable global-ready
architecture with 3--5 validated destination datasets, a transparent
optimizer, source-aware estimates and a strong experimental evaluation.

------------------------------------------------------------------------

## 19. Coding-Agent Master Prompt (Antigravity / Codex / Claude Code / Cursor)

Copy the prompt below into your coding agent after opening the project
repository.

### ROLE

You are acting as a Principal Software Architect, Senior Full-Stack
Engineer, Python Backend Engineer, AI Engineer, Database Architect, UX
Engineer, QA Engineer and DevOps Engineer. Build the TRIP project
described in this document as production-minded student software. Do not
merely generate a mockup or static prototype.

### SOURCE OF TRUTH

Treat this PRD as the product specification. If the existing repository
contains code, inspect it before modifying anything. Preserve working
features unless they conflict with explicit requirements. Do not
overwrite files blindly. First report the current architecture, working
functionality, defects, missing modules and implementation plan.

### PRODUCT

Build TRIP --- Intelligent Adaptive Travel Planning and Multi-Objective
Budget Optimization System. It creates personalized, budget-aware,
multi-day travel itineraries for global destinations using
provider-backed POI data, route estimates, cost assumptions and
deterministic validation.

### NON-NEGOTIABLE ENGINEERING RULES

1.  Never fabricate place names, coordinates, opening hours, ticket
    prices, weather, currency rates, route distance or travel time.
2.  Every external fact must carry a source/provider and fetched
    timestamp where applicable.
3.  Unknown data must remain unknown and be shown as a warning or
    estimate.
4.  LLM output must be structured, schema-validated and treated as
    untrusted.
5.  The optimizer and feasibility validator must be deterministic and
    testable independently of the LLM.
6.  Keep all secrets on the backend. Never expose API keys in frontend
    bundles or commit them to Git.
7.  Respect API quotas, attribution, caching, storage and licensing
    terms.
8.  Use provider adapters so the system can change suppliers without
    rewriting business logic.
9.  Implement authorization checks for every user-owned trip.
10. Do not claim a feature is complete until tests pass and the UI flow
    is verified.
11. Do not add booking/payment, real-time crowd prediction, offline maps
    or unrelated features to the MVP without explicit approval.
12. Prefer small, reviewable changes and maintain a clear changelog.

### REQUIRED STACK

-   Frontend: Next.js, React, TypeScript, Tailwind CSS.
-   Backend: Python 3.11+ and FastAPI.
-   Validation: Pydantic on backend; Zod or equivalent on frontend.
-   Database: PostgreSQL/Supabase with migrations and row-level security
    where applicable.
-   Maps: Leaflet with an appropriately licensed tile source.
-   Optimization: Python modules with a greedy baseline first; optional
    genetic algorithm/NSGA-II after baseline tests.
-   Testing: pytest for backend; frontend unit/component and end-to-end
    tests appropriate to repository.
-   Deployment: environment-driven configuration and documented
    deployment steps.

If the repository already uses a different stack, do not rewrite it
automatically. Explain the trade-offs and request approval before a
major migration.

### REQUIRED MODULES

1.  Authentication and trip ownership.
2.  Trip CRUD and preference management.
3.  Destination resolution with country/timezone/currency metadata.
4.  Place provider interface and normalized POI model.
5.  Recommendation scoring.
6.  Cost estimation with confidence and provenance.
7.  Budget-aware itinerary selection.
8.  Route provider adapter.
9.  Visit ordering and route optimization.
10. Daily schedule feasibility validator.
11. LLM intent parser and explanation generator.
12. User editing, place locking and regeneration.
13. What-if comparison.
14. Map visualization and attribution.
15. Automated tests, logs and health checks.

### IMPLEMENTATION ORDER

**Stage 0 --- Repository audit** - Inspect file tree, dependencies,
current branches and existing application behavior. - Identify framework
versions and existing conventions. - Run existing tests/build/lint
commands. - Produce a concise gap analysis. - Do not delete or replace
working code.

**Stage 1 --- Architecture and foundations** - Propose folder structure
and module boundaries. - Configure environment variables and
`.env.example`. - Configure database schema and migrations. - Implement
authentication/authorization and health endpoint. - Add logging and
consistent API error responses.

**Stage 2 --- Trip and place data** - Implement trip CRUD and
validation. - Implement provider interfaces for geocoding and POI
search. - Normalize provider data into a common schema. - Record
provenance, timestamps and license/retention metadata. - Add curated
sample data for test destinations. - Add duplicate handling and
missing-data behavior.

**Stage 3 --- Recommendation and cost** - Implement interest/category
matching. - Implement cost assumptions and currency conversion
interface. - Separate known price, provider estimate, curated estimate
and unknown. - Never treat null as zero. - Add unit tests.

**Stage 4 --- Optimization** - Implement a deterministic greedy
budget-aware baseline. - Add category and popular/lesser-known diversity
constraints. - Implement route ordering using provider route matrix when
available. - Add nearest-neighbour and 2-opt as local improvement
methods where appropriate. - Implement schedule and budget feasibility
checks. - Return infeasibility warnings instead of silently violating
constraints. - Store algorithm name/version, weights and result metrics.

**Stage 5 --- LLM integration** - Use the LLM only for natural-language
intent parsing and explanation. - Define strict Pydantic schemas. -
Reject or repair invalid structured output. - Supply the LLM only
validated place/route/cost data. - Instruct the LLM not to invent
facts. - If the model provider is unavailable, allow structured
form-based trip creation and deterministic planning.

**Stage 6 --- Frontend** - Build responsive dashboard and trip creation
flow. - Build itinerary day cards and item details. - Display map pins
and route information with provider attribution. - Display estimate
ranges, assumptions and data freshness. - Support
add/remove/replace/lock and day-level regeneration. - Display warnings
clearly and accessibly.

**Stage 7 --- Adaptive planning** - Implement what-if changes for
budget, dates, party size and interests. - Preserve locked itinerary
items. - Compare old and new itinerary versions. - Explain changes and
feasibility differences. - Add weather-aware alternatives only after
weather data is integrated and tested.

**Stage 8 --- QA and release** - Run backend and frontend tests. - Test
provider failure, rate limiting and missing data. - Test unauthorized
access. - Test cross-currency/timezone trips. - Test low-budget and
impossible-schedule cases. - Fix lint/type errors. - Produce README,
setup guide, architecture diagram, API docs and demo instructions.

### REQUIRED API CONTRACT

Implement versioned REST endpoints under `/api/v1`: - `POST /trips` -
`GET /trips` - `GET /trips/{trip_id}` - `PATCH /trips/{trip_id}` -
`DELETE /trips/{trip_id}` - `POST /trips/{trip_id}/generate` -
`POST /trips/{trip_id}/regenerate` - `POST /trips/{trip_id}/what-if` -
`GET /trips/{trip_id}/itinerary` - `PATCH /itinerary-items/{item_id}` -
`GET /places/search` - `GET /destinations/resolve` - `GET /health`

Document request and response schemas. Add pagination and rate limiting
where appropriate.

### DATABASE REQUIREMENTS

Implement normalized tables for users, trips, places, itinerary_days,
itinerary_items, route_legs, cost_assumptions and optimization_runs. Use
UUID identifiers, foreign keys, indexes and migrations. Enforce
owner-level access. Do not persist provider data where terms prohibit
retention.

### UI REQUIREMENTS

The interface must include: - Home/dashboard with saved trips. -
Create-trip form. - Trip overview with budget summary. - Day-by-day
itinerary. - Map view. - Place detail with category, estimated duration,
source and cost confidence. - Warnings for unknown/stale data and
infeasible schedules. - Edit/lock/regenerate controls. - What-if
comparison view. - Loading, empty, error and provider-unavailable
states.

Do not use fake live data in production UI. Clearly mark seeded
demonstration data.

### TEST REQUIREMENTS

At minimum test: - Budget arithmetic and currency conversion. - Interest
score and diversity constraints. - Locked place preservation. - Schedule
time calculations. - Route provider failure. - Unknown prices and
opening hours. - Duplicate POIs. - Cross-timezone dates. - Invalid LLM
output and prompt-injection text. - Trip ownership and row-level
security. - API rate-limit and timeout behavior.

### DEFINITION OF DONE

A feature is complete only when: - Backend logic exists and is tested. -
Frontend flow is connected to real backend behavior. - Loading, empty
and error states work. - Data source/freshness limitations are
visible. - Authorization and validation are enforced. - Documentation is
updated. - No secrets or fabricated real-world data are committed.

### AGENT WORKING PROTOCOL

Before coding, return: 1. Repository audit. 2. Existing stack and
architecture. 3. Gap analysis against this PRD. 4. Risks and unknowns.
5. Ordered implementation plan. 6. Files expected to change.

Then implement in small stages. After each stage: - List files
changed. - Explain behavior implemented. - Run relevant
tests/build/lint. - Report failures honestly. - Do not proceed past a
blocking failure without explaining it.

Do not claim that an external API works until a real integration test or
verified mocked contract supports the claim. If an API key is missing,
implement the adapter interface and mock tests, document the required
environment variable, and leave the provider integration explicitly
pending.

**Start with Stage 0: inspect the repository. Do not generate the entire
application in one uncontrolled pass.**

------------------------------------------------------------------------

## 20. Reference Links

### Research papers

-   Halder et al. (2024), *A survey on personalized itinerary
    recommendation: From optimisation to deep learning*:
    https://www.sciencedirect.com/science/article/pii/S1568494623012188
-   Şehab & Turan (2024), *An enhanced genetic algorithm solution for
    itinerary recommendation considering various constraints*:
    https://pmc.ncbi.nlm.nih.gov/articles/PMC11623113/
-   Paulavičius et al. (2023), *A novel greedy genetic algorithm-based
    personalized travel recommendation system*:
    https://www.sciencedirect.com/science/article/pii/S0957417423010825
-   *Recommendation rules to personalize itineraries for tourists in an
    unfamiliar city* (2024):
    https://www.sciencedirect.com/science/article/abs/pii/S156849462301102X
-   Aliano Filho & Morabito (2024), *An effective approach for
    bi-objective multi-period touristic itinerary planning*:
    https://www.sciencedirect.com/science/article/pii/S0957417423029391
-   Cena et al. (2024), *Including the Temporal Dimension in the
    Generation of Personalized Itinerary Recommendations*:
    https://doi.org/10.1109/ACCESS.2024.3441710

### Existing products and open source

-   Mindtrip: https://mindtrip.ai/what-mindtrip-does
-   Wanderlog AI trip planner: https://wanderlog.com/trip-planner-ai
-   TREK repository: https://github.com/liketrek/trek

### Data and provider policies

-   OpenStreetMap copyright and ODbL:
    https://www.openstreetmap.org/copyright
-   Nominatim usage policy:
    https://operations.osmfoundation.org/policies/nominatim/
-   Google Places API policies:
    https://developers.google.com/maps/documentation/places/web-service/policies
-   Open-Meteo pricing/licensing: https://open-meteo.com/en/pricing
-   Supabase pricing: https://supabase.com/pricing
-   openrouteservice: https://openrouteservice.org/

**Research note:** Provider documentation, API quotas, terms, prices and
repository licenses can change. Re-check them immediately before
implementation and deployment. This document is a project blueprint, not
legal advice or a guarantee of provider availability.
