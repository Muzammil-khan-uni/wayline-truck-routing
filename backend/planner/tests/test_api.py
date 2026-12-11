from datetime import UTC, datetime
from unittest.mock import patch
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient
from planner.demo import FIXTURE
from planner.live import Live, tomtom_candidate
from planner.providers import ProviderError


@override_settings(MODE="demo")
class ApiTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.trip = dict(
            origin=FIXTURE["places"][0],
            destination=FIXTURE["places"][1],
            timezone="America/Denver",
            departure="2026-12-10T09:00:00-07:00",
            load_lb=36000,
            interval_mi=25,
        )

    def post(self, **change):
        return self.client.post(
            "/api/route-analyses/", {**self.trip, **change}, format="json"
        )

    def test_reviewer_scenarios(self):
        for scenario, count, winner in [
            ("standard", 3, "foothills"),
            ("two-routes", 2, "foothills"),
            ("incomplete", 3, None),
            ("no-routes", 0, None),
        ]:
            with self.subTest(scenario=scenario):
                r = self.post(scenario=scenario)
                self.assertEqual(r.status_code, 200, r.data)
                a = r.data
                self.assertEqual(len(a["routes"]), count)
                self.assertEqual(a["recommendation"]["id"], winner)
                self.assertEqual(len(a["corridor"]["frames"]), 49)
                if count:
                    self.assertNotEqual(
                        a["corridor"]["frames"][0], a["corridor"]["frames"][8]
                    )
                if scenario == "incomplete":
                    self.assertTrue(
                        all(
                            v == "Unknown"
                            for v in a["corridor"]["frames"][40]
                            if v != "No Travel"
                        )
                    )
                if scenario == "standard":
                    self.assertEqual(a["routes"][2]["summary"]["status"], "Blocked")
                    self.assertEqual(a["recommendation"]["criterion"], "High miles")
                    for route in a["routes"]:
                        self.assertAlmostEqual(
                            sum(route["summary"]["miles"].values()),
                            route["distance_mi"],
                        )

    def test_validation(self):
        for changes in [
            dict(origin=dict(latitude=95, longitude=0)),
            dict(load_lb="nan"),
            dict(load_lb=-1),
            dict(interval_mi=5),
            dict(departure="2026-12-10T09:00"),
            dict(destination=self.trip["origin"]),
            dict(timezone="Not/AZone"),
        ]:
            cache.clear()
            r = self.post(**changes)
            self.assertEqual(r.status_code, 400)
            self.assertIn("fields", r.data["error"])

    def test_zone_gap_and_both_fold_offsets(self):
        r = self.post(departure="2026-03-08T02:30:00-07:00")
        self.assertEqual(r.status_code, 400)
        for offset in ("-06:00", "-07:00"):
            r = self.post(departure="2026-11-01T01:30:00" + offset)
            self.assertEqual(r.status_code, 200)
            self.assertIsNone(r.data["recommendation"]["id"])

    def test_dedup_and_reverse(self):
        from planner.demo import Demo

        routes = Demo().routes(self.trip)
        with patch.object(
            Demo, "routes", return_value=[routes[0], routes[0], routes[2]]
        ):
            self.assertEqual(len(self.post().data["routes"]), 2)
        r = self.post(origin=self.trip["destination"], destination=self.trip["origin"])
        self.assertEqual(
            tuple(r.data["routes"][0]["geometry"]["coordinates"][0]), (-104.8202, 41.14)
        )

    def test_places_and_config(self):
        self.assertEqual(self.client.get("/api/config/").data["mode"], "demo")
        self.assertEqual(
            self.client.get("/api/places/", {"q": "den"}).data[0]["label"], "Denver, CO"
        )
        self.assertEqual(self.client.get("/api/places/", {"q": "ZZ"}).data, [])

    @override_settings(MODE="live")
    @patch.dict("os.environ", {"TOMTOM_KEY": "fixture-token"})
    def test_live_partial_failure_through_endpoint(self):
        raw = {
            "summary": {"lengthInMeters": 170000, "travelTimeInSeconds": 7200},
            "legs": [
                {
                    "points": [
                        {"longitude": -104.9903, "latitude": 39.7392},
                        {"longitude": -104.8202, "latitude": 41.14},
                    ]
                }
            ],
        }

        def dispatch(url, params):
            if "tomtom" in url:
                self.assertEqual(params["maxAlternatives"], 2)
                self.assertEqual(params["travelMode"], "truck")
                self.assertEqual(
                    params["extendedRouteRepresentation"], ["distance", "travelTime"]
                )
                return {"routes": [raw]}
            raise ProviderError("timeout", "The provider timed out.", 504)

        with patch("planner.live.fetch", side_effect=dispatch):
            r = self.post(timezone="UTC", departure="2099-12-10T09:00:00+00:00")
            self.assertEqual(r.status_code, 200)
            self.assertTrue(r.data["warnings"])
            self.assertEqual(r.data["routes"][0]["summary"]["status"], "Incomplete")
            self.assertIsNone(r.data["recommendation"]["id"])

    @override_settings(MODE="live")
    @patch.dict("os.environ", {"TOMTOM_KEY": ""})
    def test_configuration_failure(self):
        r = self.post(timezone="UTC", departure="2099-12-10T09:00:00+00:00")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.data["error"]["code"], "credentials")

    @override_settings(MODE="live")
    @patch.dict("os.environ", {"TOMTOM_KEY": "fake-key"})
    def test_upstream_schema_and_timeout(self):
        for payload, expected in [({"routes": [{}]}, 502), ({"routes": []}, 200)]:
            with patch("planner.live.fetch", return_value=payload):
                self.assertEqual(
                    self.post(
                        timezone="UTC", departure="2099-12-10T09:00:00+00:00"
                    ).status_code,
                    expected,
                )
        with patch(
            "planner.live.fetch",
            side_effect=ProviderError("timeout", "Retry the routing request.", 504),
        ):
            self.assertEqual(
                self.post(
                    timezone="UTC", departure="2099-12-10T09:00:00+00:00"
                ).status_code,
                504,
            )

    def test_quota_response(self):
        with patch(
            "planner.views.PlacesView.get",
            side_effect=ProviderError("quota", "Wait before retrying.", 429),
        ):
            r = self.client.get("/api/places/", {"q": "den"})
        self.assertEqual(r.status_code, 429)
        self.assertEqual(r.data["error"]["code"], "quota")

    def test_live_progress_and_batch_cache(self):
        raw = dict(
            summary=dict(lengthInMeters=16000, travelTimeInSeconds=840),
            legs=[
                dict(
                    points=[
                        dict(latitude=0, longitude=0),
                        dict(latitude=0, longitude=0.07),
                        dict(latitude=0, longitude=0.14),
                    ]
                )
            ],
            progress=[
                dict(pointIndex=i, distanceInMeters=m, travelTimeInSeconds=t)
                for i, m, t in [(0, 0, 0), (1, 8000, 650), (2, 16000, 840)]
            ],
        )
        route = tomtom_candidate(raw, 0)
        self.assertEqual(route.progress[1], (1, 8000, 650))
        coords = {(-104.0, 39.0), (-105.0, 39.0)}
        now = datetime.now(UTC)
        payload = {
            "hourly_units": {
                "wind_speed_10m": "mp/h",
                "rain": "mm",
                "showers": "mm",
                "snowfall": "cm",
            },
            "hourly": {
                "time": [0],
                "wind_speed_10m": [0],
                "rain": [0],
                "showers": [0],
                "snowfall": [0],
            },
        }
        with patch("planner.live.fetch", return_value=[payload, payload]) as upstream:
            live = Live()
            first, _ = live.weather(coords, now)
            second, _ = live.weather(coords, now)
        self.assertEqual(upstream.call_count, 1)
        self.assertEqual(set(first), set(second))
