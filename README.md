<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&amp;color=0:0f172a,100:f59e0b&amp;height=220&amp;section=header&amp;text=Wayline&amp;fontSize=64&amp;fontColor=ffffff&amp;animation=fadeIn&amp;fontAlignY=36&amp;desc=Weather-aware%20truck%20routing%20for%20safer%20trip%20planning&amp;descAlignY=58&amp;descSize=17" width="100%"/>

<br/>

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&amp;weight=600&amp;size=22&amp;duration=2800&amp;pause=900&amp;color=F59E0B&amp;center=true&amp;vCenter=true&amp;width=720&amp;lines=Compare+three+route+candidates;Forecast+conditions+at+the+truck%27s+ETA;Explore+corridor+weather+over+48+hours;React+%2B+TypeScript+%2B+Django+REST+Framework" alt="Typing SVG" />

<br/><br/>

<img src="docs/assets/wayline-route.svg" alt="Animated comparison of Foothills, Interstate and Eastern plains routes between Denver and Cheyenne" width="100%"/>

<br/>

[![Python](https://img.shields.io/badge/Python-3.11_%7C_3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](#)
[![Django](https://img.shields.io/badge/Django-REST_Framework-092E20?style=for-the-badge&logo=django&logoColor=white)](#)
[![React](https://img.shields.io/badge/React-TypeScript-61DAFB?style=for-the-badge&logo=react&logoColor=black)](#)
[![Leaflet](https://img.shields.io/badge/Map-Leaflet-199900?style=for-the-badge&logo=leaflet&logoColor=white)](#)
[![Node](https://img.shields.io/badge/Node-22.12%2B_%7C_24-339933?style=for-the-badge&logo=nodedotjs&logoColor=white)](#)

[![TomTom](https://img.shields.io/badge/Routing-TomTom_Truck-DF1B12?style=flat-square)](#live-mode)
[![Open-Meteo](https://img.shields.io/badge/Weather-Open--Meteo-FF6A00?style=flat-square)](#live-mode)
[![Playwright](https://img.shields.io/badge/E2E-Playwright-2EAD33?style=flat-square&logo=playwright&logoColor=white)](#tests)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?style=flat-square&logo=docker&logoColor=white)](#deployment)
[![Render](https://img.shields.io/badge/Deploy-Render_%7C_Railway-46E3B7?style=flat-square)](#deployment)
[![Works Offline](https://img.shields.io/badge/Demo-Works_offline-success?style=flat-square)](#quick-start)

</div>

<br/>

## 📖 Table of Contents

<details open>
<summary>Click to expand</summary>

- [✨ Overview](#-overview)
- [🚀 Features](#-features)
- [⚡ Quick Start](#-quick-start)
- [🧭 Reviewer Walkthrough](#-reviewer-walkthrough)
- [🏗️ Architecture](#️-architecture)
- [🌦️ Risk and Mileage Conventions](#️-risk-and-mileage-conventions)
- [🔌 Providers and Constraints](#-providers-and-constraints)
- [📡 Live Mode](#-live-mode)
- [🧑‍💻 Development](#-development)
- [🧪 Tests](#-tests)
- [☁️ Deployment](#️-deployment)
- [📁 Project Structure](#-project-structure)
- [🗺️ Roadmap](#️-roadmap)
- [🤝 Contributing](#-contributing)
- [📬 Contact](#-contact)

</details>

---

## ✨ Overview

> **Wayline** is a React and Django trip planner built for the Spotter assessment. It compares three route candidates for a truck, reads the forecast at the moment the truck is expected to pass each checkpoint, and lets you scrub weather across the whole corridor over the next 48 hours.

The bundled **Denver to Cheyenne** demo uses illustrative routes and synthetic weather on a real shaded-relief basemap, so after dependencies are installed it **runs fully offline** with no keys, accounts, migrations or database.

<div align="center">

| 🎯 Goal | 💡 Approach |
|:--|:--|
| Choose the safest route, not just the fastest | Lexicographic ranking by Severe miles, High miles, average risk, then duration |
| Weather that matches the trip | Every checkpoint is evaluated at its own **ETA**, in UTC, with unit conversion |
| Explainable decisions | Per-hazard classification, valid times and a mileage breakdown for each checkpoint |
| One source of truth | Django computes every score; React only renders the submitted analysis |
| Reviewable end to end | Deterministic fixtures, domain tests, API tests and browser acceptance tests |

</div>

---

## 🚀 Features

<table>
<tr>
<td width="50%" valign="top">

### 🛣️ Routing and Comparison
- 🚚 **Three candidate routes** per trip, ranked and shown side by side
- 🧮 **Load-aware weather rules**: heavier cargo tightens the wind thresholds
- 🚫 **Blocked and incomplete routes stay visible**, with the reason
- 🎨 A **risk strip** on each card follows the trip from origin to destination, scaled to real interval length

</td>
<td width="50%" valign="top">

### 🌦️ Weather Intelligence
- ⏱️ **Forecast at ETA** for wind, rain and snowfall
- 🗺️ **Corridor map** with clipped risk cells and a 48-hour timeline (+0 h to +48 h)
- 🔍 **Checkpoint inspector**: readings, valid times and per-hazard classes
- ❓ Missing data becomes **Unknown**, never silently Low

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🧭 Planner UX
- 🔎 Place search with up to six matches and a selectable time zone
- 🔁 **Reverse trip** in one click
- 📸 A **snapshot under the map** always names the inputs that produced the current analysis
- 🧪 **Demo scenarios** for incomplete coverage, two routes only, or an empty routing response

</td>
<td width="50%" valign="top">

### ⚙️ Engineering
- 🔒 Zone and UTC-offset consistency validated server-side
- 📦 **49 precomputed forecast frames** avoid async slider races
- 🧵 Batched weather requests, 15-minute cache, retries on 502 and 503
- 🚦 Rate limits: 6 analyses and 45 place searches per minute per client

</td>
</tr>
</table>

---

## ⚡ Quick Start

### Option 1: Run the prebuilt release ZIP

Extract the ZIP, open a terminal in the `wayline` folder that contains `start.py`, and run:

```bash
py -3.11 start.py          # Windows
python3.12 start.py        # macOS / Linux
```

The launcher creates or reuses `.venv`, installs pinned Python packages and opens **http://127.0.0.1:8080**. The first install needs internet access; after that the demo works offline.

> ✅ **Expected first result:** the planner recommends **Foothills route** and shows **Eastern plains route** as blocked.

### Option 2: Run from a source checkout

A Git checkout omits the compiled bundle, so build the frontend first:

```bash
npm --prefix frontend ci --include=dev
npm --prefix frontend run build
python3.12 start.py        # use: py -3.11 start.py on Windows (and npm.cmd for npm)
```

### Launcher options

| Flag | Purpose |
|:--|:--|
| `--port 8081` | Use another port if 8080 is busy |
| `--no-browser` | Start without opening a browser tab |
| `--env-file <path>` | Reuse a trusted settings file from a previous install (the file is left in place) |

Without `--env-file`, the app reads `backend/.env` if present. Process environment variables take precedence. A clean release defaults to **demo mode**. Press `Ctrl+C` to stop.

---

## 🧭 Reviewer Walkthrough

<details open>
<summary><b>Five steps through the demo</b></summary>
<br>

1. **Open the planner.** The initial demo analyzes **Denver, CO to Cheyenne, WY** on **December 10, 2026 at 9:00 AM America/Denver**, with **36,000 lb** and a checkpoint **every 25 mi**. Demo weather is relative to a fixed fixture clock, so a departure outside fixture coverage yields Unknown readings.
2. **Compare the cards.** Foothills takes 35 minutes longer than Interstate. Both have zero Severe miles, but Foothills wins the next criterion with zero High miles versus 50. Eastern plains has a **No Travel** checkpoint at mile 50.
3. **Inspect a checkpoint.** Select Interstate, expand **Risk mileage**, and open the mile 50 checkpoint to see wind, rain, snowfall, valid times and the per-hazard class.
4. **Scrub the timeline.** Move to +12 h and +48 h, toggle the risk layer, zoom and fit. Polygons show one common forecast time across the corridor, while checkpoint ETAs, eligibility and selection stay tied to the submitted trip.
5. **Change the inputs.** Set **41,000 lb** and **10 mi**, then analyze again. Until you submit, the snapshot under the map identifies the previous inputs.

</details>

<div align="center">

| Default route | Miles | Travel time | Arrival (MST) | Forecast result |
|:--|--:|--:|--:|:--|
| 🟢 Foothills | 115.9 | 2 h 31 m | 11:31 AM | Recommended, all sampled mileage Low |
| 🟠 Interstate | 106.4 | 1 h 56 m | 10:56 AM | Eligible, 50.0 High miles |
| 🔴 Eastern plains | 108.8 | 2 h 18 m | 11:18 AM | Blocked, 50.0 No Travel miles |

</div>

---

## 🏗️ Architecture

```mermaid
flowchart LR
    U["Driver / Reviewer"] --> F["React + TypeScript<br/>form, cards, Leaflet map"]
    F -->|"resolved coordinates +<br/>offset-bearing departure"| A["Django REST API"]
    A --> P["Provider interface<br/>demo or live"]
    P -->|"routes"| T["TomTom Calculate Route"]
    P -->|"places"| G["Open-Meteo Geocoding"]
    P -->|"hourly forecast"| W["Open-Meteo Forecast"]
    A --> C["geometry + corridor<br/>checkpoints, ETA, buffered cells"]
    C --> R["risk + analysis<br/>classify, rank, eligibility"]
    R -->|"scored analysis"| F
```

| Location | Responsibility |
|:--|:--|
| `backend/planner/views.py` | DRF endpoints and field validation, including zone and UTC offset consistency |
| `providers.py`, `demo.py`, `live.py` | Shared provider interface and normalization of routes, places and hourly forecasts |
| `geometry.py`, `weather.py` | Distance reconciliation, checkpoint interpolation, ETA, unit conversion and forecast-period selection |
| `risk.py`, `analysis.py` | Per-hazard explanations, load overrides, interval mileage, eligibility and lexicographic ranking |
| `corridor.py` | Buffered route union, clipped cells and sample coordinates |
| `frontend/src/` | React and TypeScript form, local-time resolution, comparison cards, checkpoint list and Leaflet map |
| `backend/planner/fixtures/`, `backend/planner/tests/`, `tests/` | Deterministic fixture, domain and API checks, browser acceptance tests |

**Design principle:** Django owns every score. React sends resolved coordinates and an offset-bearing departure, then renders the submitted analysis. A checkpoint has **one UTC ETA**, and a corridor frame has **one UTC time** shared by every cell. Precomputing 49 small arrays avoids asynchronous slider races. The analysis object lives in the browser for the current session.

---

## 🌦️ Risk and Mileage Conventions

<div align="center">

| Hazard | 🟢 Low | 🟡 Moderate | 🟠 High | 🔴 Severe | ⛔ No Travel |
|:--|:--|:--|:--|:--|:--|
| Sustained wind (mph) | < 25 | [25, 35) | [35, 45) | [45, 55) | ≥ 55 |
| Liquid rain (in/h) | < 0.10 | [0.10, 0.25) | [0.25, 0.50) | [0.50, 1.00] | > 1.00 |
| Snowfall depth (in/h) | < 0.5 | [0.5, 1) | [1, 2) | [2, 3] | > 3 |

</div>

A square bracket includes the boundary and a parenthesis excludes it. All comparisons use **unrounded** values.

<details>
<summary><b>⚖️ Load overrides</b></summary>
<br>

- Load **over 30,000 lb** turns wind in [45, 55) into **No Travel**.
- Load **over 40,000 lb** turns wind in [35, 45) into **Severe**.
- Exact load cutoffs keep the ordinary category.
- Overlapping rain and snow bands use the higher category, with strict upper No Travel cutoffs.

</details>

<details>
<summary><b>🧮 How a route is scored and ranked</b></summary>
<br>

- The highest known hazard controls a complete checkpoint. Missing data produces **Unknown** unless a known No Travel hazard already blocks travel.
- Each interval takes the worse endpoint, with No Travel first and Unknown second.
- Mileage totals are exclusive, include the final partial interval, and must reconcile to provider distance within **0.0000001 mi**.
- Distance-weighted average risk uses Low 0, Moderate 1, High 2, Severe 3, and is calculated only for eligible routes.
- Candidates sort by **Severe miles, High miles, average risk, provider duration, then stable route ID**.
- A route needs complete coverage and zero No Travel checkpoints to be eligible. Blocked and incomplete routes remain visible.

</details>

> ⚠️ Distances and risks are estimates between sampled positions. Weather between checkpoints, temporary closures and vehicle-specific limitations can affect real-world suitability.

---

## 🔌 Providers and Constraints

<div align="center">

| Service | Provider | What it does |
|:--|:--|:--|
| 🛣️ Routing | **TomTom Calculate Route v1** | Truck profile, departure instant, polyline with progress anchors, plus two alternatives in one call |
| 📍 Places | **Open-Meteo Geocoding** | GeoNames cities and postal codes worldwide, with an IANA zone when available |
| 🌦️ Weather | **Open-Meteo Forecast** | Multi-coordinate hourly series for wind, rain, showers and snowfall |
| 🗺️ Map | **Leaflet** + OpenStreetMap tiles | Canvas rendering of routes, checkpoints and risk cells. Demo mode bundles a shaded Mapzen Terrain raster |

</div>

<details>
<summary><b>📐 Sampling, limits and quota controls</b></summary>
<br>

- **Geometry:** WGS84 with GeoJSON longitude first. Segment lengths use Haversine distance, and provider progress anchors give cumulative distance and time. The final checkpoint uses the exact provider duration.
- **Candidate limits:** 500 miles, 50,000 vertices, latitudes within ±80°. Cargo range is 0 to 200,000 lb. Identical geometries are deduplicated at five decimal places. Zero, one and two returned alternatives are all valid.
- **Corridor:** local equirectangular projection, 250 m simplification, nominal 12 km buffer, up to 48 grid cells. The worst case requests at most **201 distinct sample locations** (153 checkpoints plus 48 cells). The default fixture uses 37 cells.
- **Weather requests:** grouped by 20 positions, at most two simultaneous batches, identical coordinates share a series. Successful series are cached for 15 minutes and anything older than two hours is rejected.
- **Weather sampling:** wind is the latest hour at or before ETA. Rain, showers and snowfall use the **preceding** hour, interpreted as (start, end]. Rain is mm divided by 25.4, snowfall is cm divided by 2.54.
- **Timeouts:** 4 s connect and 9 s read per attempt, one retry on HTTP 502 or 503.
- **Licensing:** Open-Meteo public access is for noncommercial use, so pick an appropriate plan for a commercial deployment. Data are attributed under CC BY 4.0.

</details>

---

## 📡 Live Mode

Edit `backend/.env` and set:

```ini
WAYLINE_MODE=live
TOMTOM_KEY=your-tomtom-key
DJANGO_SECRET_KEY=a-long-random-value
# OPEN_METEO_KEY=optional-commercial-subscription-key
```

Restart Django, reload the planner, select places and choose a **future** departure. Live provider errors stay visible. To return to the fixture, set `WAYLINE_MODE=demo` and restart.

```bash
python backend/manage.py smoke_live --providers-only   # two cities + current forecast intervals
python backend/manage.py smoke_live                    # also real truck alternatives + corridor weather
```

> 🔒 Keep API keys and the reviewer password out of Git. A fresh install starts in demo mode and needs your own credentials to repeat live analysis. See the [verification report](./docs/VERIFICATION.pdf) for observed live results.

---

## 🧑‍💻 Development

**Requirements:** Python 3.11 or 3.12 and Node.js 22.12+ or 24. The demo needs no credentials or database.

<table>
<tr>
<td width="50%" valign="top">

**Terminal 1: Django**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if (!(Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
.\.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8000
```

</td>
<td width="50%" valign="top">

**Terminal 2: React**

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open **http://localhost:5173**. Vite forwards `/api` to Django.

</td>
</tr>
</table>

<details>
<summary><b>🐧 Linux / macOS equivalents</b></summary>
<br>

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
[ -f backend/.env ] || cp backend/.env.example backend/.env
.venv/bin/python backend/manage.py runserver 127.0.0.1:8000

# second terminal
cd frontend && npm ci && npm run dev
```

</details>

---

## 🧪 Tests

```bash
# Backend domain and API tests
python backend/manage.py test planner.tests --pythonpath backend

# Frontend production build
npm --prefix frontend run build

# Browser acceptance tests (Playwright)
python -m pip install -r tests/requirements.txt
python -m playwright install chromium
python tests/browser_checks.py
```

> 💡 Stop any development server on port 8000 first. The browser tests use ports **8000** and **4183** (Django and Vite preview) and **4184** (a separate Waitress release check). Set `WAYLINE_CHROMIUM` to point at an installed Chromium executable.

---

## ☁️ Deployment

<div align="center">

| Target | Guide |
|:--|:--|
| 🚂 **Railway** (live providers) | [`docs/RAILWAY.md`](./docs/RAILWAY.md) |
| 🎨 **Render Blueprint** (Free web service, password-protected) | [`docs/DEPLOYMENT.md`](./docs/DEPLOYMENT.md) with the root [`render.yaml`](./render.yaml) |
| 🐳 **Docker** | Root [`Dockerfile`](./Dockerfile) |

</div>

The Render Blueprint creates a single Free web service with live providers and password access. The deploy form asks for a **TomTom key** and a separate **reviewer password**, and the app uses the username `wayline`. A public health probe at `/healthz/` checks availability without calling any provider.

📚 More docs: [API contract and errors](./docs/API.md) · [Build and deployment](./docs/DEPLOYMENT.md) · [Assessment verification](./docs/VERIFICATION.md)

---

## 📁 Project Structure

```
wayline-truck-routing/
│
├── backend/               # Django + DRF: planner app, providers, risk engine, fixtures, tests
├── frontend/              # React + TypeScript + Leaflet UI (Vite)
├── tests/                 # Playwright browser acceptance checks
├── docs/                  # API, deployment, Railway and verification docs
├── deploy/                # Deployment support files
├── start.py               # One-command launcher (venv, install, serve, open browser)
├── Dockerfile
├── render.yaml            # Render Blueprint
└── README.md              # You are here 👋
```

---

## 🗺️ Roadmap

- [ ] 🧱 Vehicle-specific limits: height, width, length, axle weight and hazmat classes
- [ ] 🌨️ More hazards, such as visibility, ice and road-surface conditions
- [ ] 🕒 Departure-time optimizer that suggests the safest window
- [ ] 🌍 Region-specific rule sets beyond the current thresholds
- [ ] 📤 Export a trip analysis as a shareable PDF

Have an idea? Open an [issue](../../issues).

---

## 🤝 Contributing

Contributions, issues and feature requests are welcome.

```bash
1. Fork the project
2. Create your feature branch   → git checkout -b feature/amazing-feature
3. Commit your changes          → git commit -m "Add amazing feature"
4. Push to the branch           → git push origin feature/amazing-feature
5. Open a Pull Request 🎉
```

---

## 📬 Contact

<div align="center">

**Muhammad Muzammil Khan**
Full-Stack Developer

[![GitHub](https://img.shields.io/badge/GitHub-Muzammil--khan--uni-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Muzammil-khan-uni)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/muhammed-muzammil-khan-617155373/)
[![Email](https://img.shields.io/badge/Email-muz56565%40gmail.com-f59e0b?style=for-the-badge&logo=gmail&logoColor=white)](mailto:muz56565@gmail.com)

</div>

---

<div align="center">

### ⭐ If Wayline helped you, consider giving it a star!

<img src="https://capsule-render.vercel.app/api?type=waving&amp;color=0:f59e0b,100:0f172a&amp;height=120&amp;section=footer" width="100%"/>

</div>
