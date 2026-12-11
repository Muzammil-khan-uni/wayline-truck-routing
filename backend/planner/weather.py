from datetime import UTC, datetime, timedelta
from math import ceil, floor, isfinite
from .risk import THRESHOLDS

HOUR = 3600
EMPTY = dict.fromkeys(THRESHOLDS)


def iso(timestamp):
    return datetime.fromtimestamp(timestamp, UTC).isoformat()


def normalize_hourly(payload):
    hourly, units = payload.get("hourly", {}), payload.get("hourly_units", {})
    expected = {
        "wind_speed_10m": ("mph", "mp/h"),
        "rain": ("mm",),
        "showers": ("mm",),
        "snowfall": ("cm",),
    }

    def value(name, i):
        series = hourly.get(name) or []
        v = series[i] if i < len(series) and units.get(name) in expected[name] else None
        return v if type(v) in (float, int) and isfinite(v) and v >= 0 else None

    result = {}
    for i, t in enumerate(hourly.get("time") or []):
        rain, showers, snow = (value(k, i) for k in ("rain", "showers", "snowfall"))
        if type(t) is int and t % HOUR == 0:
            result[t] = dict(
                wind_mph=value("wind_speed_10m", i),
                rain_in_hr=(rain + showers) / 25.4
                if None not in (rain, showers)
                else None,
                snow_in_hr=snow / 2.54 if snow is not None else None,
            )
    return result


class Forecast:
    def __init__(self, rows, fetched, source):
        self.rows, self.fetched, self.source = rows, fetched, source

    def at(self, instant, now):
        t = instant.timestamp()
        end, wind_at = ceil(t / HOUR) * HOUR, floor(t / HOUR) * HOUR
        values = EMPTY.copy()
        if self.fetched is not None and timedelta(0) <= now - self.fetched <= timedelta(
            hours=2
        ):
            values.update(self.rows.get(end, {}))
            values["wind_mph"] = self.rows.get(wind_at, {}).get("wind_mph")
        return dict(
            **values,
            valid_start=iso(end - HOUR),
            valid_end=iso(end),
            wind_at=iso(wind_at),
            retrieved=self.fetched.isoformat() if self.fetched else None,
            source=self.source,
        )
