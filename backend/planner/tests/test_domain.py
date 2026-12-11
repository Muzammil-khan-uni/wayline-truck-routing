import math
from datetime import UTC, datetime, timedelta
from unittest import TestCase
from shapely.geometry import Point, shape
from planner.corridor import build_cells, MAX_CELLS
from planner.geometry import Candidate, M_PER_MILE
from planner.risk import classify, recommend, summarize, THRESHOLDS
from planner.weather import Forecast, normalize_hourly

NOW = datetime(2026, 12, 10, 16, tzinfo=UTC)
ZERO = dict(wind_mph=0.0, rain_in_hr=0.0, snow_in_hr=0.0)


class HazardTests(TestCase):
    def test_all_thresholds_below_at_above(self):
        labels = ["Low", "Moderate", "High", "Severe", "No Travel"]
        for hazard, limits in THRESHOLDS.items():
            for i, x in enumerate(limits):
                exact = i + 1 if i < 3 or hazard == "wind_mph" else i
                for number, level in [
                    (math.nextafter(x, 0), i),
                    (x, exact),
                    (math.nextafter(x, math.inf), i + 1),
                ]:
                    with self.subTest(hazard=hazard, value=number):
                        self.assertEqual(
                            classify({**ZERO, hazard: number}, 0)["level"],
                            labels[level],
                        )

    def test_strict_load_thresholds(self):
        for wind, bound, ordinary, override in [
            (45, 30000, "Severe", "No Travel"),
            (35, 40000, "High", "Severe"),
        ]:
            for load, expected in [
                (bound - 0.01, ordinary),
                (bound, ordinary),
                (bound + 0.01, override),
            ]:
                with self.subTest(wind=wind, load=load):
                    result = classify({**ZERO, "wind_mph": wind}, load)
                    self.assertEqual(result["level"], expected)
                    self.assertEqual(
                        bool(result["reasons"][0]["override"]), load > bound
                    )

    def test_mixed_missing_and_zeros(self):
        self.assertEqual(classify(ZERO, 50000)["level"], "Low")
        self.assertEqual(
            classify({**ZERO, "wind_mph": 27, "snow_in_hr": 2}, 0)["level"], "Severe"
        )
        mixed = classify({"wind_mph": 55}, 0)
        self.assertEqual(
            (mixed["level"], mixed["known"], mixed["complete"]),
            ("No Travel", "No Travel", False),
        )
        self.assertEqual(classify({"rain_in_hr": 1}, 0)["known"], "Severe")
        for value in (None, -1, float("nan"), float("inf")):
            self.assertEqual(
                classify({**ZERO, "wind_mph": value}, 0)["level"], "Unknown"
            )


class GeometryTests(TestCase):
    def route(self, miles, progress=False):
        length = miles * M_PER_MILE
        p = [[0, 0], [miles / 69 / 2, 0], [miles / 69, 0]]
        knots = (
            [(0, 0, 0), (1, length * 0.5, 900), (2, length, 1200)] if progress else []
        )
        return Candidate("r", "Route", p, length, 1200, knots)

    def test_endpoints_and_intervals(self):
        for length, interval, expected in [
            (7, 25, [0, 7]),
            (50, 25, [0, 25, 50]),
            (61, 25, [0, 25, 50, 61]),
            (115, 50, [0, 50, 100, 115]),
        ]:
            r = self.route(length)
            pts = r.sample(interval, NOW)
            self.assertEqual(len(pts), len(expected))
            for point, mile in zip(pts, expected):
                self.assertAlmostEqual(point["mile"], mile, places=7)
            self.assertEqual(
                [pts[0]["position"], pts[-1]["position"]], [r.points[0], r.points[-1]]
            )
            self.assertEqual(pts[-1]["eta"], NOW + timedelta(seconds=1200))

    def test_nonuniform_provider_time(self):
        pts = self.route(50, True).sample(10, NOW)
        self.assertAlmostEqual((pts[1]["eta"] - NOW).total_seconds(), 360)
        self.assertAlmostEqual((pts[3]["eta"] - NOW).total_seconds(), 960)
        self.assertAlmostEqual(pts[1]["position"][0], 10 / 69)
        self.assertEqual(
            (self.route(50).sample(10, NOW)[1]["eta"] - NOW).total_seconds(), 240
        )

    def test_distance_reconciliation_and_duplicate_vertices(self):
        r = self.route(50)
        r.points.insert(1, [0, 0])
        self.assertEqual(len(r.sample(25, NOW)), 3)
        r.distance_m *= 10
        with self.assertRaises(ValueError):
            r.sample(25, NOW)

    def test_grid_is_bounded_and_clipped(self):
        cells = build_cells([self.route(80)])
        self.assertLessEqual(len(cells), MAX_CELLS)
        for cell in cells:
            geom = shape(cell["geometry"])
            self.assertTrue(geom.covers(Point(cell["position"])))
            self.assertLessEqual(geom.bounds[3], 12 / 111.195 + 1e-8)
        self.assertEqual(build_cells([]), [])


