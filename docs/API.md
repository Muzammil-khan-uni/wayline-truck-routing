# API contract

The hosted Render build requires HTTP Basic authentication on the UI and API. Anonymous requests receive HTTP 401. The public GET or HEAD `/healthz/` returns HTTP 200 when the service is running. It does not contact external providers.

The Vite application sends same-origin JSON requests to Django under /api. Distances use miles in the API, duration uses seconds, load uses pounds and GeoJSON positions use [longitude, latitude]. All instants carry a UTC offset. The selected display zone is an IANA identifier.

- GET /api/config/ returns mode, initial places and the available demo scenarios.
- GET /api/places/?q=den returns places with label, latitude, longitude and timezone.
- POST /api/route-analyses/ returns a complete immutable analysis, including 49 corridor frames. A slider change needs zero HTTP requests. An empty routes array is a successful result with a null recommendation.

Example request:

```json
{"origin":{"latitude":39.7392,"longitude":-104.9903},"destination":{"latitude":41.14,"longitude":-104.8202},"departure":"2026-12-10T09:00:00-07:00","timezone":"America/Denver","load_lb":36000,"interval_mi":25,"scenario":"standard"}
```

A successful response includes id, mode, routes, recommendation, reference, corridor, warnings, profile and source. Each route has an id, name, geometry, duration_s, distance_mi, timing, checkpoints, intervals and summary. A checkpoint contains mileage, position, ETA, weather and risk. Summary contains miles by category, weighted average, complete checkpoint count, status, eligibility reason and arrival. Frames index into corridor.cells and use the same risk labels as checkpoints. Each cell contains clipped GeoJSON geometry and a sampling point.

## Successful response examples

For the standard example request, the recommendation object is:

```json
{"id":"foothills","reason":"Foothills route has 0.0 High miles compared with 50.0 on Interstate route.","criterion":"High miles","eligible_ids":["foothills","interstate"]}
```

One interval on the selected route is:

```json
{"start_mi":0.0,"end_mi":25.0,"level":"Low"}
```

The Interstate route summary for the same trip is:

```json
{"miles":{"Low":31.393104776289334,"Moderate":25.0,"High":50.0,"Severe":0.0,"No Travel":0.0,"Unknown":0.0},"average":1.1748881683905645,"status":"Eligible","reason":"Full forecast coverage with no travel blocks.","complete":6,"total":6,"arrival":"2026-12-10T17:56:00+00:00"}
```

The API returns full precision. UI output rounds for readability. A weather object contains wind_mph, rain_in_hr, snow_in_hr, retrieved, source, wind_at and precipitation valid_start/valid_end. Readings are nullable. A risk object carries level, known, complete and one reason per hazard with its measurement, hazard level and optional load override. No Travel can coexist with complete=false.

## Inputs and outcomes

| Field | Accepted input |
|---|---|
| origin, destination | Distinct objects each containing finite latitude (−80 to 80) and longitude (−180 to 180). Place search supplies the user's label and zone. |
| departure, timezone | Offset-bearing ISO 8601 local timestamp and matching IANA zone. During a repeated hour either real offset is valid. UTC clients can send an instant ending in Z and timezone UTC. Live trips require a future departure. |
| load_lb, interval_mi | Finite cargo weight 0–200,000 lb. Integer interval from 10, 25 or 50. Default 25. |
| scenario | Demo-only behavior. standard, incomplete, two-routes, no-routes. Live integrations always use actual provider results. |

An HTTP 200 response may contain a null recommended ID, zero routes, warnings or missing weather. A failed forecast batch preserves other usable batches. Missing forecast values retain null, and affected mileage is either Unknown or No Travel if a known measurement blocks travel. A 49-element frame array is always included, with an empty array per frame for an empty corridor. No separate frame endpoint or retained analysis ID is needed.

| Status | Meaning and recovery |
|---|---|
| 400 | Invalid form fields, unrecognized demo endpoints or malformed JSON. Resolve the returned field paths and retry. |
| 422 | Geometry, route length or timing outside this regional planner's supported range. Choose a shorter regional trip. |
| 429 | App throttle or provider quota. Wait and retry. Forecast-only quota failures appear in a successful partial result. |
| 502 / 503 | Provider response unusable, routing access denied, missing credentials or network unavailable. Check configuration or use demo mode. |
| 504 | Routing or place search timed out. Retry. Failed weather batches are reported with partial results. |

Example field error:

```json
{"error":{"code":"invalid","message":"Check the highlighted trip fields.","fields":{"destination":"Choose a different destination."}}}
```

DRF may return field messages as arrays. The response for a missing server key has error.code set to credentials and a user-readable message. Raw upstream URLs and payloads are excluded from errors.

The service accepts JSON and keeps no persistent trip records. The local default allows localhost and 127.0.0.1 without a password. The live Render release adds the assigned hostname and checks reviewer credentials. Additional exact hosts can be set through DJANGO_ALLOWED_HOSTS. The supplied runtime uses a shared origin through Vite or the deployment reverse proxy. No CORS wildcard is configured. See the README for regional geometry bounds, cache lifetime, forecast sample budgets and request limits.
