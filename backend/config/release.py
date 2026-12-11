"""Serve the compiled frontend and API from one host with Waitress."""

import os
import re
from pathlib import Path
from secrets import token_urlsafe

from django.core.exceptions import ImproperlyConfigured

from . import settings as base
from .settings import *  # noqa: F403

DEBUG = False
ON_RENDER = os.getenv("RENDER") == "true"
ON_RAILWAY = bool(os.getenv("RAILWAY_PROJECT_ID")) or os.getenv("WAYLINE_PLATFORM") == "railway"
HOSTED = ON_RENDER or ON_RAILWAY
ALLOWED_HOSTS = [host.strip() for host in base.ALLOWED_HOSTS if host.strip()]
if HOSTED and not os.getenv("DJANGO_ALLOWED_HOSTS"):
    ALLOWED_HOSTS = []
if render_host := os.getenv("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(render_host)
if ON_RAILWAY:
    # The service can boot before a public domain is generated.
    if railway_host := os.getenv("RAILWAY_PUBLIC_DOMAIN"):
        ALLOWED_HOSTS.append(railway_host)
    ALLOWED_HOSTS.append("healthcheck.railway.app")

if not os.getenv("DJANGO_SECRET_KEY"):
    if HOSTED or os.getenv("WAYLINE_BIND", "127.0.0.1") != "127.0.0.1":
        raise ImproperlyConfigured(
            "Set DJANGO_SECRET_KEY before serving outside localhost."
        )
    SECRET_KEY = token_urlsafe(48)

WAYLINE_ACCESS_PASSWORD = ""
if HOSTED:
    if not ALLOWED_HOSTS or any(
        not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]*", host) for host in ALLOWED_HOSTS
    ):
        raise ImproperlyConfigured("Set exact hostnames for this hosted service.")
    if len(base.SECRET_KEY.strip()) < 32:
        raise ImproperlyConfigured("Generate a strong DJANGO_SECRET_KEY for the hosted service.")
    # The platform terminates TLS. Waitress uses the public URL scheme.
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 3600
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_SECURE = True
    WAYLINE_ACCESS_PASSWORD = os.getenv("WAYLINE_ACCESS_PASSWORD", "")
    if base.MODE == "live" and not os.getenv("TOMTOM_KEY", "").strip():
        raise ImproperlyConfigured(
            "Set TOMTOM_KEY before enabling hosted live mode."
        )
    if base.MODE == "live" or WAYLINE_ACCESS_PASSWORD:
        if len(WAYLINE_ACCESS_PASSWORD.strip()) < 16:
            raise ImproperlyConfigured(
                "Set a private WAYLINE_ACCESS_PASSWORD of at least 16 characters."
            )
        if WAYLINE_ACCESS_PASSWORD in {
            base.SECRET_KEY,
            os.getenv("TOMTOM_KEY"),
            os.getenv("OPEN_METEO_KEY"),
        }:
            raise ImproperlyConfigured("Choose a separate access password for Wayline.")

MIDDLEWARE = [
    *base.MIDDLEWARE,
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "config.hosting.HostingMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
]
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
WHITENOISE_ROOT = Path(__file__).resolve().parents[2] / "frontend" / "dist"
WHITENOISE_INDEX_FILE = True
WHITENOISE_ALLOW_ALL_ORIGINS = False
WHITENOISE_MAX_AGE = 0
WHITENOISE_IMMUTABLE_FILE_TEST = r"^/assets/[^/]+-[\w-]{8}\.(js|css|woff2)$"
if not (WHITENOISE_ROOT / "index.html").is_file() or not any(
    (WHITENOISE_ROOT / "assets").glob("index-*.js")
):
    raise ImproperlyConfigured(
        "Missing frontend/dist. Run npm ci and npm run build in frontend."
    )
