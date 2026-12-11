from datetime import datetime
from typing import Protocol
from .geometry import Candidate
from .weather import Forecast


class ProviderError(Exception):
    def __init__(self, code, message, status=502):
        super().__init__(message)
        self.code, self.status = code, status


def point_key(point):
    return tuple(round(float(n), 5) for n in point)


class Providers(Protocol):
    profile: str
    source: str
    reference: datetime

    def places(self, query: str) -> list: ...
    def routes(self, trip: dict) -> list[Candidate]: ...
    def weather(
        self, positions: set, now: datetime
    ) -> tuple[dict[tuple, Forecast], list[str]]: ...
