# Weather-Aware Truck Routing

Plans truck routes that balance forecast weather risk, load weight and travel time.

Enter an origin, destination, departure time and load weight. The app fetches three route options, samples the forecast at every checkpoint for the hour the truck is expected to arrive there, rates each checkpoint with the risk and load rules, and recommends the safest route. A corridor heatmap with a 0–48 hour slider shows how the weather develops along the trip.

**Live app:** https://truck-routing-app-b9f5.vercel.app

- **Frontend:** React 19, TypeScript, Vite, MapLibre GL (`@vis.gl/react-maplibre`)
- **Backend:** Django 6, Django REST Framework
- **Providers:** GraphHopper (routing), Photon (geocoding, with Open-Meteo geocoding as a fallback when Photon is slow or failing), Open-Meteo (weather), OpenFreeMap (base map)
- **Hosting:** Vercel for both apps; the backend runs as a Python serverless function

### Versions

| Component | Version |
|---|---|
| Python | 3.12+ (developed on 3.13) |
| Django | 6.1.4 |
| Django REST Framework | 3.18.3 |
| django-cors-headers | 4.9.0 |
| httpx | 0.29.0 |
| Node.js | 22.10+ |
| React | 19.3 |
| TypeScript | 5.9 |
| Vite | 6.4 |
| MapLibre GL | 5.24 |
| @vis.gl/react-maplibre | 8.1 |

## How it works

```
POST /api/trips/plan/
  │
  ├─ routing.py       3 route options from GraphHopper (alternative routes,
  │                   waypoint fallback when fewer than 3 come back)
  ├─ checkpoints.py   a checkpoint every 10 / 25 / 50 miles, plus the destination;
  │                   ETA from GraphHopper's per-segment travel times
  ├─ weather.py       hourly Open-Meteo forecast per 0.1° cell, batched and cached;
  │                   each checkpoint reads the hour nearest its ETA
  ├─ risk.py          wind / rain / snow thresholds, worst condition wins,
  │                   load rules can only raise the level
  └─ recommend.py     miles per risk level, weighted average risk, ranking

POST /api/trips/heatmap/
  └─ heatmap.py       corridor grid around all routes, 49 hourly frames (0–48 h
                      after departure), continuous 0–4 risk per point
```

Services are plain Python with no Django request objects. Views only validate input, call a service and serialize the result.

### Risk rules

| Condition | Low | Moderate | High | Severe | No Travel |
|---|---|---|---|---|---|
| Wind (mph) | < 25 | 25 – < 35 | 35 – < 45 | 45 – < 55 | ≥ 55 |
| Rain (in/hr) | < 0.10 | 0.10 – < 0.25 | 0.25 – < 0.50 | 0.50 – 1.00 | > 1.00 |
| Snow (in/hr) | < 0.5 | 0.5 – < 1.0 | 1.0 – < 2.0 | 2.0 – 3.0 | > 3.0 |

A value on a shared boundary goes to the higher level, except the No Travel bands for rain and snow, which the brief defines as strictly greater than 1.00 and 3.0.

Load rules, applied on top of the weather level:

- Wind ≥ 55 mph → No Travel for any load
- Wind 45–54 mph and load > 30,000 lb → No Travel
- Wind 35–44 mph and load > 40,000 lb → Severe

### Recommendation

The stretch between two checkpoints takes the worse level of its two ends. Routes are ranked by:

1. Fewest No Travel miles
2. Fewest Severe miles
3. Fewest High miles
4. Lowest average risk (mile-weighted, Low = 0 … No Travel = 4)
5. Shortest travel time

No Travel miles are ranked first so a blocked route is never preferred over a merely severe one. Miles are compared at 0.1 mi and average risk at 0.01, so rounding noise falls through to the next rule.

### Frontend performance

- The map only receives new GeoJSON when a new plan arrives. Selecting a route changes paint expressions, not data.
- The heatmap is drawn as blurred circles coloured by each grid point's own risk value. MapLibre's native heatmap layer colours by accumulated point density, which on a sparse forecast grid never reaches the colour of the actual risk, so it would disagree with the legend.
- All 49 heatmap frames come from one request and are converted to GeoJSON once. The slider calls `setData` on the MapLibre source directly, so moving it causes no network requests and no re-render of the map tree.
- Place search is debounced and every request is cancelled when superseded.

## Running locally

Requirements: Python 3.12+, Node.js 22.10+, a free [GraphHopper API key](https://www.graphhopper.com/) (no card needed).

### Backend

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate        # Windows
source .venv/bin/activate     # macOS / Linux
pip install -r requirements-dev.txt
cp .env.example .env          # set DJANGO_SECRET_KEY and GRAPHHOPPER_API_KEY
python manage.py runserver
```

Generate a secret key with:

```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:5173.

### Checks

```bash
# backend
ruff check . && black --check . && pytest

# frontend
npm run lint && npm run format:check && npm run build
```

Backend tests never touch the network: a fixture blocks real HTTP calls and every provider is faked with `httpx.MockTransport`.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health/` | Health check |
| GET | `/api/places/?q=` | Place suggestions |
| POST | `/api/trips/plan/` | Routes, checkpoints, risk, summaries, recommendation |
| POST | `/api/trips/heatmap/` | Corridor heatmap frames for 0–48 h |

Request body for both trip endpoints:

```json
{
  "origin": { "label": "Denver, Colorado", "lat": 39.7392, "lon": -104.9903 },
  "destination": { "label": "Salt Lake City, Utah", "lat": 40.7608, "lon": -111.891 },
  "departure_time": "2026-12-10T14:00:00Z",
  "load_lb": 42000,
  "checkpoint_interval_miles": 25
}
```

Provider failures return 502, rate limits 503, validation errors 400.

## Deployment

Both apps run on Vercel as two projects from the same repository.

**Backend.** Import the repository with the root directory set to `backend`. `vercel.json` serves the Django WSGI app as a Python function. Set these environment variables:

| Variable | Value |
|---|---|
| `DJANGO_SECRET_KEY` | a long random string |
| `DJANGO_DEBUG` | `False` |
| `DJANGO_ALLOWED_HOSTS` | `.vercel.app` |
| `GRAPHHOPPER_API_KEY` | your key |
| `CORS_ALLOWED_ORIGINS` | the frontend URL, e.g. `https://your-app.vercel.app` |

**Frontend.** Import the repository again with the root directory set to `frontend` and `VITE_API_BASE_URL` set to the backend URL followed by `/api`.

## Limitations

- GraphHopper's free plan routes cars, not trucks, so bridge heights and weight restrictions are not considered. A truck-aware provider would replace only `routing.py`.
- The free GraphHopper plan has daily and per-minute limits. Route options are cached for 10 minutes and forecasts for 30.
- The cache is in process memory. Serverless instances do not share it, so a cold instance calls the providers again. Redis would fix this.
- Weather is read from the nearest forecast hour and a 0.1° grid cell, which matches the resolution of the underlying models.
