# Milestones

Time cap: 16 hours total. Each milestone ends with working, committed code.

Hosting: React on Vercel, Django on Render or Railway. No Docker.

---

## M0 — Repository setup (0.5h)

- `git init`, `.gitignore`, `.env.example`, README skeleton
- `backend/` and `frontend/` folders
- Linters: ruff + black (Python), ESLint + Prettier (TypeScript)

**Done when:** both folders exist, linters run clean, first commit pushed.

---

## M1 — Risk engine (1.5h)

Stories: US-8, US-9

- `backend/routing/services/risk.py`
- `RiskLevel` enum: LOW, MODERATE, HIGH, SEVERE, NO_TRAVEL
- Classify wind, rain and snow separately; the worst one wins
- Apply load rules on top of the wind rating
- Pure functions, no I/O

**Done when:** unit tests cover every threshold boundary and every load rule.

---

## M2 — Recommendation logic (1h)

Stories: US-10, US-11

- `backend/routing/services/recommend.py`
- Route summary: distance, duration, miles per risk level, average risk
- Sort by: Severe miles → High miles → average risk → duration
- No Travel handling: count No Travel miles ahead of Severe miles

**Done when:** tests cover each tie-break step.

---

## M3 — Geocoding and routing (2h)

Stories: US-1, US-4

- `geocoding.py`: address → coordinates
- `routing.py`: 3 route options (OpenRouteService alternatives, or OSRM/Mapbox)
- Normalize the provider response into internal dataclasses
- Timeouts, error handling, response caching

**Done when:** one service call returns 3 normalized routes for a real origin/destination pair.

---

## M4 — Checkpoints and ETAs (1.5h)

Stories: US-5, US-6

- `checkpoints.py`: walk the route geometry and place a point every 10 / 25 / 50 miles
- ETA per checkpoint from departure time plus the provider's duration along the route
- Always include origin and destination

**Done when:** tests pass on a known geometry with expected checkpoint count and ETAs.

---

## M5 — Weather and the plan endpoint (2h)

Stories: US-7, US-10

- `weather.py`: hourly forecast (Open-Meteo), wind / rain / snow at each checkpoint's ETA hour
- Concurrent fetches with a thread pool, not one call at a time
- Weather cache keyed by rounded coordinates and hour
- `POST /api/trips/plan` returns routes, checkpoints, risk, summaries and the recommended route id

**Done when:** the endpoint returns a full plan in a few seconds for a ~500-mile trip.

---

## M6 — Heatmap endpoint (1.5h)

Stories: US-15, US-16

- Corridor grid: points sampled along all routes, deduplicated
- One request returns all 0–48h hourly frames, so the frontend never refetches when the slider moves
- Compact response: shared point list plus a risk-value array per hour

**Done when:** `GET /api/trips/heatmap` returns 49 frames for a planned trip.

---

## M7 — Frontend foundation and trip form (1.5h)

Stories: US-1, US-2, US-3

- Vite + React + TypeScript
- `types/`, `api/`, `hooks/` and `constants/` in place
- `TripForm`: origin, destination, departure, load weight, checkpoint interval
- `useTripPlan` hook: loading, error and data state

**Done when:** submitting the form fetches and logs a plan with no extra renders.

---

## M8 — Map, routes, checkpoints, summaries (2h)

Stories: US-12, US-13, US-14

- MapLibre GL via `react-map-gl`
- Routes as line layers; recommended route highlighted
- Checkpoints colored by risk; popup with ETA, weather and risk
- `RouteSummary` cards; selecting a card highlights its route

**Done when:** all 3 routes render, and selecting a route does not re-render the map component tree.

---

## M9 — Heatmap and forecast slider (1.5h)

Stories: US-15, US-16

- Native MapLibre heatmap layer (WebGL)
- Frames precomputed once with `useMemo`; the slider swaps source data only
- Slider updates are cheap: `setData` on the source, no React re-render of the map

**Done when:** dragging the slider from 0 to 48 is smooth, with no network requests.

---

## M10 — Deploy, README, Loom (1h)

Story: US-17

- Backend to Render/Railway, frontend to Vercel, environment variables set
- README: setup, architecture, risk rules, recommendation order, trade-offs
- Loom walkthrough (5–10 min)

**Done when:** the hosted link works from a cold start and all three links are ready to submit.

---

## Budget

| Milestone | Hours |
|---|---|
| M0 | 0.5 |
| M1 | 1.5 |
| M2 | 1 |
| M3 | 2 |
| M4 | 1.5 |
| M5 | 2 |
| M6 | 1.5 |
| M7 | 1.5 |
| M8 | 2 |
| M9 | 1.5 |
| M10 | 1 |
| **Total** | **16** |
