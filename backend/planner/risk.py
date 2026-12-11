"""Assessment rules. Values are never rounded before classification or ranking."""

import math

LEVELS = ("Low", "Moderate", "High", "Severe", "No Travel")
BUCKETS = (*LEVELS, "Unknown")
THRESHOLDS = {
    "wind_mph": (25, 35, 45, 55),
    "rain_in_hr": (0.10, 0.25, 0.50, 1.00),
    "snow_in_hr": (0.5, 1, 2, 3),
}


def classify(values, load_lb):
    reasons = []
    for hazard, (moderate, high, severe, stop) in THRESHOLDS.items():
        value = values.get(hazard)
        if value is None or not math.isfinite(value) or value < 0:
            reasons.append(
                dict(hazard=hazard, value=None, level="Unknown", override=None)
            )
            continue
        level = sum(value >= threshold for threshold in (moderate, high, severe))
        if value > stop or (hazard == "wind_mph" and value == stop):
            level = 4
        override = None
        if hazard == "wind_mph":
            if level == 3 and load_lb > 30000:
                level, override = (
                    4,
                    "Load exceeds 30,000 lb in the 45–<55 mph wind band",
                )
            elif level == 2 and load_lb > 40000:
                level, override = (
                    3,
                    "Load exceeds 40,000 lb in the 35–<45 mph wind band",
                )
        reasons.append(
            dict(hazard=hazard, value=value, level=LEVELS[level], override=override)
        )
    known = [r["level"] for r in reasons if r["level"] != "Unknown"]
    peak = max(known, key=LEVELS.index) if known else None
    complete = len(known) == len(reasons)
    return dict(
        level=peak if complete or peak == "No Travel" else "Unknown",
        known=peak,
        complete=complete,
        reasons=reasons,
    )


def summarize(checkpoints, distance):
    miles = dict.fromkeys(BUCKETS, 0.0)
    intervals = []
    for left, right in zip(checkpoints, checkpoints[1:]):
        ends = [left["risk"]["level"], right["risk"]["level"]]
        if "No Travel" in ends:
            level = "No Travel"
        elif "Unknown" in ends:
            level = "Unknown"
        else:
            level = max(ends, key=LEVELS.index)
        start, end = left["mile"], right["mile"]
        miles[level] += end - start
        intervals.append(dict(start_mi=start, end_mi=end, level=level))
    if not math.isclose(sum(miles.values()), distance, abs_tol=1e-7, rel_tol=0):
        raise ValueError("Interval distances do not reconcile")
    complete = sum(c["risk"]["complete"] for c in checkpoints)
    blocked = [c for c in checkpoints if c["risk"]["level"] == "No Travel"]
    status, reason, average = (
        "Eligible",
        "Full forecast coverage with no travel blocks.",
        None,
    )
    if blocked:
        status, reason = "Blocked", f"No Travel at mile {blocked[0]['mile']:.1f}."
    elif complete != len(checkpoints):
        status, reason = (
            "Incomplete",
            "Required weather is missing at one or more checkpoints.",
        )
    else:
        average = sum(i * miles[level] for i, level in enumerate(LEVELS[:4])) / distance
    return intervals, dict(
        miles=miles,
        average=average,
        status=status,
        reason=reason,
        complete=complete,
        total=len(checkpoints),
        arrival=checkpoints[-1]["eta"],
    )


def ranking_key(route):
    summary = route["summary"]
    return (
        summary["miles"]["Severe"],
        summary["miles"]["High"],
        summary["average"],
        route["duration_s"],
        route["id"],
    )


def recommend(routes):
    eligible = sorted(
        (r for r in routes if r["summary"]["status"] == "Eligible"), key=ranking_key
    )
    if not eligible:
        reason = (
            "The routing provider returned no routes."
            if not routes
            else "Every route is blocked or has incomplete forecasts."
        )
        return dict(id=None, reason=reason, criterion=None, eligible_ids=[])
    winner = eligible[0]
    criterion = "only eligible route"
    reason = "Only this route has complete coverage with no No Travel checkpoints."
    if len(eligible) > 1:
        other = eligible[1]
        labels = (
            "Severe miles",
            "High miles",
            "distance-weighted risk",
            "travel time",
            "stable route ID",
        )
        a, b = ranking_key(winner), ranking_key(other)
        idx = next(i for i in range(5) if a[i] != b[i])
        criterion = labels[idx]
        reason = f"{criterion[0].upper() + criterion[1:]} decided the comparison with {other['name']}."
        if idx < 2:
            risk = ("Severe", "High")[idx]
            reason = f"{winner['name']} has {a[idx]:.1f} {risk} miles compared with {b[idx]:.1f} on {other['name']}."
    return dict(
        id=winner["id"],
        reason=reason,
        criterion=criterion,
        eligible_ids=[r["id"] for r in eligible],
    )
