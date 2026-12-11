from datetime import UTC, datetime, timedelta
from uuid import uuid4
from .corridor import BUFFER_KM, build_cells
from .geometry import M_PER_MILE
from .providers import ProviderError, Providers, point_key
from .risk import classify, recommend, summarize
from .weather import Forecast


def analyze(trip, provider: Providers, mode):
    now = datetime.now(UTC)
    candidates, routes, seen = [], [], set()
    warnings = []
    for r in provider.routes(trip):
        try:
            checkpoints = r.sample(trip["interval_mi"], trip["departure"])
            signature = tuple(point_key(p) for p in r.points)
            if signature in seen:
                continue
        except (ValueError, TypeError, IndexError) as exc:
            raise ProviderError(
                "unsupported_route",
                "Route geometry or timing is unsupported. Choose a regional trip of up to 500 miles.",
                422,
            ) from exc
        seen.add(signature)
        candidates.append(r)
        routes.append(
            dict(
                id=r.id,
                name=r.name,
                geometry=dict(type="LineString", coordinates=r.points),
                distance_mi=r.distance_m / M_PER_MILE,
                duration_s=r.duration_s,
                checkpoints=checkpoints,
                timing="Provider progress interpolation"
                if r.progress
                else "Total time proportional to distance",
            )
        )
    cells = build_cells(candidates)
    positions = {point_key(c["position"]) for r in routes for c in r["checkpoints"]}
    positions.update(point_key(c["position"]) for c in cells)
    data, warnings = provider.weather(positions, now) if positions else ({}, [])
    evaluated = datetime.now(UTC)
    empty = Forecast({}, None, provider.source)

    def at(pos, dt):
        return data.get(point_key(pos), empty).at(dt, evaluated)

    for r in routes:
        for c in r["checkpoints"]:
            c["weather"] = at(c["position"], c["eta"])
            c["risk"] = classify(c["weather"], trip["load_lb"])
            c["eta"] = c["eta"].isoformat()
        r["intervals"], r["summary"] = summarize(r["checkpoints"], r["distance_mi"])
    reference = provider.reference
    frames = []
    for h in range(49):
        dt = reference + timedelta(hours=h)
        frames.append(
            [classify(at(c["position"], dt), trip["load_lb"])["level"] for c in cells]
        )
    return dict(
        id=uuid4().hex,
        mode=mode,
        profile=provider.profile,
        source=provider.source,
        reference=reference.isoformat(),
        retrieved=evaluated.isoformat(),
        routes=routes,
        recommendation=recommend(routes),
        warnings=warnings,
        corridor=dict(buffer_km=BUFFER_KM, cells=cells, frames=frames),
    )
