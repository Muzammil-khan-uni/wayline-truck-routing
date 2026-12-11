# Spotter assessment verification

The Windows test on December 10, 2026 exercised live TomTom routing, Open-Meteo geocoding and weather, and a local React browser session. Evidence comes from the supplied PowerShell output and screenshots. The automated regression suite ran separately on Linux against the included deterministic fixtures.

## Render assessment build

The live Blueprint specifies one Free service. The published Render JSON schema accepted the configuration. A local rehearsal used Python 3.12.16, Node 24.22.3, Render-style environment variables and temporary test credentials. The actual build and start commands ran locally. Login worked at 1360 px and 390 px. No new TomTom calls were made in this rehearsal.

The build runs 22 backend tests and five hosting checks. The latter cover the health endpoint, authentication, allowed hosts, transport headers, cross-site API requests and private file isolation. All passed. The eight browser tests passed separately. The deployment audit leaves two host-specific warnings, documented in the deployment guide. The original PDF records the prior Windows run. The Render URL and live calls from the host still require confirmation after deployment.

## Release checks

- A fresh extraction launched the compiled client and Django from one local address under Python 3.12.16. The test folder contained spaces and had no Node dependencies. A second launch worked with the pip package index disabled. Chromium at 1360 and 390 pixels loaded all demo assets and API responses locally. Moving the slider to +48 h made zero additional requests.
- The live form now converts its suggested departure to the selected origin’s time zone. A fixed reference of 22:48 UTC on December 10 plus one hour displayed as 16:48 in Denver and 04:48 on December 11 in Karachi. A manually entered 10:15 stayed 10:15 when changing origin. This test used simulated place responses.
- A missing forecast frame displayed 37 of 37 unavailable cells. A frame missing two values displayed 2 of 37. Returning to the first frame restored full coverage and preserved the recommendation.
- An external test settings file enabled the live configuration and badge without copying credentials. No real provider requests ran in that check. A missing file failed before startup. The Windows live results below came from the earlier local run. The new launcher was tested on Linux.
- The Render Blueprint passed validation against the published JSON schema. Its build command completed locally from a clean source tree without a prebuilt frontend. The release accepted a simulated host name and rejected unknown hosts. No public web service was created.

## Live run on Windows

The configuration endpoint returned `mode=live`. The CLI smoke test returned two resolved US cities with 192 hourly rows each, three eligible alternatives with six checkpoints each, 39 grid cells and 49 frames. The later browser trip used a 36,000 lb load, a 25-mile interval, and a departure of December 10 at 11:48 PM MST from Denver to Cheyenne.

| Live candidate | Miles | Displayed duration | Arrival, December 11 MST | Outcome |
|---|---:|---:|---|---|
| Truck route 1 | 102.5 | 1 h 38 m | 1:26 AM | Recommended |
| Truck route 2 | 107.4 | 2 h 05 m | 1:52 AM | Eligible |
| Truck route 3 | 107.3 | 1 h 41 m | 1:29 AM | Eligible |

All three route strips show Low throughout. Route 1 and the runner-up, route 3, tied on Severe mileage, High mileage and average risk. Route 1 won by the provider duration. The dashboard showed a three-minute difference. The CLI compared a separate departure, with route 2 as its runner-up.

| Route 1 checkpoint | Local ETA (MST) | Sustained wind, mph | Rain, in/h | Snow, in/h | Risk |
|---|---|---:|---:|---:|---|
| Origin | Dec 10, 11:48 PM | 6.1 | 0.000 | 0.000 | Low |
| Mile 25 | Dec 11, 12:22 AM | 10.4 | 0.000 | 0.000 | Low |
| Mile 50 | Dec 11, 12:42 AM | 4.3 | 0.000 | 0.000 | Low |
| Mile 75 | Dec 11, 1:02 AM | 9.9 | 0.000 | 0.000 | Low |
| Mile 100 | Dec 11, 1:21 AM | 5.8 | 0.000 | 0.000 | Low |
| Destination, mile 102.5 | Dec 11, 1:26 AM | 5.7 | 0.000 | 0.000 | Low |

The four full intervals plus the remaining 2.5 displayed miles reconcile to 102.5 Low miles, with 6/6 coverage and an average risk of 0.00. At mile 25, the 12:22 AM ETA used the midnight wind and the precipitation hour ending at 1:00 AM. The corridor’s +0 h frame was December 10 at 9:00 AM MST, the analysis reference hour. Checkpoints use the truck’s own arrival times.

**Display correction.** In the Windows capture the second route’s original duration rounded up to 2 h 05 m while its arrival clock omitted seconds. The release now displays nonzero seconds in both. A simulated overnight case verifies the correction. The original exact second count was unavailable. Ranking uses the raw duration.

## Requirement-to-evidence matrix

