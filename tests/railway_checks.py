"""Test the hosting contract before building the Railway image. No network I/O."""

import base64
import os
import secrets
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from django.test import Client
import django

DOMAIN = "wayline-offline-test.up.railway.app"
PASSWORD = secrets.token_urlsafe(24)


class RailwayHostTests(unittest.TestCase):
    def test_probe_uses_dedicated_hostname_without_provider_calls(self):
        with patch("planner.live.fetch") as fetch:
            c = Client(HTTP_HOST="healthcheck.railway.app")
            self.assertEqual(c.get("/healthz/", secure=True).json(), {"status": "ok"})
            self.assertEqual(c.get("/api/config/", secure=True).status_code, 401)
            fetch.assert_not_called()

    def test_root_api_and_origin(self):
        c = Client(HTTP_HOST=DOMAIN)
        self.assertEqual(c.get("/", secure=True).status_code, 401)
        self.assertEqual(c.get("/api/config/", secure=True).status_code, 401)
        token = base64.b64encode(("wayline:" + PASSWORD).encode()).decode()
        kwargs = {"secure": True, "HTTP_AUTHORIZATION": "Basic " + token}
        self.assertEqual(c.get("/", **kwargs).status_code, 200)
        self.assertEqual(c.get("/api/config/", **kwargs).json()["mode"], "live")
        self.assertEqual(c.get("/healthz/", HTTP_HOST="wrong.invalid", secure=True).status_code, 400)
        from django.conf import settings
        self.assertTrue(settings.ON_RAILWAY)
        self.assertFalse(settings.ON_RENDER)
        self.assertFalse(settings.DEBUG)


if __name__ == "__main__":
    for k in ("RENDER", "RENDER_EXTERNAL_HOSTNAME", "DJANGO_ALLOWED_HOSTS"):
        os.environ.pop(k, None)
    os.environ.update(
        RAILWAY_PROJECT_ID="test-only", RAILWAY_PUBLIC_DOMAIN=DOMAIN,
        DJANGO_SETTINGS_MODULE="config.release", WAYLINE_MODE="live",
        DJANGO_SECRET_KEY=secrets.token_urlsafe(48), TOMTOM_KEY=secrets.token_hex(20),
        WAYLINE_ACCESS_PASSWORD=PASSWORD,
    )
    django.setup()
    unittest.main(verbosity=2)
