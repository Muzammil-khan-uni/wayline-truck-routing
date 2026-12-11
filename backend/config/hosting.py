"""Access control and HTTP response headers for the single-service release."""

from base64 import b64decode
from binascii import Error
from secrets import compare_digest

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.utils.cache import add_never_cache_headers, patch_vary_headers
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe


@never_cache
@require_safe
def health(request):
    # Release startup validates the build and configuration. No paid API calls.
    return JsonResponse({"status": "ok"})


def authorized(header, password):
    scheme, _, value = header.partition(" ")
    if scheme.lower() != "basic":
        return False
    try:
        credentials = b64decode(value, validate=True)
    except (Error, ValueError):
        return False
    return compare_digest(credentials, ("wayline:" + password).encode("utf-8"))


class HostingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        password = settings.WAYLINE_ACCESS_PASSWORD
        locked = bool(password) and request.path_info != "/healthz/"
        api = request.path_info.startswith("/api/")
        if locked and not authorized(
            request.headers.get("Authorization", ""), password
        ):
            response = HttpResponse(status=401)
            response["WWW-Authenticate"] = 'Basic realm="Wayline", charset="UTF-8"'
        elif api and request.headers.get("Sec-Fetch-Site") in {
            "cross-site",
            "same-site",
        }:
            response = JsonResponse(
                {
                    "error": {
                        "code": "origin",
                        "message": "Use the planner on this host.",
                    }
                },
                status=403,
            )
        else:
            response = self.get_response(request)

        if api or locked:
            add_never_cache_headers(response)
        if locked:
            patch_vary_headers(response, ["Authorization"])
        response["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response["Content-Security-Policy"] = (
            "default-src 'self'; base-uri 'none'; object-src 'none'; "
            "frame-ancestors 'none'; form-action 'self'; "
            "img-src 'self' data: https://tile.openstreetmap.org; "
            "style-src 'self' 'unsafe-inline'"
        )
        return response
