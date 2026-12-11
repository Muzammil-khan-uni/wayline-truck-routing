# Wayline · Weather-aware truck routing

A React + Django trip planner for the Spotter assessment. Compare three route candidates, inspect forecast conditions at the truck’s ETA, and explore weather across the corridor over 48 hours. The Denver–Cheyenne demo uses illustrative routes and synthetic weather with a real shaded-relief basemap. After installing dependencies, it works offline.

## Deployment options

For a Railway deployment with live providers, use the [Railway setup and verification guide](docs/RAILWAY.md). The same source can still be deployed with the Render Blueprint below.

## Deploy on Render for assessment

Use the [Render guide](docs/DEPLOYMENT.md) with the root [Blueprint](render.yaml). It creates a single Free web service with live providers and password access. The deployment form asks for a TomTom key and a separate reviewer password. The app uses the username `wayline`. Keep both secrets out of Git. A public health probe at `/healthz/` checks availability without calling providers.

The default local mode is still the Denver–Cheyenne demo. A source checkout requires a frontend build before the one-process launcher can start.

## Quick start from GitHub

For a source checkout, open a terminal in the repository root. Build the React frontend first, then start the local demo. These commands use Python 3.11 on Windows. On macOS or Linux use `python3.12 start.py` for the last command.

```powershell
npm.cmd --prefix frontend ci --include=dev
npm.cmd --prefix frontend run build
py -3.11 start.py
```

