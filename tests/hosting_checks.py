"""Exercise the exact release middleware and bundle with isolated fake credentials."""

import base64
import os
import secrets
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import django
from django.core.cache import cache
from django.test import Client

ROOT = Path(__file__).resolve().parents[1]
HOST = "test-wayline.onrender.com"
PASSWORD = secrets.token_urlsafe(24)
KEY = secrets.token_hex(24)


def basic(password):
    raw = ("wayline:" + password).encode()
    return "Basic " + base64.b64encode(raw).decode()


class HostingTests(unittest.TestCase):
    def setUp(self):
        cache.clear()
        self.public = Client(HTTP_HOST=HOST)
        self.signed_in = Client(HTTP_HOST=HOST, HTTP_AUTHORIZATION=basic(PASSWORD))

    def test_health_is_public_and_uses_no_providers(self):
        with patch("planner.live.fetch") as fetch:
            response = self.public.get("/healthz/", secure=True)
            self.assertEqual(response.json(), {"status": "ok"})
            self.assertIn("no-store", response["Cache-Control"])
            self.assertEqual(
                self.public.head("/healthz/", secure=True).status_code, 200
            )
            self.assertEqual(
                self.public.post("/healthz/", secure=True).status_code, 405
            )
            fetch.assert_not_called()

    def test_access_required_before_api_and_frontend(self):
        with patch("planner.live.fetch") as fetch:
            for path in (
                "/",
                "/api/config/",
                "/api/places/?q=Denver",
                "/front-range.webp",
            ):
                denied = self.public.get(path, secure=True)
                self.assertEqual(denied.status_code, 401)
                self.assertIn("Basic", denied["WWW-Authenticate"])
            self.assertEqual(
                self.public.post("/api/route-analyses/", secure=True).status_code, 401
            )
            for bad in ("Basic $$$", "Bearer test", basic("incorrect")):
                result = self.public.get("/", secure=True, HTTP_AUTHORIZATION=bad)
                self.assertEqual(result.status_code, 401)
            fetch.assert_not_called()

    def test_https_host_and_response_headers(self):
        self.assertEqual(self.public.get("/healthz/").status_code, 301)
        self.assertEqual(
            self.signed_in.get("/", secure=True, HTTP_HOST="wrong.invalid").status_code,
            400,
        )
        result = self.signed_in.get("/api/config/", secure=True)
        self.assertEqual(result.json()["mode"], "live")
        self.assertEqual(result["X-Frame-Options"], "DENY")
        self.assertIn("max-age=", result["Strict-Transport-Security"])
        self.assertIn("frame-ancestors 'none'", result["Content-Security-Policy"])
        self.assertIn("no-store", result["Cache-Control"])
        self.assertNotIn(KEY, result.content.decode())
        self.assertNotIn(PASSWORD, result.content.decode())

    def test_cross_site_requests_cannot_spend_quota(self):
        with patch("planner.live.fetch") as fetch:
            for source in ("same-site", "cross-site"):
                response = self.signed_in.get(
                    "/api/places/?q=Denver", secure=True, HTTP_SEC_FETCH_SITE=source
                )
                self.assertEqual(response.status_code, 403)
            fetch.assert_not_called()

    def test_built_app_and_private_files(self):
        result = self.signed_in.get("/", secure=True)
        self.assertEqual(result.status_code, 200)
        html = b"".join(result.streaming_content)
        self.assertIn(b"/assets/index-", html)
        for path in (
            "/.env",
            "/backend/.env",
            "/backend/config/settings.py",
            "/src/main.tsx",
        ):
            self.assertEqual(self.signed_in.get(path, secure=True).status_code, 404)
        files = [p for p in (ROOT / "frontend/dist").rglob("*") if p.is_file()]
        for file in files:
            data = file.read_bytes()
            for secret in (KEY, PASSWORD, os.environ["DJANGO_SECRET_KEY"]):
                self.assertNotIn(secret.encode(), data)


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "backend"))
    os.environ.update(
        DJANGO_SETTINGS_MODULE="config.release",
        RENDER="true",
        RENDER_EXTERNAL_HOSTNAME=HOST,
        DJANGO_ALLOWED_HOSTS=HOST,
        DJANGO_SECRET_KEY=secrets.token_urlsafe(48),
        WAYLINE_MODE="live",
        TOMTOM_KEY=KEY,
        WAYLINE_ACCESS_PASSWORD=PASSWORD,
    )
    django.setup()
    unittest.main(verbosity=2)
