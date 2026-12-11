import { useState } from "react";
import {
  ArrowDownRight,
  ArrowRight,
  Check,
  ChevronDown,
  Clock3,
  Flag,
  Milestone,
  ShieldCheck,
  TriangleAlert,
} from "lucide-react";
import {
  colors,
  levels,
  paths,
  type Analysis,
  type Checkpoint,
  type RouteData,
  type Trip,
} from "./types";
import { travel, when } from "./time";
export function Reading({ c, zone }: { c: Checkpoint; zone: string }) {
  return (
    <div className="reading">
      <div className="readings">
        {c.risk.reasons.map((r) => (
          <div key={r.hazard}>
            <small>
              {
                {
                  wind_mph: "Sustained wind",
                  rain_in_hr: "Liquid rain",
                  snow_in_hr: "Snowfall depth",
                }[r.hazard]
              }
            </small>
            <strong>
              {r.value === null
                ? "Unavailable"
                : r.value.toFixed(r.hazard === "wind_mph" ? 1 : 3) +
                  " " +
                  (r.hazard === "wind_mph" ? "mph" : "in/hr")}
            </strong>
            <span>
              {r.level}
              {r.override ? " · " + r.override : ""}
            </span>
          </div>
        ))}
      </div>
      <small>
        Known peak: {c.risk.known || "Unavailable"} ·{" "}
        {c.risk.complete ? "Complete readings" : "Incomplete readings"} ·{" "}
        {c.weather.source}
        <br />
        Rain and snow hour ending {when(c.weather.valid_end, zone, true)} · Wind
        at {when(c.weather.wind_at, zone, true)} · Retrieved{" "}
        {c.weather.retrieved
          ? when(c.weather.retrieved, zone, true)
          : "Unavailable"}
      </small>
    </div>
  );
}
export function RouteCards({
  data,
  selected,
  choose,
  trip,
}: {
  data: Analysis;
  selected: string;
  choose: (s: string) => void;
  trip: Trip;
}) {
  return (
    <section id="routes">
      <div className="section-title">
        <h2>Route comparison</h2>
        <span>{data.routes.length} of 3 requested routes</span>
      </div>
      <div className="recommend" role="status">
        {data.recommendation.id ? (
          <ShieldCheck size={23} />
        ) : (
          <TriangleAlert size={23} />
        )}
        <div>
          <strong>
            {data.recommendation.id
              ? "Recommended · " +
                data.routes.find((r) => r.id === data.recommendation.id)?.name
              : "No eligible recommendation"}
          </strong>
          <p>{data.recommendation.reason}</p>
        </div>
      </div>
      <div className="route-cards">
        {data.routes.map((r, i) => (
          <button
            key={r.id}
            className={"route-card " + (selected === r.id ? "selected" : "")}
            aria-pressed={selected === r.id}
            onClick={() => choose(r.id)}
          >
            <div className="card-meta">
              <span className="route-id" style={{ color: paths[i] }}>
                {" "}
                <i style={{ background: paths[i] }} /> Route{" "}
                {String(i + 1).padStart(2, "0")}
              </span>
              <span className={"status " + r.summary.status.toLowerCase()}>
                {r.summary.status === "Eligible" ? (
                  <Check size={12} />
                ) : (
                  <TriangleAlert size={12} />
                )}{" "}
                {r.summary.status}
              </span>
            </div>
            <h3>{r.name}</h3>
            <div className="metrics">
              <span>
                <Milestone />
                {r.distance_mi.toFixed(1)} mi
              </span>
              <span>
                <Clock3 />
                {travel(r.duration_s)}
              </span>
            </div>
            <div className="risk-bar">
              {r.intervals.map((v) => (
                <i
                  key={v.start_mi}
                  title={
                    v.start_mi.toFixed(1) +
                    "–" +
                    v.end_mi.toFixed(1) +
                    " mi · " +
                    v.level
                  }
                  style={{
                    width:
                      ((v.end_mi - v.start_mi) / r.distance_mi) * 100 + "%",
                    background: colors[v.level],
                  }}
                />
              ))}
            </div>
            <small>Arrive {when(r.summary.arrival, trip.timezone, true)}</small>
            <div className="card-bottom">
              {r.id === selected ? "Viewing checkpoints" : "View checkpoints"}{" "}
              <ArrowRight size={14} />
            </div>
          </button>
        ))}
      </div>
    </section>
  );
}
export function Checkpoints({
  route,
  trip,
  open,
  setOpen,
}: {
  route: RouteData;
  trip: Trip;
  open: number | null;
  setOpen: (n: number | null) => void;
}) {
  const [metrics, setMetrics] = useState(false);
  return (
    <section className="panel checkpoints" id="checkpoints">
      <div className="section-title">
        <div>
          <div className="eyeline">
            <Flag size={12} /> SELECTED ROUTE
          </div>
          <h2>{route.name}</h2>
        </div>
        <span>{route.checkpoints.length} checkpoints</span>
      </div>
      <div className="summary-strip">
        <span>
          Coverage{" "}
          <b>
            {route.summary.complete}/{route.summary.total}
          </b>
        </span>
        <span>
          Average risk{" "}
          <b>{route.summary.average?.toFixed(2) ?? "Unavailable"}</b>
        </span>
        <button onClick={() => setMetrics(!metrics)} aria-expanded={metrics}>
          Risk mileage <ChevronDown size={13} />
        </button>
      </div>
      {metrics && (
        <div className="mile-grid">
          {levels.map((l) => (
            <div key={l}>
              <i style={{ background: colors[l] }} />
              {l}
              <b>{route.summary.miles[l].toFixed(1)} mi</b>
            </div>
          ))}
        </div>
      )}
      <p className="detail-note">
        {route.summary.reason} {route.timing}.
      </p>
      <div className="checkpoint-head">
        <span>Checkpoint</span>
        <span>Arrival</span>
        <span>Weather risk</span>
      </div>
      {route.checkpoints.map((c, i) => (
        <div key={i} className="checkpoint">
          <button
            className="checkpoint-row"
            aria-expanded={open === i}
            onClick={() => setOpen(open === i ? null : i)}
          >
            <span className="mile">
              <ArrowDownRight size={14} />
              {i === 0
                ? "Origin"
                : i === route.checkpoints.length - 1
                  ? "Destination"
                  : "Mile " + c.mile.toFixed(0)}{" "}
              <small>
                {(i === 0 || i === route.checkpoints.length - 1) &&
                  c.mile.toFixed(1) + " mi"}
              </small>
            </span>
            <span>{when(c.eta, trip.timezone, true)}</span>
            <span className="risk-text">
              <i style={{ background: colors[c.risk.level] }} />
              {c.risk.level}
              <ChevronDown size={13} />
            </span>
          </button>
          {open === i && <Reading c={c} zone={trip.timezone} />}
        </div>
      ))}
    </section>
  );
}