Use `npm` in place of `npm.cmd` on macOS and Linux. The app opens at [127.0.0.1:8080](http://127.0.0.1:8080/). No provider key is needed for the demo. To use live providers, see the setup below.

## Run the prebuilt release ZIP

Extract the ZIP and open PowerShell in the `wayline` folder that contains `start.py`. With Python 3.11 installed, run one command.

```powershell
py -3.11 start.py
```

The launcher creates or reuses the project’s `.venv`, installs pinned Python packages and opens [Wayline](http://127.0.0.1:8080/) in your browser. The prepared release ZIP contains the compiled React app. GitHub’s source ZIP requires the build steps above. The first install needs internet access. The demo works offline after that. The first result should recommend **Foothills route** and show **Eastern plains route** as blocked.

Press Ctrl+C to stop. Use `--port 8081` if port 8080 is busy, or `--no-browser` to open the page yourself. Python 3.12 also works. On macOS or Linux use `python3.12 start.py`. A Git checkout omits the compiled bundle, so run `npm ci` and `npm run build` in `frontend` first.

To reuse a trusted settings file from a previous installation, pass its path with `--env-file`. Replace the example path with your local path. The launcher leaves the file where it is.

```powershell
py -3.11 start.py --env-file "C:\path\to\previous\wayline\backend\.env"
```

With no external settings file, the app reads `backend/.env` if present. Process environment variables take precedence. A clean release defaults to demo. See the [deployment guide](docs/DEPLOYMENT.md) for optional hosting.

## Development on Windows

Use Python 3.11 or 3.12 and Node.js 22.12+ or 24. The Windows live run used Python 3.11.9. Substitute `py -3.12` in the environment command if you use 3.12. Open PowerShell inside the extracted `wayline` folder. Two terminals serve the API and frontend. The demo needs no credentials, account, migrations or database.

**Terminal 1 · Django**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if (!(Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
.\.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8000
```

**Terminal 2 · React**

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open [the local planner](http://localhost:5173). Vite forwards `/api` to Django. Stop each process with Ctrl+C. Keep your existing `.env` when repeating setup. The packaged ZIP also contains the verified production build in `frontend/dist`.

On Linux or macOS, create the environment with `python3.12 -m venv .venv`, install using `.venv/bin/python -m pip install -r backend/requirements.txt`, and start Django with `.venv/bin/python backend/manage.py runserver 127.0.0.1:8000`. The npm commands are identical.

## Reviewer walkthrough

1. Open the planner. The initial demo analyzes Denver, CO → Cheyenne, WY, **December 10, 2026 at 9:00 AM America/Denver**, **36,000 lb**, every **25 mi**. Demo weather is relative to a fixed fixture clock. Selecting a departure outside fixture coverage yields Unknown readings.
2. Compare the three cards. Foothills takes 35 minutes longer than Interstate. Both have zero Severe miles. Foothills wins on the next criterion, with zero High miles versus 50. Eastern plains has a No Travel checkpoint at mile 50.
3. Select Interstate, expand **Risk mileage**, and open the mile 50 checkpoint. See the wind, rain, snowfall, valid times and per-hazard classification. The small colored strip on each card follows the trip from origin to destination and uses the actual length of each interval.
4. Move the timeline to +12 h and +48 h, toggle the risk layer, zoom and fit the routes. The colored polygons show one common forecast time across the corridor. Checkpoint ETAs, eligibility and selection remain attached to the submitted trip.
5. Set **41,000 lb** and **10 mi**, then analyze again. Until submission, the snapshot below the map identifies the previous inputs. Open *Demo scenario* for incomplete coverage, two returned routes, or an empty routing response. Demo place search also supports reversing the trip.

| Default route | Miles | Travel time | Arrival (MST) | Forecast result |
|---|---:|---:|---:|---|
| Foothills | 115.9 | 2 h 31 m | 11:31 AM | Recommended · all sampled mileage Low |
| Interstate | 106.4 | 1 h 56 m | 10:56 AM | Eligible · 50.0 High miles |
| Eastern plains | 108.8 | 2 h 18 m | 11:18 AM | Blocked · 50.0 No Travel miles |

## Architecture

| Location | Responsibility |
|---|---|
| `backend/planner/views.py` | DRF endpoints and field validation, including zone and UTC offset consistency |
| `providers.py`, `demo.py`, `live.py` | Shared provider interface and normalization of routes, places and hourly forecasts |
| `geometry.py`, `weather.py` | Distance reconciliation, checkpoint interpolation, ETA, unit conversion and forecast-period selection |
| `risk.py`, `analysis.py` | Per-hazard explanations, load overrides, interval mileage, eligibility and lexicographic ranking |
| `corridor.py` | Buffered route union, clipped cells and sample coordinates |
| `frontend/src/` | React/TypeScript form, local-time resolution, comparison cards, checkpoint list and Leaflet map |
| `backend/planner/fixtures/`, `backend/planner/tests/`, `tests/` | Deterministic fixture, domain and API checks, browser acceptance tests |

Django owns every score. React sends resolved coordinates and an offset-bearing departure, then renders the submitted analysis. A checkpoint has one UTC ETA. A corridor frame has one UTC time shared by every cell. Precomputing 49 small arrays avoids asynchronous slider races. The analysis object lives in the browser for the current session.

## Risk and mileage conventions

| Hazard | Low | Moderate | High | Severe | No Travel |
|---|---:|---:|---:|---:|---:|
| Sustained wind (mph) | <25 | [25,35) | [35,45) | [45,55) | ≥55 |
| Liquid rain (in/h) | <0.10 | [0.10,0.25) | [0.25,0.50) | [0.50,1.00] | >1.00 |
| Snowfall depth (in/h) | <0.5 | [0.5,1) | [1,2) | [2,3] | >3 |

A square bracket includes the boundary. An ordinary parenthesis excludes it. Overlapping rain and snow bands in the PDF use the higher category, with strict upper No Travel cutoffs. Load over 30,000 lb turns wind in [45,55) into No Travel. Load over 40,000 lb turns wind in [35,45) into Severe. Exact load cutoffs keep the ordinary category. All comparisons use unrounded values.

The highest known hazard controls a complete checkpoint. Missing data produces Unknown unless a known No Travel hazard already blocks travel. Each interval takes the worse endpoint, with No Travel first and Unknown second. Mileage totals are exclusive, include the final partial interval, and must reconcile to provider distance within **0.0000001 mi**. Distance-weighted average risk uses Low 0, Moderate 1, High 2, Severe 3. It is calculated only for eligible routes.

Candidates sort by Severe miles, High miles, average risk, provider duration, then stable route ID. A route requires complete coverage and zero No Travel checkpoints. Blocked and incomplete routes remain visible. Distances and risks are estimates between sampled positions. Weather between checkpoints, temporary closures, and vehicle-specific limitations can affect trip suitability.

## Provider choices and constraints

| Service | Choice and behavior |
|---|---|
| Routing | TomTom Calculate Route v1 supports a truck profile, a departure instant and a polyline with progress anchors. One call requests two alternatives in addition to the primary. The adapter requests commercial truck access. It supplies no height, width, length, axle weight, gross mass or hazmat classification. Cargo load is used only for the weather rules. The standard OSRM driving demo lacks a configurable per-trip truck profile. TomTom coverage and actual alternatives vary by region. [TomTom routing](https://docs.tomtom.com/routing-api/documentation/tomtom-maps/v1/calculate-route) · [OSRM profiles](https://project-osrm.org/docs/v5.24.0/api/) |
| Places | Open-Meteo geocoding searches GeoNames cities or postal codes worldwide and returns latitude, longitude, administrative names and an IANA zone when available. The app asks the driver to select one of up to six matches. Two characters trigger a search, and three or more allow fuzzy matching. UTC is the fallback and the zone can be changed. [Geocoding](https://open-meteo.com/en/docs/geocoding-api) |
| Weather | Open-Meteo supplies a multi-coordinate hourly series. The adapter requests the previous UTC day plus seven forecast days. The public API can expose up to 16 days depending on model availability. Instantaneous 10 m wind is sampled at the latest hour at or before ETA. Rain, convective showers and snowfall use the **preceding** hour, interpreted as (start, end]. Liquid rain combines rain and showers in mm divided by 25.4. Snowfall depth uses cm divided by 2.54. These one-hour accumulations yield average in/h rates. Nulls, absent fields, invalid units and out-of-window values remain Unknown. The API supplies retrieval time here. [Hourly definitions](https://open-meteo.com/en/docs) |
| Map | Leaflet Canvas draws candidates, checkpoints and clipped risk cells. Live mode uses global OpenStreetMap standard raster tiles with visible attribution, normal HTTP caching and no bulk prefetch. No browser map token is needed. Demo mode bundles a locally shaded Mapzen Terrain Tiles raster for the Front Range, illustrative polylines and place labels. [Leaflet](https://leafletjs.com/reference-1.9.4.html) · [OSM policy](https://operations.osmfoundation.org/policies/tiles/) · [Terrain sources](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) |

### Sampling, limits and quota controls

- WGS84 coordinates use GeoJSON longitude first. The backend measures polyline segment lengths with Haversine distance. Provider progress anchors give cumulative distance and elapsed seconds. Between anchors it interpolates positions by measured geometry length and time by provider distance. A total-only response uses proportional timing, labeled in the UI. The final checkpoint uses the exact provider duration.
- Each candidate is limited to 500 miles, 50,000 vertices and latitudes within ±80°. Date-line crossings exceed this regional projection. Cargo range is 0–200,000 lb. Identical geometries are deduplicated at five decimal places. Zero, one and two returned alternatives are valid outcomes.
- The corridor uses a local equirectangular projection at its center latitude, a 250 m geometry simplification and a nominal 12 km buffer. Up to 48 grid rectangles are intersected with the buffered union. Each cell uses one spatial sample inside its clipped boundary. The worst possible analysis requests at most 201 distinct sample locations (153 checkpoints plus 48 cells). The default fixture uses 37 cells.
- Weather requests group 20 positions, with at most two simultaneous batches per analysis. Identical coordinates within five decimals share a series. A per-process Django cache reuses successful Open-Meteo series for 15 minutes, and the domain rejects a retrieval older than two hours. Reference time is the fixed demo instant or the live analysis hour. The +48 h frame is inclusive. A provider model run issue time is unavailable through this integration.
- Per upstream attempt the connect timeout is 4 s and read timeout is 9 s. HTTP 502/503 permit one retry. Other failures return an actionable error or partial weather result. DRF limits analyses to six and place searches to 45 per minute per client. Geocoding is debounced. Multiple locations can count separately toward upstream quotas. A cache or batch does not guarantee a single billable call.
- Open-Meteo public access is for noncommercial use, with published limits below 600/minute, 5,000/hour and 10,000/day. Use an appropriate plan for a commercial deployment. Data are attributed under CC BY 4.0. Conversion, spatial sampling and risk classes are application-derived. TomTom quotas depend on the account. [Terms](https://open-meteo.com/en/terms) · [Data licence](https://open-meteo.com/en/licence)

## Live mode

Edit `backend/.env` and set `WAYLINE_MODE=live`, `TOMTOM_KEY` and a random `DJANGO_SECRET_KEY`. A commercial Open-Meteo subscription can use `OPEN_METEO_KEY`. Restart Django, reload the planner, select places and choose a future departure. The app keeps live provider errors visible. To return to the fixture, set `WAYLINE_MODE=demo` and restart.

```powershell
.\.venv\Scripts\python.exe backend\manage.py smoke_live --providers-only
.\.venv\Scripts\python.exe backend\manage.py smoke_live
```

The first command checks two named cities and their current forecast intervals. The second also requests real truck alternatives and corridor weather. The December 10 Windows test exercised geocoding, hourly weather, authenticated TomTom truck routing, and the local live browser workflow. The CLI trip and the separate browser trip had different departure times. See the [verification report](docs/VERIFICATION.pdf) for observed results. A fresh installation starts in demo mode and needs the operator’s own credentials to repeat live analysis.

## Tests, API and deployment

```powershell
.\.venv\Scripts\python.exe backend\manage.py test planner.tests --pythonpath backend
Set-Location frontend
npm.cmd run build
Set-Location ..
.\.venv\Scripts\python.exe -m pip install -r tests\requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe tests\browser_checks.py
```

Stop any development server using port 8000 before the browser tests. They use ports 8000 and 4183 for Django and Vite preview, plus 4184 for a separate Waitress release check. `WAYLINE_CHROMIUM` can point to an installed Chromium executable. Python and Node package installation need network access once.

[API contract and errors](docs/API.md) · [Build and deployment guide](docs/DEPLOYMENT.md) · [Assessment verification](docs/VERIFICATION.md)
