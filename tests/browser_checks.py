"""Run after npm ci && npm run build. Launches local services for the test only."""

import os
import shutil
import subprocess
import sys
import time
import unittest
from contextlib import ExitStack
from io import BytesIO
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

from PIL import Image, ImageChops
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:4183"


def start(stack, args, cwd, env):
    process = subprocess.Popen(
        args, cwd=cwd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    def stop():
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

    stack.callback(stop)
    return process


def wait_for_api(origin, *processes):
    local = build_opener(ProxyHandler({}))
    for _ in range(80):
        if any(process.poll() is not None for process in processes):
            raise RuntimeError(
                f"Server startup failed for {origin}. Check ports, dependencies and the frontend build."
            )
        try:
            with local.open(origin + "/api/config/", timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.15)
    raise RuntimeError(f"The local API at {origin} did not become ready.")


class BrowserFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.resources = ExitStack()
        cls.addClassCleanup(cls.resources.close)
        env = {
            **os.environ,
            "DJANGO_SETTINGS_MODULE": "planner.tests.browser_settings",
            "WAYLINE_MODE": "demo",
        }
        backend = os.environ.get("WAYLINE_BACKEND_PYTHON", sys.executable)
        api = start(
            cls.resources,
            [backend, "manage.py", "runserver", "127.0.0.1:8000", "--noreload"],
            ROOT / "backend",
            env,
        )
        app = start(
            cls.resources,
            [
                shutil.which("node") or "node",
                "node_modules/vite/bin/vite.js",
                "preview",
                "--port",
                "4183",
                "--strictPort",
                "--host",
                "127.0.0.1",
            ],
            ROOT / "frontend",
            env,
        )
        wait_for_api(BASE, api, app)
        pw = cls.resources.enter_context(sync_playwright())
        cls.browser = pw.chromium.launch(
            headless=True,
            executable_path=os.environ.get("WAYLINE_CHROMIUM") or None,
            args=["--disable-dev-shm-usage"],
        )
        cls.resources.callback(cls.browser.close)

    def new_page(self, width=1360):
        context = self.browser.new_context(
            viewport={"width": width, "height": 900}, reduced_motion="reduce"
        )
        self.addCleanup(context.close)
        page = context.new_page()
        self.errors = []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        return page

    def page(self, width=1360):
        page = self.new_page(width)
        page.goto(BASE)
        expect(page.get_by_text("Recommended · Foothills route")).to_be_visible()
        return page

    def flow(self, width):
        p = self.page(width)
        self.assertEqual(p.locator(".route-card").count(), 3)
        self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), width)
        self.assertTrue(
            p.locator(".leaflet-image-layer").evaluate(
                "el => el.complete && el.naturalWidth > 0"
            )
        )
        p.get_by_role("button", name="Zoom in", exact=True).click()
        p.get_by_role("button", name="Fit all routes").click()
        p.locator(".endpoint").first.click()
        expect(p.locator(".leaflet-popup")).to_contain_text("Sustained wind")
        p.get_by_role("button", name="Open checkpoint details").click()
        expect(p.locator(".reading")).to_contain_text("Sustained wind")
        p.locator(".route-card").nth(1).click()
        expect(p.locator("#checkpoints h2")).to_have_text("Interstate route")
        p.locator(".checkpoint-row").nth(2).focus()
        p.keyboard.press("Enter")
        expect(p.locator(".reading")).to_contain_text("Sustained wind")
        p.get_by_role("button", name="Risk mileage").click()
        expect(p.locator(".mile-grid")).to_contain_text("50.0 mi")
        risk_layer = p.get_by_role("button", name="Risk layer")
        tile = p.locator(".map-wrap")

        def pixels():
            return Image.open(BytesIO(tile.screenshot())).convert("RGB")

        shown = pixels()
        risk_layer.click()
        hidden = pixels()
        delta = ImageChops.difference(shown, hidden).convert("L")
        self.assertGreater(
            sum(delta.histogram()[12:]), 500, "Weather overlay must actually be visible"
        )
        risk_layer.click()

        def map_position():
            return p.locator(".leaflet-image-layer").evaluate("""img=>{
                  const r=img.getBoundingClientRect(),map=img.closest(".leaflet-container").getBoundingClientRect();
                  return [r.x-map.x,r.y-map.y,r.width,r.height].map(Math.round);
                }""")

        initial_position = map_position()
        requests = []
        p.on("request", lambda r: requests.append(r.url))
        slider = p.get_by_role("slider")
        slider.focus()
        for _ in range(12):
            p.keyboard.press("ArrowRight")
        changed = pixels()
        self.assertGreater(
            sum(ImageChops.difference(changed, shown).convert("L").histogram()[12:]),
            100,
        )
        p.keyboard.press("End")
        expect(p.locator('output[for="offset"]')).to_have_text("+48 h")
        expect(p.locator("#checkpoints h2")).to_have_text("Interstate route")
        expect(p.get_by_text("Recommended · Foothills route")).to_be_visible()
        self.assertEqual(
            requests, [], "Slider changes must generate zero network requests"
        )
        self.assertEqual(
            map_position(), initial_position, "Map position and zoom must stay fixed"
        )
        p.get_by_label("Load weight").fill("41000")
        expect(p.get_by_text("Trip details have changed.", exact=False)).to_be_visible()
        expect(p.locator(".snapshot")).to_contain_text("36,000 lb")
        p.locator('input[name="interval"][value="10"]').check()
        p.get_by_role("button", name="Analyze routes").click()
        expect(p.locator(".snapshot")).to_contain_text("41,000 lb · every 10 mi")
        self.assertEqual(self.errors, [])

    def test_desktop(self):
        self.flow(1360)

    def test_phone(self):
        self.flow(390)

    def test_single_origin_release(self):
        origin = "http://127.0.0.1:4184"
        with ExitStack() as servers:
            process = start(
                servers,
                [os.environ.get("WAYLINE_BACKEND_PYTHON", sys.executable), "serve.py"],
                ROOT / "backend",
                {
                    **os.environ,
                    "PORT": "4184",
                    "WAYLINE_MODE": "demo",
                    "WAYLINE_BIND": "127.0.0.1",
                    "DJANGO_ALLOWED_HOSTS": "127.0.0.1,localhost",
                },
            )
            wait_for_api(origin, process)
            page = self.new_page()
            urls = []
            page.on("request", lambda request: urls.append(request.url))
            page.goto(origin)
            expect(page.get_by_text("Recommended · Foothills route")).to_be_visible()
            expect(page.locator(".route-card")).to_have_count(3)
            self.assertIn(origin + "/api/route-analyses/", urls)
            self.assertIn(origin + "/front-range.webp", urls)
            self.assertTrue(all(url.startswith(origin + "/") for url in urls))
            self.assertTrue(
                page.locator(".leaflet-image-layer").evaluate(
                    "img => img.complete && img.naturalWidth > 0"
                )
            )
            page.get_by_role("slider").focus()
            page.keyboard.press("End")
            expect(page.locator('output[for="offset"]')).to_have_text("+48 h")
            for path in ["/.env", "/backend/.env", "/src/main.tsx", "/api/missing/"]:
                self.assertEqual(page.request.get(origin + path).status, 404)
            self.assertEqual(self.errors, [])

    def test_live_suggestion_converts_time_zone_and_preserves_manual_edits(self):
        page = self.new_page()
        page.route(
            "**/api/config/",
            lambda route: route.fulfill(
                json={
                    "mode": "live",
                    "reference": "2026-12-10T22:48:13+00:00",
                    "places": [],
                    "scenarios": [],
                }
            ),
        )
        places = [
            {
                "label": "Denver, CO",
                "timezone": "America/Denver",
                "longitude": -104.9903,
                "latitude": 39.7392,
            },
            {
                "label": "Karachi, PK",
                "timezone": "Asia/Karachi",
                "longitude": 67.01,
                "latitude": 24.86,
            },
        ]
        page.route("**/api/places/**", lambda route: route.fulfill(json=places))
        page.goto(BASE)
        date = page.get_by_label("Departure", exact=True)
        origin = page.get_by_label("Origin", exact=True)
        zone = page.get_by_label("Departure time zone")
        expect(date).to_have_value("2026-12-10T23:48")
        origin.fill("Den")
        page.get_by_role("option", name="Denver, CO").click()
        expect(zone).to_have_value("America/Denver")
        expect(date).to_have_value("2026-12-10T16:48")
        origin.fill("Kar")
        page.get_by_role("option", name="Karachi, PK").click()
        expect(date).to_have_value("2026-12-11T04:48")
        date.fill("2026-12-12T10:15")
        origin.fill("Den")
        page.get_by_role("option", name="Denver, CO").click()
        expect(zone).to_have_value("America/Denver")
        expect(date).to_have_value("2026-12-12T10:15")
        self.assertEqual(self.errors, [])

    def test_missing_forecast_frame_and_partial_frame(self):
        page = self.new_page()

        def drop_samples(route):
            response = route.fetch()
            data = response.json()
            frames = data["corridor"]["frames"]
            frames[47] = frames[47][:-2]
            frames.pop()
            route.fulfill(response=response, json=data)

        page.route("**/api/route-analyses/", drop_samples)
        page.goto(BASE)
        slider = page.get_by_role("slider")
        slider.focus()
        page.keyboard.press("End")
        expect(page.locator(".forecast .note")).to_contain_text("37 of 37")
        page.keyboard.press("ArrowLeft")
        expect(page.locator(".forecast .note")).to_contain_text("2 of 37")
        page.keyboard.press("Home")
        expect(page.locator(".forecast .note")).to_have_count(0)
        expect(page.get_by_text("Recommended · Foothills route")).to_be_visible()
        self.assertEqual(self.errors, [])

    def test_duration_and_arrival_preserve_seconds_across_midnight(self):
        page = self.page(390)

        def add_partial_minute(route):
            response = route.fetch()
            data = response.json()
            # Simulate a provider returning 2h 04m 45s for an 11:48 PM MST departure.
            candidate = data["routes"][1]
            candidate["duration_s"] = 7485
            arrival = "2026-12-11T08:52:45+00:00"
            candidate["summary"]["arrival"] = arrival
            candidate["checkpoints"][-1]["eta"] = arrival
            route.fulfill(response=response, json=data)

        page.route("**/api/route-analyses/", add_partial_minute)
        page.get_by_label("Departure", exact=True).fill("2026-12-10T23:48")
        page.get_by_role("button", name="Analyze routes").click()
        card = page.locator(".route-card").nth(1)
        expect(card).to_contain_text("2h 04m 45s")
        expect(card).to_contain_text("Dec 11, 1:52:45 AM MST")
        card.click()
        expect(page.locator(".checkpoint-row").last).to_contain_text(
            "Dec 11, 1:52:45 AM MST"
        )
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertEqual(self.errors, [])

    def test_places_validation_empty_and_partial(self):
        p = self.page()
        p.get_by_label("Origin", exact=True).fill("Denv")
        expect(p.get_by_role("option", name="Denver, CO")).to_be_visible()
        p.keyboard.press("ArrowDown")
        p.keyboard.press("Enter")
        expect(p.get_by_label("Origin", exact=True)).to_have_value("Denver, CO")
        p.get_by_label("Load weight").fill("-1")
        p.get_by_role("button", name="Analyze routes").click()
        expect(p.get_by_text("Enter 0–200,000 lb.")).to_be_visible()
        p.get_by_label("Load weight").fill("36000")
        p.locator("summary").filter(has_text="Demo scenario").click()
        scenario = p.get_by_label("Demo scenario", exact=True)
        for name, count in [("two-routes", 2), ("incomplete", 3), ("no-routes", 0)]:
            scenario.select_option(name)
            with p.expect_response(lambda r: "route-analyses" in r.url):
                p.get_by_role("button", name="Analyze routes").click()
            expect(p.locator(".route-card")).to_have_count(count)
            if name == "incomplete":
                expect(p.get_by_text("No eligible recommendation")).to_be_visible()
                p.get_by_role("slider").focus()
                p.keyboard.press("End")
                expect(
                    p.get_by_text("cells have unavailable weather", exact=False)
                ).to_be_visible()
            if not count:
                expect(
                    p.get_by_role("heading", name="No routes returned")
                ).to_be_visible()
        self.assertEqual(self.errors, [])

    def test_keyboard_dst_and_retry(self):
        p = self.page()
        p.get_by_label("Departure", exact=True).fill("2026-03-08T02:30")
        p.get_by_role("button", name="Analyze routes").click()
        expect(p.get_by_text("daylight-saving gap", exact=False)).to_be_visible()
        p.get_by_label("Departure", exact=True).fill("2026-11-01T01:30")
        p.get_by_role("button", name="Analyze routes").click()
        p.get_by_label("Time occurrence").select_option("later")
        p.get_by_role("button", name="Analyze routes").click()
        expect(p.locator(".snapshot")).to_contain_text("1:30 AM MST")
        p.route(
            "**/api/route-analyses/",
            lambda route: route.fulfill(
                status=504,
                json={"error": {"code": "timeout", "message": "Provider timed out."}},
            ),
        )
        p.get_by_role("button", name="Analyze routes").click()
        expect(p.get_by_role("alert")).to_contain_text("Provider timed out")
        p.unroute("**/api/route-analyses/")
        p.get_by_role("button", name="Retry last analysis").click()
        expect(p.get_by_role("alert")).to_have_count(0)
        expect(p.get_by_role("button", name="Analyze routes")).to_be_enabled()
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