class WeatherTests(TestCase):
    def test_valid_periods_and_units(self):
        t = int(NOW.timestamp())
        p = dict(
            hourly_units=dict(
                wind_speed_10m="mp/h", rain="mm", showers="mm", snowfall="cm"
            ),
            hourly=dict(
                time=[t, t + 3600],
                wind_speed_10m=[22, 35],
                rain=[0, 12.7],
                showers=[0, 12.7],
                snowfall=[0, 2.54],
            ),
        )
        f = Forecast(normalize_hourly(p), NOW, "Test")
        exact = f.at(NOW, NOW)
        self.assertEqual((exact["wind_mph"], exact["rain_in_hr"]), (22, 0))
        middle = f.at(NOW + timedelta(minutes=30), NOW)
        self.assertEqual(
            (middle["rain_in_hr"], middle["snow_in_hr"], middle["wind_mph"]), (1, 1, 22)
        )
        self.assertEqual(middle["valid_start"], NOW.isoformat())
        self.assertEqual(f.at(NOW + timedelta(hours=1), NOW)["wind_mph"], 35)
        self.assertIsNone(f.at(NOW + timedelta(hours=5), NOW)["wind_mph"])
        self.assertIsNone(f.at(NOW, NOW + timedelta(hours=3))["rain_in_hr"])
        p["hourly"]["showers"][1] = None
        p["hourly_units"]["snowfall"] = "mm"
        f = Forecast(normalize_hourly(p), NOW, "Test")
        self.assertIsNone(f.at(NOW + timedelta(minutes=5), NOW)["rain_in_hr"])
        self.assertIsNone(f.at(NOW + timedelta(minutes=5), NOW)["snow_in_hr"])


class MileageTests(TestCase):
    def measures(self, values):
        return [
            dict(mile=m, risk=classify(v, 0), eta=NOW.isoformat()) for m, v in values
        ]

    def test_interval_worst_partial_and_weighted_average(self):
        cp = self.measures(
            [
                (0, ZERO),
                (25, {**ZERO, "wind_mph": 35}),
                (50, ZERO),
                (62, {**ZERO, "wind_mph": 45}),
            ]
        )
        intervals, s = summarize(cp, 62)
        self.assertEqual([i["level"] for i in intervals], ["High", "High", "Severe"])
        self.assertEqual((s["miles"]["High"], s["miles"]["Severe"]), (50, 12))
        self.assertAlmostEqual(s["average"], (50 * 2 + 12 * 3) / 62)

    def test_unknown_and_blocked_precedence(self):
        cp = self.measures([(0, ZERO), (25, {}), (42, {"wind_mph": 55})])
        _, s = summarize(cp, 42)
        self.assertEqual(
            (s["miles"]["Unknown"], s["miles"]["No Travel"], s["status"], s["average"]),
            (25, 17, "Blocked", None),
        )
        _, s = summarize(cp[:2], 25)
        self.assertEqual(s["status"], "Incomplete")


class RankingTests(TestCase):
    def row(self, id, metrics, eligible=True):
        sev, high, avg, duration = metrics
        return dict(
            id=id,
            name=id,
            duration_s=duration,
            summary=dict(
                status="Eligible" if eligible else "Blocked",
                miles={"Severe": sev, "High": high},
                average=avg,
            ),
        )

    def test_each_deciding_criterion(self):
        for a, b, label in [
            ((0, 15, 2, 230), (1, 0, 0.5, 100), "Severe miles"),
            ((0, 0, 2, 230), (0, 3, 0.5, 100), "High miles"),
            ((0, 0, 0.1, 230), (0, 0, 0.2, 100), "distance-weighted risk"),
            ((0, 0, 0.1, 100), (0, 0, 0.1, 101), "travel time"),
            ((0, 0, 0.1, 100), (0, 0, 0.1, 100), "stable route ID"),
        ]:
            with self.subTest(label=label):
                rows = [self.row("z", b), self.row("a", a)]
                winner = recommend(rows)
                self.assertEqual((winner["id"], winner["criterion"]), ("a", label))

    def test_one_none_and_blocked(self):
        a = self.row("a", (0, 0, 0, 1), False)
        self.assertIsNone(recommend([a])["id"])
        self.assertIsNone(recommend([])["id"])
        b = self.row("b", (3, 1, 2, 90))
        self.assertEqual(recommend([a, b])["id"], "b")
