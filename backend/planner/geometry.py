"""Align provider mileposts and timing knots to cumulative great-circle geometry."""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import timedelta
from itertools import accumulate, pairwise
from math import asin, cos, isfinite, radians, sin, sqrt

M_PER_MILE = 1609.344


def meters(a, b):
    lon1, lat1, lon2, lat2 = map(radians, (*a, *b))
    h = (
        sin((lat2 - lat1) / 2) ** 2
        + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    )
    return 12742017.6 * asin(sqrt(min(1, h)))


def mix(a, b, fraction):
    return a + (b - a) * fraction


def interpolate(x, axis, values):
    i = min(len(axis) - 2, max(0, bisect_right(axis, x) - 1))
    width = axis[i + 1] - axis[i]
    return (
        mix(values[i], values[i + 1], (x - axis[i]) / width) if width else values[i + 1]
    )


@dataclass
class Candidate:
    id: str
    name: str
    points: list
    distance_m: float
    duration_s: float
    # (geometry vertex index, cumulative provider metres, cumulative seconds)
    progress: list

    def sample(self, interval_mi, departure):
        if not (
            2 <= len(self.points) <= 50000
            and 0 < self.distance_m <= 500 * M_PER_MILE
            and 0 < self.duration_s <= 7 * 86400
        ):
            raise ValueError(
                "Route exceeds the 500-mile planning window or has invalid geometry/timing."
            )
        if any(
            len(p) != 2
            or not all(isfinite(v) for v in p)
            or abs(p[0]) > 180
            or abs(p[1]) > 80
            for p in self.points
        ):
            raise ValueError("Invalid or polar route coordinates.")
        if any(abs(a[0] - b[0]) > 180 for a, b in pairwise(self.points)):
            raise ValueError(
                "Date-line crossing routes exceed the regional map window."
            )
        measured = list(
            accumulate((meters(a, b) for a, b in pairwise(self.points)), initial=0.0)
        )
        if not measured[-1] or not 0.5 <= self.distance_m / measured[-1] <= 3:
            raise ValueError("Reported distance is inconsistent with route geometry.")
        knots = self.progress or [
            (0, 0, 0),
            (len(measured) - 1, self.distance_m, self.duration_s),
        ]
        if (
            knots[0] != (0, 0, 0)
            or knots[-1] != (len(measured) - 1, self.distance_m, self.duration_s)
            or any(
                not (0 <= i < len(measured) and isfinite(m) and isfinite(t))
                for i, m, t in knots
            )
            or any(
                not (
                    a[0] < b[0]
                    and a[1] < b[1]
                    and a[2] <= b[2]
                    and measured[a[0]] < measured[b[0]]
                )
                for a, b in pairwise(knots)
            )
        ):
            raise ValueError("Invalid provider progress anchors.")
        knot_distance = [k[1] for k in knots]
        geo_axis = [measured[k[0]] for k in knots]
        time_axis = [k[2] for k in knots]
        length = self.distance_m / M_PER_MILE
        mileposts = (
            [0.0]
            + [
                float(x)
                for x in range(interval_mi, int(length) + 1, interval_mi)
                if x < length - 1e-8
            ]
            + [length]
        )
        lon, lat = zip(*self.points)
        result = []
        for mile in mileposts:
            m = min(mile * M_PER_MILE, self.distance_m)
            g = interpolate(m, knot_distance, geo_axis)
            pos = [interpolate(g, measured, lon), interpolate(g, measured, lat)]
            elapsed = interpolate(m, knot_distance, time_axis)
            if mile == length:
                pos, elapsed = self.points[-1], self.duration_s
            if mile == 0:
                pos = self.points[0]
            result.append(
                dict(
                    mile=mile, position=pos, eta=departure + timedelta(seconds=elapsed)
                )
            )
        return result