| Requirement | Implemented behavior | Verification |
|---|---|---|
| Origin, destination, departure, cargo weight | Select labeled place matches. Resolve local time with an explicit zone and validate finite load. | Browser keyboard suggestion selection, weight validation, DST gap and repeated-hour tests. API validation includes bounds, identical stops and missing offset. |
| Three API route options | TomTom adapter requests a primary plus two alternatives under the truck profile. Normalize route geometry, timing and stable IDs. | Mocked live endpoint inspects request parameters. Demo cases return 3, 2 and 0 routes. Duplicate and reversed fixture cases pass. A Windows smoke test with a provider key returned three routes. |
| Sample every 10, 25 or 50 miles | Use provider distance anchors and Haversine geometry. Include both endpoints exactly once, with the actual last interval. | Geometry tests cover short, exact multiple, partial, repeated vertex, nonuniform timing, fallback and destination ETA. Browser submits a 10-mile reanalysis. |
| Weather at checkpoint ETA | Join sustained wind to its latest hourly instant and rain/showers/snow to their preceding accumulation interval. Surface provenance and missing values. | Unit tests cover conversions, nulls, zero, exact-hour joins, interior times, freshness and outside coverage. Live smoke resolved two places and received 192 hourly rows for each including complete current readings. |
| Apply assessment thresholds and load rules | Classify wind, rain and snow, apply strict load overrides, use the highest known hazard, and track completeness independently. | All 12 thresholds tested immediately below, at and above. Exact 30,000 and 40,000 lb, adjacent values, mixed hazards, blocked plus missing, zero and invalid readings pass. |
| Recommend by weather and time | Sum exclusive interval mileage. Rank complete, unblocked routes by Severe miles, High miles, weighted risk, travel time and stable ID. | Each criterion independently decides a fixture. Sum tolerance is 0.0000001 mi. Tests cover a longer winner, a time tie-break, an ID tie-break, an incomplete route, a blocked route and no eligible route. |
| Interactive map, ETAs and route summaries | Show polylines, risk markers, map popups, summaries, coverage, route cards and independently accessible checkpoint details. | Chromium selected Interstate, opened both map and keyboard-accessible details, checked its 50.0 High miles, zoomed and fit the map. |
| Corridor heatmap and 0–48 slider | Clip a spatial grid to the 12 km route buffer and score one forecast sample per cell. Precompute 49 integer-hour frames. | 37 cells in the default corridor. Grid containment and budget tests pass. Pixel comparisons verify the layer actually appears and changes. Slider tests preserve map transform, selection and recommendation with zero network requests. |
| UI performance, partial results and clarity | One responsive form, tied-to-input snapshots, abortable place search, visible missing data and retry controls. | Browser suite exercised 1360 px desktop and 390 px phone widths, keyboard controls, rapid updates, incomplete/empty responses and retry after a timeout. Both widths have no horizontal page overflow. |
| Code structure and setup | Separate provider, geospatial, weather and risk modules. Typed client, pinned packages, bounded upstream requests, demo fixtures and a deployment guide. | Django system check, pip dependency check, clean npm install, TypeScript check, Vite production build, Waitress startup and config HTTP 200 verified. |

## Commands and results

| Working directory | Command | Result |
|---|---|---|
| Project | `python -m pip install -r backend/requirements.txt`, `python -m pip check` | Installed pinned dependencies and found no broken requirements |
| backend | `python manage.py check` | No system issues |
| Project | `python backend/manage.py test planner.tests --pythonpath backend` | 22 test methods passed, including boundary subtests |
| frontend | `npm ci --no-audit --no-fund`, `npm run build` | Lockfile install, TypeScript and production build passed |
| Project | `python tests/browser_checks.py` | Eight browser tests passed, including the overnight duration, time zone, forecast coverage and single-server checks |
| Extracted release | `python start.py --no-browser` | Local client, demo map and API served on port 8080 |
| Project | `python backend/manage.py check --settings=config.release` | Release system checks passed |
| backend | `python manage.py smoke_live --providers-only` | Real US city lookup and batched hourly weather passed for Denver and Cheyenne |
| backend | `python manage.py smoke_live` | Windows live check returned 3 routes, 39 cells and 49 frames |
| frontend | `npm audit` | Zero reported vulnerabilities on the checked lockfile |
| backend | `waitress-serve --listen=127.0.0.1:8088 --threads=4 config.wsgi:application` | Local WSGI smoke request to /api/config/ returned 200 |

The browser suite used headless Chromium through WAYLINE_CHROMIUM and a separate backend virtual environment via WAYLINE_BACKEND_PYTHON. Automated checks ran on Linux. Windows local live operation was separately confirmed with Python 3.11.9 and Vite 7.3.8. A public deployment and live driving conditions were outside these checks.

## Default demo trip evidence

Denver → Cheyenne, 9:00 AM MST on December 10, 2026, 36,000 lb, 25-mile interval.

| Route | Duration | Low mi | Moderate mi | High mi | Severe mi | No Travel mi | Unknown mi | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Foothills | 151 min | 115.95 | 0 | 0 | 0 | 0 | 0 | Recommended |
| Interstate | 116 min | 31.39 | 25 | 50 | 0 | 0 | 0 | Eligible |
| Eastern plains | 138 min | 8.84 | 25 | 25 | 0 | 50 | 0 | Blocked |

Reported miles above are rounded. Eligibility and ranking use raw values. The first two routes tie on Severe miles. Foothills wins on High miles. The eastern route has a No Travel result at mile 50, blocking the adjoining intervals. The recommendation is the best eligible option among these assessed demo routes.
