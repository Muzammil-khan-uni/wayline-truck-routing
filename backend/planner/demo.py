import json
import math
from datetime import datetime
from itertools import accumulate, pairwise
from pathlib import Path
from .geometry import Candidate, meters
from .providers import ProviderError
from .weather import Forecast, HOUR

FIXTURE = json.loads((Path(__file__).parent / "fixtures/front_range.json").read_text())


class Demo:
    source = "Wayline synthetic hourly fixture"
    profile = "Illustrative truck corridors · vehicle restrictions unverified"
    reference = datetime.fromisoformat(FIXTURE["reference"])

    def __init__(self, scenario="standard"):
        self.scenario = scenario

    def places(self, query):
        return [p for p in FIXTURE["places"] if query.lower() in p["label"].lower()]

    def routes(self, trip):
        actual = [
            (trip[k]["longitude"], trip[k]["latitude"])
            for k in ("origin", "destination")
        ]
        endpoints = [(p["longitude"], p["latitude"]) for p in FIXTURE["places"]]
        if actual != endpoints and actual != endpoints[::-1]:
            raise ProviderError(
                "demo_places", "Choose Denver and Cheyenne for this fixture.", 400
            )
        if self.scenario == "no-routes":
            return []
        result = []
        for spec in FIXTURE["routes"]:
            points = [endpoints[0], *spec["via"], endpoints[1]]
            if actual != endpoints:
                points.reverse()
            lengths = list(
                accumulate(
                    (meters(a, b) * 1.075 for a, b in pairwise(points)), initial=0
                )
            )
            times = list(
                accumulate(
                    (
                        (b - a) * (1.35 if i < 4 else 1.0)
                        for i, (a, b) in enumerate(pairwise(lengths))
                    ),
                    initial=0,
                )
            )
            duration = spec["minutes"] * 60
            progress = [
                (i, m, t / times[-1] * duration)
                for i, (m, t) in enumerate(zip(lengths, times))
            ]
            result.append(
                Candidate(
                    spec["id"], spec["name"], points, lengths[-1], duration, progress
                )
            )
        return result[:2] if self.scenario == "two-routes" else result

    def weather(self, positions, now):
        source = FIXTURE["weather"]

        def influence(lon, lat, core, wx, wy):
            return math.exp(
                -(((lon - core[0]) / wx) ** 2 + ((lat - core[1]) / wy) ** 2)
            )

        result = {}
        for key in positions:
            lon, lat = key
            rows = {}
            first, last = source["clock_hours"]
            for hour in range(first, last + 1):
                shift = 0.13 * math.sin(hour / 7)
                storm = influence(lon - shift, lat, source["east_core"], 0.13, 0.47)
                front = influence(
                    lon - shift * 0.35, lat, source["middle_core"], 0.063, 0.42
                )
                west = influence(lon + shift, lat, source["west_core"], 0.12, 0.45)
                wind = 15 + 45 * storm + 25 * front + 5 * west
                rain = 0.015 + 0.13 * west + 0.10 * front + 0.07 * storm
                snow = max(0, 0.8 * west * math.sin(hour / 5))
                if self.scenario == "incomplete" and (lat < 39.9 or hour >= 32):
                    snow = None
                rows[int(self.reference.timestamp()) + hour * HOUR] = dict(
                    wind_mph=wind, rain_in_hr=rain, snow_in_hr=snow
                )
            result[key] = Forecast(rows, now, self.source)
        return result, []
