import math
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from django.conf import settings
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView, exception_handler
from .analysis import analyze
from .demo import Demo, FIXTURE
from .live import Live
from .providers import ProviderError


def error_response(exc, context):
    if isinstance(exc, ProviderError):
        return Response(
            {"error": {"code": exc.code, "message": str(exc)}}, status=exc.status
        )
    response = exception_handler(exc, context)
    if response is not None:
        fields = response.data if isinstance(exc, ValidationError) else {}
        detail = (
            "Check the highlighted trip fields."
            if fields
            else str(response.data.get("detail", "Request failed."))
        )
        response.data = {
            "error": {
                "code": getattr(exc, "default_code", "invalid"),
                "message": detail,
                "fields": fields,
            }
        }
    return response


class Finite(serializers.FloatField):
    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        if isinstance(data, bool) or not math.isfinite(value):
            raise ValidationError("Enter a finite number.")
        return value


class Place(serializers.Serializer):
    longitude = Finite(min_value=-180, max_value=180)
    latitude = Finite(min_value=-80, max_value=80)


class Trip(serializers.Serializer):
    origin = Place()
    destination = Place()
    departure = serializers.CharField(max_length=40)
    timezone = serializers.CharField(max_length=80)
    load_lb = Finite(min_value=0, max_value=200000)
    interval_mi = serializers.ChoiceField(choices=(10, 25, 50), default=25)
    scenario = serializers.ChoiceField(choices=FIXTURE["scenarios"], default="standard")

    def validate(self, data):
        try:
            zone = ZoneInfo(data["timezone"])
        except (ValueError, ZoneInfoNotFoundError):
            raise ValidationError({"timezone": "Choose a valid IANA time zone."})
        try:
            dt = datetime.fromisoformat(data["departure"])
            if dt.utcoffset() is None:
                raise ValueError
            # A local wall time and offset must round-trip in the specified zone.
            local = dt.astimezone(UTC).astimezone(zone)
            if (
                local.replace(tzinfo=None) != dt.replace(tzinfo=None)
                or local.utcoffset() != dt.utcoffset()
            ):
                raise ValueError
            data["departure"] = dt.astimezone(UTC)
        except (ValueError, OverflowError):
            raise ValidationError(
                {
                    "departure": "Include a valid local date and UTC offset matching the chosen zone."
                }
            )
        if data["origin"] == data["destination"]:
            raise ValidationError({"destination": "Choose a different destination."})
        if settings.MODE == "live" and data["departure"] < datetime.now(UTC):
            raise ValidationError(
                {"departure": "Choose a future departure for live routing."}
            )
        return data


class ConfigView(APIView):
    def get(self, request):
        demo = settings.MODE == "demo"
        return Response(
            dict(
                mode=settings.MODE,
                places=FIXTURE["places"] if demo else [],
                reference=Demo.reference.isoformat()
                if demo
                else datetime.now(UTC).isoformat(),
                scenarios=FIXTURE["scenarios"] if demo else [],
            )
        )


class PlacesView(APIView):
    throttle_scope = "places"

    def get(self, request):
        q = request.query_params.get("q", "").strip()
        if len(q) < 2 or len(q) > 80:
            return Response([])
        return Response((Demo() if settings.MODE == "demo" else Live()).places(q))


class AnalysisView(APIView):
    throttle_scope = "analysis"

    def post(self, request):
        s = Trip(data=request.data)
        s.is_valid(raise_exception=True)
        trip = s.validated_data
        provider = Demo(trip["scenario"]) if settings.MODE == "demo" else Live()
        return Response(analyze(trip, provider, settings.MODE))
