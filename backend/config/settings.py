import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

default_env = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(os.environ.get("WAYLINE_ENV_FILE", default_env))
MODE = os.getenv("WAYLINE_MODE", "demo")
if MODE not in {"demo", "live"}:
    raise ImproperlyConfigured("WAYLINE_MODE must be demo or live")
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY") or (
    "local-demo-only" if MODE == "demo" else ""
)
if not SECRET_KEY:
    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY for live service")
DEBUG = os.getenv("DJANGO_DEBUG", "false").lower() == "true"
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
INSTALLED_APPS = ["rest_framework", "planner"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]
USE_TZ = True
TIME_ZONE = "UTC"
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.ScopedRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"analysis": "6/min", "places": "45/min"},
    "EXCEPTION_HANDLER": "planner.views.error_response",
}
DATA_UPLOAD_MAX_MEMORY_SIZE = 16384

# Provider URLs can contain credentials. Suppress request-line info logs.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "loggers": {name: {"level": "WARNING"} for name in ("httpx", "httpcore")},
}
