import React, { useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BookOpen,
  CloudSun,
  FlaskConical,
  Map,
  Navigation,
  RadioTower,
  Route as RouteIcon,
} from "lucide-react";
import { analyze, api, ApiError } from "./api";
import { TripForm, defaultTrip } from "./TripForm";
import { MapPanel } from "./MapPanel";
import { RouteCards, Checkpoints } from "./Results";
import { when } from "./time";
import type { Analysis, Config, Trip } from "./types";
import "@fontsource-variable/dm-sans";
import "./style.css";

function App() {
  const [config, setConfig] = useState<Config | null>(null),
    [retry, setRetry] = useState(0);
  const [result, setResult] = useState<{ data: Analysis; trip: Trip } | null>(
      null,
    ),
    [busy, setBusy] = useState(false),
    [dirty, setDirty] = useState(false);
  const [error, setError] = useState(""),
    [fields, setFields] = useState<Record<string, unknown>>({}),
    [selected, setSelected] = useState(""),
    [open, setOpen] = useState<number | null>(null);
  const [method, setMethod] = useState(false);
  const pending = useRef<AbortController | null>(null),
    revision = useRef(0),
    last = useRef<{ trip: Trip; version: number } | null>(null);
  const submit = useCallback(async (t: Trip, version = revision.current) => {
    pending.current?.abort();
    const ctrl = new AbortController();
    pending.current = ctrl;
    last.current = { trip: t, version };
    setBusy(true);
    setError("");
    setFields({});
    try {
      const data = await analyze(t, ctrl.signal);
      if (ctrl.signal.aborted) return;
      setResult({ data, trip: t });
      setSelected(data.recommendation.id || data.routes[0]?.id || "");
      setOpen(null);
      setDirty(revision.current !== version);
    } catch (e) {
      if (!ctrl.signal.aborted) {
        setError((e as Error).message);
        if (e instanceof ApiError) setFields(e.fields);
      }
    } finally {
      if (!ctrl.signal.aborted) setBusy(false);
    }
  }, []);
  useEffect(() => {
    const ctrl = new AbortController();
    setError("");
    api<Config>("/config/", { signal: ctrl.signal })
      .then((c) => {
        if (ctrl.signal.aborted) return;
        setConfig(c);
        const t = defaultTrip(c);
        if (t) void submit(t);
      })
      .catch((e) => {
        if (!ctrl.signal.aborted) setError(e.message);
      });
    return () => {
      ctrl.abort();
      pending.current?.abort();
    };
  }, [retry, submit]);
  function select(id: string) {
    setSelected(id);
    setOpen(null);
  }
  const route = result?.data.routes.find((r) => r.id === selected);
  return (
    <>
      <header className="topbar">
        <div className="shell nav">
          <a
            href="#planner"
            className="brand"
            aria-label="Wayline route planner"
          >
            <span className="brandmark">
              <RouteIcon size={22} />
            </span>
            Wayline
          </a>
          <span className="nav-divider" />
          {result && (
            <a className="nav-product" href="#routes">
              Compare routes
            </a>
          )}
          <button
            className="guide"
            aria-expanded={method}
            onClick={() => setMethod(!method)}
          >
            <BookOpen size={16} /> Planning guide
          </button>
        </div>
      </header>
      <main className="shell" id="planner">
        <div className="hero">
          <div>
            <h1>
              Trip planner<span>.</span>
            </h1>
            <p>
              Compare truck routes by weather exposure, load weight, and travel
              time.
            </p>
          </div>
          <span className="mode">
            {config?.mode === "live" ? (
              <RadioTower size={15} />
            ) : (
              <FlaskConical size={15} />
            )}{" "}
            {config
              ? config.mode === "demo"
                ? "Demo data"
                : "Live providers"
              : "Connecting"}
          </span>
        </div>
        {method && (
          <aside className="guide-box">
            <h2>Planning guide</h2>
            <p>
              Choose two places, a departure time, and a cargo load. Compare
              Severe miles first, then High miles, average risk, and travel
              time. A single No Travel checkpoint blocks its route. Missing
              readings make a route ineligible.
            </p>
            <p>
              Use the timeline to explore the corridor at one instant. Open a
              checkpoint for weather at the truck’s own ETA. Mileage estimates
              use the higher risk at each interval’s endpoints.
            </p>
            <button onClick={() => setMethod(false)}>Close guide</button>
          </aside>
        )}
        {error && (
          <div role="alert" className="alert">
            {error}{" "}
            <button
              onClick={() => {
                if (!config) setRetry((n) => n + 1);
                else if (last.current)
                  void submit(last.current.trip, last.current.version);
              }}
            >
              Retry {config ? "last analysis" : "connection"}
            </button>
          </div>
        )}
        {result && dirty && (
          <div className="notice" role="status">
            Trip details have changed. Results below use the last analyzed trip.
          </div>
        )}
        <div className="workspace">
          {config ? (
            <TripForm
              config={config}
              submit={submit}
              busy={busy}
              serverFields={fields}
              dirty={() => {
                revision.current++;
                setDirty(true);
                setFields({});
              }}
            />
          ) : (
            <div className="panel loading">Loading trip settings…</div>
          )}
          {result && result.data.routes.length > 0 ? (
            <MapPanel
              key={result.data.id}
              data={result.data}
              trip={result.trip}
              selected={selected}
              choose={select}
              pick={(id, i) => {
                setSelected(id);
                setOpen(i);
                document
                  .getElementById("checkpoints")
                  ?.scrollIntoView({ behavior: "smooth", block: "start" });
              }}
            />
          ) : (
            <div className="panel empty">
              <Map size={43} />
              <h2>
                {busy
                  ? "Analyzing the corridor…"
                  : result
                    ? "No routes returned"
                    : "Plan a trip"}
              </h2>
              <p>
                {busy
                  ? "Sampling weather at checkpoint arrival times."
                  : result
                    ? "Try another departure or choose a different trip."
                    : "Choose an origin and destination to compare truck routes."}
              </p>
            </div>
          )}
        </div>
        {result && (
          <>
            <div className="snapshot">
              <Navigation size={14} />
              <b>
                {result.trip.origin.label.split(",")[0]} →{" "}
                {result.trip.destination.label.split(",")[0]}
              </b>
              <span>
                {when(result.trip.departure, result.trip.timezone, true)} ·{" "}
                {result.trip.load_lb.toLocaleString("en-US")} lb · every{" "}
                {result.trip.interval_mi} mi
              </span>
            </div>
            {result.data.warnings.map((w) => (
              <div className="notice" key={w}>
                {w}
              </div>
            ))}
            <RouteCards
              data={result.data}
              selected={selected}
              choose={select}
              trip={result.trip}
            />
            {route && (
              <Checkpoints
                route={route}
                trip={result.trip}
                open={open}
                setOpen={setOpen}
              />
            )}
            <footer>
              <CloudSun size={17} />
              <div>
                <b>
                  {result.data.mode === "demo"
                    ? "Synthetic demo forecasts"
                    : "Weather by Open-Meteo · Place data by GeoNames"}
                </b>
                <p>
                  {result.data.profile}. Planning aid using wind, rain, and
                  snow. Check current road restrictions and advisories before
                  travel.
                </p>
                {result.data.mode === "live" && (
                  <a href="https://open-meteo.com/">Open-Meteo · CC BY 4.0</a>
                )}
              </div>
            </footer>
          </>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
