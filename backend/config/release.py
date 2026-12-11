"""Serve the compiled frontend and API from one host with Waitress."""

import os
from pathlib import Path
from secrets import token_urlsafe

from django.core.exceptions import ImproperlyConfigured

from . import settings as base
from .settings import *  # noqa: F403

DEBUG = False
ALLOWED_HOSTS = [host.strip() for host in base.ALLOWED_HOSTS if host.strip()]
if render_host := os.getenv("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(render_host)

if not os.getenv("DJANGO_SECRET_KEY"):
    if os.getenv("WAYLINE_BIND", "127.0.0.1") != "127.0.0.1":
        raise ImproperlyConfigured(
            "Set DJANGO_SECRET_KEY before serving outside localhost."
        )
    SECRET_KEY = token_urlsafe(48)

MIDDLEWARE = [
    *base.MIDDLEWARE,
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
]
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
WHITENOISE_ROOT = Path(__file__).resolve().parents[2] / "frontend" / "dist"
WHITENOISE_INDEX_FILE = True
WHITENOISE_ALLOW_ALL_ORIGINS = False
WHITENOISE_MAX_AGE = 0
WHITENOISE_IMMUTABLE_FILE_TEST = r"^/assets/[^/]+-[\w-]{8}\.(js|css|woff2)$"
if not (WHITENOISE_ROOT / "index.html").is_file():
    raise ImproperlyConfigured(
        "Missing frontend/dist. Run npm ci and npm run build in frontend."
    )
