import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from django.core.cache import cache
import httpx
from .geometry import Candidate
from .providers import ProviderError
from .weather import Forecast, normalize_hourly


def fetch(url, params):
    # No URLs or upstream bodies are logged: both routing and paid forecast URLs may carry keys.
    try:
        with httpx.Client(timeout=httpx.Timeout(9, connect=4)) as client:
            response = client.get(url, params=params)
            if response.status_code in (502, 503):
                response = client.get(url, params=params)
    except httpx.TimeoutException:
        raise ProviderError(
            "timeout", "The provider timed out. Retry the analysis.", 504
        ) from None
    except httpx.HTTPError:
        raise ProviderError(
            "network", "Could not reach the provider. Retry or use demo mode.", 503
        ) from None
    if response.status_code in (401, 403):
        raise ProviderError(
            "credentials",
            "The provider denied access. Check server credentials and plan.",
            503,
        )
    if response.status_code == 429:
        raise ProviderError(
            "quota", "The provider quota was reached. Wait before retrying.", 429
        )
    if response.is_error:
        if response.status_code == 400:
            try:
                if response.json().get("detailedError", {}).get("code") in (
                    "NO_ROUTE_FOUND",
                    "NO_ROUTE",
                ):
                    return {"routes": []}
            except (ValueError, AttributeError):
                pass
        raise ProviderError(
            "provider_error",
            "The provider could not process these locations or departure. Check the trip and retry.",
        )
    try:
        return response.json()
    except ValueError:
        raise ProviderError(
            "invalid_response", "The provider returned an unreadable response."
        ) from None


def tomtom_candidate(raw, index):
    summary = raw["summary"]
    # This endpoint requests exactly two stops, hence one leg.
    if len(raw["legs"]) != 1:
        raise ValueError("Unexpected leg count")
    coords = [(p["longitude"], p["latitude"]) for p in raw["legs"][0]["points"]]
    length, duration = summary["lengthInMeters"], summary["travelTimeInSeconds"]
    progress = [
        (p["pointIndex"], p["distanceInMeters"], p["travelTimeInSeconds"])
        for p in raw.get("progress", [])
    ]
    fingerprint = hashlib.sha256(repr(coords).encode()).hexdigest()[:12]
    return Candidate(
        fingerprint, f"Truck route {index + 1}", coords, length, duration, progress
    )


class Live:
    source = "Open-Meteo hourly forecast"
    profile = "TomTom truck · commercial road access. Vehicle dimensions, axle/gross weights and hazardous cargo unspecified."

    def __init__(self):
        self.reference = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
        self.paid = os.getenv("OPEN_METEO_KEY", "")

    def places(self, query):
        params = dict(name=query, count=6, language="en", format="json")
        host = "geocoding-api.open-meteo.com"
        if self.paid:
            host, params["apikey"] = "customer-geocoding-api.open-meteo.com", self.paid
        raw = fetch(f"https://{host}/v1/search", params)
        try:
            return [
                dict(
                    label=", ".join(
                        dict.fromkeys(
                            filter(
                                None,
                                (p["name"], p.get("admin1"), p.get("country_code")),
                            )
                        )
                    ),
                    longitude=p["longitude"],
                    latitude=p["latitude"],
                    timezone=p.get("timezone") or "UTC",
                )
                for p in raw.get("results", [])
            ]
        except (KeyError, TypeError, AttributeError):
            raise ProviderError(
                "invalid_places", "Place search returned an unexpected response."
            ) from None

    def routes(self, trip):
        key = os.getenv("TOMTOM_KEY")
        if not key:
            raise ProviderError(
                "credentials",
                "Set TOMTOM_KEY on the server or switch WAYLINE_MODE to demo.",
                503,
            )
        ends = [trip[k] for k in ("origin", "destination")]
        coords = ":".join(f"{p['latitude']},{p['longitude']}" for p in ends)
        raw = fetch(
            f"https://api.tomtom.com/routing/1/calculateRoute/{coords}/json",
            dict(
                key=key,
                travelMode="truck",
                vehicleCommercial="true",
                maxAlternatives=2,
                routeRepresentation="polyline",
                extendedRouteRepresentation=["distance", "travelTime"],
                departAt=trip["departure"].isoformat(),
                traffic="true",
                alternativeType="anyRoute",
            ),
        )
        try:
            return [tomtom_candidate(r, i) for i, r in enumerate(raw["routes"][:3])]
        except (KeyError, ValueError, IndexError, TypeError):
            raise ProviderError(
                "invalid_routes", "Routing data was incomplete. Retry the analysis."
            ) from None

    def weather(self, positions, now):
        keys = sorted(positions)
        names = {k: f"wx:v1:{k[0]}:{k[1]}:{bool(self.paid)}" for k in keys}
        cached = cache.get_many(names.values())
        series = {k: cached[n] for k, n in names.items() if n in cached}
        pending = [k for k in keys if k not in series]
        chunks = [pending[i : i + 20] for i in range(0, len(pending), 20)]
        warnings = []

        def batch(chunk):
            params = dict(
                latitude=",".join(str(k[1]) for k in chunk),
                longitude=",".join(str(k[0]) for k in chunk),
                hourly="wind_speed_10m,rain,showers,snowfall",
                wind_speed_unit="mph",
                precipitation_unit="mm",
                timeformat="unixtime",
                timezone="GMT",
                forecast_days=7,
                past_days=1,
            )
            host = "api.open-meteo.com"
            if self.paid:
                host, params["apikey"] = "customer-api.open-meteo.com", self.paid
            try:
                raw = fetch(f"https://{host}/v1/forecast", params)
                records = raw if isinstance(raw, list) else [raw]
                if len(records) != len(chunk):
                    raise ValueError("Batch length mismatch")
                forecasts = {}
                for i, (k, row) in enumerate(zip(chunk, records)):
                    if row.get("location_id", i) != i:
                        raise ValueError("Batch location mismatch")
                    forecasts[k] = Forecast(
                        normalize_hourly(row), datetime.now(UTC), self.source
                    )
                return forecasts, None
            except ProviderError as exc:
                return {}, str(exc)
            except (KeyError, TypeError, ValueError, AttributeError):
                return (
                    {},
                    "A forecast batch was unreadable. Affected samples are Unknown.",
                )

        with ThreadPoolExecutor(max_workers=2) as pool:
            for forecasts, warning in pool.map(batch, chunks):
                if warning:
                    warnings.append(warning)
                series.update(forecasts)
                cache.set_many({names[k]: v for k, v in forecasts.items()}, timeout=900)
        return series, list(dict.fromkeys(warnings))
