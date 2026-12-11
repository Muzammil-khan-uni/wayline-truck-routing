"""Read-only provider check for a public Denver–Cheyenne trip."""

from datetime import UTC, datetime, timedelta
from django.core.management.base import BaseCommand, CommandError
from planner.analysis import analyze
from planner.live import Live
from planner.providers import ProviderError, point_key


class Command(BaseCommand):
    help = "Check live geocoding and weather, optionally run a full TomTom analysis."

    def add_arguments(self, parser):
        parser.add_argument(
            "--providers-only",
            action="store_true",
            help="Skip TomTom and the corridor-wide forecast.",
        )

    def handle(self, *args, **options):
        p = Live()
        try:
            cities = []
            for name, state in (("Denver", "Colorado"), ("Cheyenne", "Wyoming")):
                places = p.places(name)
                city = next(
                    (
                        item
                        for item in places
                        if state in item["label"] and item["label"].endswith("US")
                    ),
                    None,
                )
                if not city:
                    raise CommandError(
                        f"Place search could not resolve {name}, {state}."
                    )
                cities.append(city)
                self.stdout.write(f"Place: {city['label']} ({city['timezone']})")
            now = datetime.now(UTC)
            points = {point_key((c["longitude"], c["latitude"])) for c in cities}
            data, warnings = p.weather(points, now)
            if warnings or set(data) != points:
                raise CommandError("Forecast request failed: " + " ".join(warnings))
            for point, series in data.items():
                reading = series.at(now, datetime.now(UTC))
                if None in (
                    reading["wind_mph"],
                    reading["rain_in_hr"],
                    reading["snow_in_hr"],
                ):
                    raise CommandError(
                        f"Forecast has missing current-period measurements at {point}."
                    )
                self.stdout.write(
                    f"Weather: {point} · {len(series.rows)} hourly rows with current coverage"
                )
            if options["providers_only"]:
                return
            trip = dict(
                origin=cities[0],
                destination=cities[1],
                departure=now + timedelta(hours=2),
                load_lb=36000,
                interval_mi=25,
            )
            a = analyze(trip, p, "live")
            if not a["routes"]:
                raise CommandError(
                    "The route search returned no alternatives for the smoke trip."
                )
            self.stdout.write(
                f"{len(a['routes'])} routes, {len(a['corridor']['cells'])} cells, 49 frames."
            )
            for r in a["routes"]:
                self.stdout.write(
                    f"{r['name']}: {r['summary']['status']}, {len(r['checkpoints'])} checkpoints"
                )
            self.stdout.write(a["recommendation"]["reason"])
        except ProviderError as exc:
            raise CommandError(str(exc)) from None
