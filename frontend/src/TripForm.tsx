import { useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  ArrowUpDown,
  Check,
  CircleDot,
  MapPin,
  Route as RouteIcon,
  SlidersHorizontal,
} from "lucide-react";
import type { Config, Place, Trip } from "./types";
import { api } from "./api";
import { resolveDeparture, wallTime } from "./time";

function PlaceField({
  label,
  value,
  choose,
  error,
}: {
  label: string;
  value: Place | null;
  choose: (p: Place | null) => void;
  error?: string;
}) {
  const [query, setQuery] = useState(value?.label || ""),
    [open, setOpen] = useState(false);
  const [items, setItems] = useState<Place[]>([]),
    [message, setMessage] = useState(""),
    [active, setActive] = useState(-1);
  const id = label.toLowerCase(),
    wrap = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (value) setQuery(value.label);
  }, [value]);
  useEffect(() => {
    if (!open) return;
    const controller = new AbortController();
    setItems([]);
    setActive(-1);
    setMessage(
      query.length < 2 ? "Type at least two characters." : "Searching…",
    );
    if (query.length < 2) return;
    const timer = setTimeout(
      () =>
        api<Place[]>("/places/?q=" + encodeURIComponent(query.split(",")[0]), {
          signal: controller.signal,
        })
          .then((rows) => {
            if (!controller.signal.aborted) {
              setItems(rows);
              setMessage(rows.length ? "" : "No matching places.");
            }
          })
          .catch((e) => {
            if (!controller.signal.aborted) setMessage(e.message);
          }),
      220,
    );
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, open]);
  function select(p: Place) {
    choose(p);
    setQuery(p.label);
    setOpen(false);
  }
  return (
    <div
      className="field place"
      ref={wrap}
      onBlur={(e) => {
        if (!wrap.current?.contains(e.relatedTarget)) setOpen(false);
      }}
    >
      <label htmlFor={id}>{label}</label>
      <div className="place-input">
        {id === "origin" ? <CircleDot size={15} /> : <MapPin size={15} />}
        <input
          id={id}
          role="combobox"
          aria-expanded={open}
          aria-controls={id + "-options"}
          aria-autocomplete="list"
          aria-activedescendant={
            open && active >= 0 ? id + "-option-" + active : undefined
          }
          autoComplete="off"
          value={query}
          placeholder={"Search " + id}
          onFocus={() => setOpen(true)}
          onChange={(e) => {
            setQuery(e.target.value);
            choose(null);
            setOpen(true);
          }}
          onKeyDown={(e) => {
            if (e.key === "Escape") {
              setOpen(false);
              return;
            }
            if (e.key === "ArrowDown" || e.key === "ArrowUp") {
              e.preventDefault();
              setOpen(true);
              setActive((i) =>
                Math.max(
                  0,
                  Math.min(
                    items.length - 1,
                    i + (e.key === "ArrowDown" ? 1 : -1),
                  ),
                ),
              );
            }
            if (e.key === "Enter" && open) {
              e.preventDefault();
              if (items.length) select(items[Math.max(active, 0)]);
            }
          }}
        />
      </div>
      {open && (
        <div
          className="suggestions"
          role="listbox"
          id={id + "-options"}
          aria-label={label + " matches"}
        >
          {items.map((p, i) => (
            <button
              type="button"
              role="option"
              id={id + "-option-" + i}
              aria-selected={i === active}
              key={p.label + p.latitude}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => select(p)}
            >
              {p.label}
            </button>
          ))}
          {message && <small>{message}</small>}
        </div>
      )}
      {error && <small className="error">{error}</small>}
    </div>
  );
}
export function defaultTrip(config: Config): Trip | null {
  if (config.mode !== "demo") return null;
  return {
    origin: config.places[0],
    destination: config.places[1],
    departure: resolveDeparture(
      wallTime(config.reference, "America/Denver"),
      "America/Denver",
    ),
    timezone: "America/Denver",
    load_lb: 36000,
    interval_mi: 25,
    scenario: "standard",
  };
}
export function TripForm({
  config,
  submit,
  dirty,
  busy,
  serverFields,
}: {
  config: Config;
  submit: (t: Trip) => void;
  dirty: () => void;
  busy: boolean;
  serverFields: Record<string, unknown>;
}) {
  const initial = defaultTrip(config);
  const [origin, setOrigin] = useState<Place | null>(initial?.origin || null),
    [destination, setDestination] = useState<Place | null>(
      initial?.destination || null,
    );
  const [zone, setZone] = useState(initial?.timezone || "UTC");
  // Show the same suggested instant when an origin changes the time zone.
  // Once the driver enters a local time, keep the entered wall clock value.
  const [suggestion] = useState(
    () =>
      initial?.departure ??
      new Date(Date.parse(config.reference) + 3600000).toISOString(),
  );
  const [enteredDate, setEnteredDate] = useState<string | null>(null);
  const date = enteredDate ?? wallTime(suggestion, zone);
  const [load, setLoad] = useState("36000"),
    [interval, setInterval] = useState(25),
    [scenario, setScenario] = useState("standard"),
    [fold, setFold] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const err = (name: string) =>
    errors[name] || (serverFields[name] ? String(serverFields[name]) : "");
  function chooseOrigin(p: Place | null) {
    setOrigin(p);
    if (p) {
      setZone(p.timezone);
      setFold("");
    }
    dirty();
  }
  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const issues: Record<string, string> = {};
    if (!origin) issues.origin = "Choose an origin from the suggestions.";
    if (!destination)
      issues.destination = "Choose a destination from the suggestions.";
    if (
      origin &&
      destination &&
      origin.longitude === destination.longitude &&
      origin.latitude === destination.latitude
    )
      issues.destination = "Choose a different destination.";
    if (
      !load.trim() ||
      !Number.isFinite(Number(load)) ||
      Number(load) < 0 ||
      Number(load) > 200000
    )
      issues.load_lb = "Enter 0–200,000 lb.";
    let departure = "";
    try {
      departure = resolveDeparture(date, zone, fold);
    } catch (e) {
      issues.departure = (e as Error).message;
    }
    setErrors(issues);
    if (!Object.keys(issues).length && origin && destination)
      submit({
        origin,
        destination,
        timezone: zone,
        departure,
        load_lb: Number(load),
        interval_mi: interval,
        scenario,
      });
  }
  const zones = Array.from(
    new Set([
      zone,
      "UTC",
      "America/Denver",
      "America/New_York",
      "Asia/Karachi",
      ...((
        Intl as unknown as { supportedValuesOf?: (s: string) => string[] }
      ).supportedValuesOf?.("timeZone") || []),
    ]),
  );
  return (
    <section className="panel trip">
      <div className="panel-title">
        <RouteIcon size={20} />
        <h2>Trip details</h2>
      </div>
      <form onSubmit={onSubmit} noValidate onChange={dirty}>
        <div className="stops">
          <PlaceField
            label="Origin"
            value={origin}
            choose={chooseOrigin}
            error={err("origin")}
          />
          <button
            type="button"
            className="swap"
            title="Swap origin and destination"
            aria-label="Swap origin and destination"
            disabled={!origin || !destination}
            onClick={() => {
              chooseOrigin(destination);
              setDestination(origin);
            }}
          >
            <ArrowUpDown size={14} />
          </button>
          <PlaceField
            label="Destination"
            value={destination}
            choose={(p) => {
              setDestination(p);
              dirty();
            }}
            error={err("destination")}
          />
        </div>
        <div className="field">
          <label htmlFor="date">Departure</label>
          <input
            id="date"
            type="datetime-local"
            value={date}
            onChange={(e) => {
              setEnteredDate(e.target.value);
              setFold("");
            }}
          />
          <select
            className="zone"
            aria-label="Departure time zone"
            value={zone}
            onChange={(e) => {
              setZone(e.target.value);
              setFold("");
            }}
          >
            {zones.map((z) => (
              <option key={z}>{z}</option>
            ))}
          </select>
          {err("departure") && (
            <small className="error">{err("departure")}</small>
          )}
          {err("timezone") && (
            <small className="error">{err("timezone")}</small>
          )}
          {errors.departure?.includes("twice") && (
            <select
              aria-label="Time occurrence"
              value={fold}
              onChange={(e) => setFold(e.target.value)}
            >
              <option value="">Choose occurrence</option>
              <option value="earlier">First occurrence</option>
              <option value="later">Second occurrence</option>
            </select>
          )}
        </div>
        <div className="field">
          <label htmlFor="weight">Load weight</label>
          <div className="unit-input">
            <input
              id="weight"
              inputMode="decimal"
              value={load}
              onChange={(e) => setLoad(e.target.value)}
            />
            <span>lb</span>
          </div>
          {err("load_lb") && <small className="error">{err("load_lb")}</small>}
        </div>
        <fieldset>
          <legend>Checkpoint interval</legend>
          <div className="segments">
            {[10, 25, 50].map((n) => (
              <label key={n} className={n === interval ? "on" : ""}>
                <input
                  type="radio"
                  name="interval"
                  value={n}
                  checked={interval === n}
                  onChange={() => setInterval(n)}
                />
                {n === interval && <Check size={12} />} {n} mi
              </label>
            ))}
          </div>
        </fieldset>
        {config.mode === "demo" && (
          <details className="scenario">
            <summary>
              <SlidersHorizontal size={13} /> Demo scenario
            </summary>
            <select
              aria-label="Demo scenario"
              value={scenario}
              onChange={(e) => setScenario(e.target.value)}
            >
              {config.scenarios.map((s, i) => (
                <option key={s} value={s}>
                  {
                    [
                      "Standard comparison",
                      "Incomplete forecasts",
                      "Two routes returned",
                      "No routes returned",
                    ][i]
                  }
                </option>
              ))}
            </select>
          </details>
        )}
        <button className="primary" disabled={busy}>
          {busy ? "Analyzing routes…" : "Analyze routes"}
          <ArrowRight size={16} />
        </button>
      </form>
    </section>
  );
}
