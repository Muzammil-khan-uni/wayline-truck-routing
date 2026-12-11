"""Isolate browser checks from user configuration and the public demo rate limit."""

from config.settings import *  # noqa: F403

MODE = "demo"
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_THROTTLE_CLASSES": []}  # noqa: F405
