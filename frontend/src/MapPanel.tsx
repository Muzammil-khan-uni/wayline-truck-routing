import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import {
  Clock3,
  Layers2,
  LocateFixed,
  Map as MapIcon,
  Minus,
  Plus,
  Wind,
} from "lucide-react";
import {
  colors,
  levels,
  paths,
  type Analysis,
  type Level,
  type Trip,
} from "./types";
import { when, travel } from "./time";

const latlng = (point: number[]): L.LatLngTuple => [point[1], point[0]];
function textNode(text: string) {
  const node = document.createElement("span");
  node.textContent = text;
  return node;
}
function terrain(map: L.Map) {
  const group = L.layerGroup().addTo(map);
  L.imageOverlay(
    "/front-range.webp",
    [
      [36.59788913307021, -109.6875],
      [43.06888777416962, -99.84375],
    ],
    {
      pane: "tilePane",
      attribution:
        'Terrain: <a href="https://github.com/tilezen/joerd/blob/master/docs/attribution.md">Mapzen / USGS</a>',
    },
  ).addTo(group);
  L.polyline(
    [
      [41, -109.69],
      [41, -99.85],
    ],
    { color: "#74867b", weight: 1, dashArray: "5 6", interactive: false },
  ).addTo(group);
  const labels: [number, number, string, string][] = [
    [40.015, -105.3, "Boulder", "town"],
    [40.6, -105.13, "Fort Collins", "town"],
    [40.425, -104.65, "Greeley", "town"],
    [40.16, -105.1, "Longmont", "minor"],
    [40.38, -105.15, "Loveland", "minor"],
    [40.08, -104.77, "Fort Lupton", "minor"],
    [41.1, -105.5, "WYOMING", "region"],
    [40.89, -105.5, "COLORADO", "region"],
    [40.4, -105.78, "FRONT RANGE", "range"],
    [40.32, -103.98, "HIGH PLAINS", "range"],
    [41.3, -105.59, "Laramie", "town"],
    [39.86, -104.47, "Bennett", "minor"],
    [40.75, -104.06, "Briggsdale", "minor"],
    [39.76, -105.48, "Idaho Springs", "minor"],
  ];
  for (const [lat, lon, name, kind] of labels) {
    const tag = textNode(name);
    L.marker([lat, lon], {
      icon: L.divIcon({
        className: "atlas " + kind,
        html: tag,
        iconSize: [0, 0],
      }),
      interactive: false,
      keyboard: false,
    }).addTo(group);
  }
  return group;
}
export function MapPanel({
  data,
  trip,
  selected,
  choose,
  pick,
}: {
  data: Analysis;
  trip: Trip;
  selected: string;
  choose: (id: string) => void;
  pick: (id: string, index: number) => void;
}) {
  const mount = useRef<HTMLDivElement>(null),
    map = useRef<L.Map | null>(null),
    heat = useRef<L.Path[]>([]);
  const [offset, setOffset] = useState(0),
    [visible, setVisible] = useState(true),
    [tileError, setTileError] = useState(false);
  const actions = useRef({ choose, pick });
  actions.current = { choose, pick };
  const fit = () => {
    if (map.current && data.routes.length)
      map.current.fitBounds(
        L.latLngBounds(
          data.routes.flatMap((r) => r.geometry.coordinates.map(latlng)),
        ),
        {
          paddingTopLeft: [35, 35],
          paddingBottomRight: [45, 35],
          maxZoom: 12,
          animate: false,
        },
      );
  };
  useEffect(() => {
    const m = L.map(mount.current!, {
      zoomControl: false,
      zoomSnap: 0.1,
      preferCanvas: true,
      scrollWheelZoom: false,
      minZoom: 3,
      maxZoom: 16,
    }).setView([40.45, -104.96], 8);
    map.current = m;
    m.attributionControl.setPrefix(false);
    m.createPane("heat");
    m.getPane("heat")!.style.zIndex = "370";
    m.createPane("labels");
    m.getPane("labels")!.style.zIndex = "620";
    if (data.mode === "demo") {
      terrain(m);
      m.setMaxBounds([
        [36.7, -109.4],
        [42.9, -100],
      ]);
    } else
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution:
          '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · Routes © TomTom · <a href="https://open-meteo.com/">Weather by Open-Meteo</a>',
        maxZoom: 19,
      })
        .on("tileerror", () => setTileError(true))
        .addTo(m);
    const observer = new ResizeObserver(() => m.invalidateSize());
    observer.observe(mount.current!);
    return () => {
      observer.disconnect();
      m.remove();
      map.current = null;
    };
  }, [data.mode]);
  useEffect(() => {
    fit();
    setOffset(0);
  }, [data.id]);
  useEffect(() => {
    const m = map.current!;
    const group = L.layerGroup().addTo(m);
    heat.current = data.corridor.cells.map(
      (cell) =>
        L.geoJSON(cell.geometry, {
          pane: "heat",
          interactive: false,
          style: { weight: 0.65, fillOpacity: 0.42 },
        })
          .addTo(group)
          .getLayers()[0] as L.Path,
    );
    return () => {
      group.remove();
      heat.current = [];
    };
  }, [data]);
  useEffect(() => {
    const frame = data.corridor.frames[offset] || [];
    heat.current.forEach((layer, i) => {
      const color = colors[frame[i] || "Unknown"];
      layer.setStyle({
        color,
        fillColor: color,
        opacity: visible ? 0.45 : 0,
        fillOpacity: visible ? 0.4 : 0,
      });
    });
  }, [data, offset, visible]);
  useEffect(() => {
    const m = map.current!,
      group = L.layerGroup().addTo(m);
    function showPoint(r: Analysis["routes"][number], i: number) {
      const c = r.checkpoints[i],
        body = document.createElement("div");
      const title = document.createElement("strong");
      title.textContent = r.name + " · Mile " + c.mile.toFixed(1);
      const readings = c.risk.reasons.map((v) => {
        const label = {
          wind_mph: "Sustained wind",
          rain_in_hr: "Rain",
          snow_in_hr: "Snow",
        }[v.hazard];
        const value =
          v.value === null
            ? "Unavailable"
            : v.value.toFixed(v.hazard === "wind_mph" ? 1 : 2) +
              (v.hazard === "wind_mph" ? " mph" : " in/hr");
        return label + " " + value + " · " + v.level;
      });
      body.append(title);
      for (const text of [
        when(c.eta, trip.timezone, true) + " · " + c.risk.level,
        ...readings,
        ...c.risk.reasons.flatMap((v) => (v.override ? [v.override] : [])),
      ]) {
        const row = document.createElement("div");
        row.textContent = text;
        body.append(row);
      }
      const button = document.createElement("button");
      button.textContent = "Open checkpoint details";
      button.onclick = () => actions.current.pick(r.id, i);
      body.append(button);
      L.popup({ autoPan: false })
        .setLatLng(latlng(c.position))
        .setContent(body)
        .openOn(m);
    }
    const ordered = [...data.routes].sort(
      (a, b) => Number(a.id === selected) - Number(b.id === selected),
    );
    for (const r of ordered) {
      const active = r.id === selected,
        path = paths[data.routes.indexOf(r) % 3],
        line = r.geometry.coordinates.map(latlng);
      L.polyline(line, {
        weight: active ? 8 : 6,
        color: "#fff",
        opacity: 0.92,
        interactive: false,
      }).addTo(group);
      L.polyline(line, {
        weight: active ? 4.8 : 3.4,
        color: path,
        opacity: active ? 1 : 0.87,
      })
        .addTo(group)
        .bindTooltip(
          textNode(
            `${r.name} · ${r.distance_mi.toFixed(1)} mi · ${travel(r.duration_s)} · Arrive ${when(r.summary.arrival, trip.timezone)} · ${r.summary.status}`,
          ),
          { sticky: true },
        )
        .on("click", () => actions.current.choose(r.id));
      r.checkpoints.forEach((c, i) => {
        const circle = L.circleMarker(latlng(c.position), {
          radius: active ? 5 : 4,
          weight: 2,
          color: "#fff",
          fillColor: colors[c.risk.level],
          fillOpacity: 1,
        }).addTo(group);
        circle.bindTooltip(
          textNode(
            `${r.name} · Mile ${c.mile.toFixed(1)} · ${when(c.eta, trip.timezone)} · ${c.risk.level}`,
          ),
        );
        circle.on("click", () => showPoint(r, i));
      });
    }
    const route = data.routes[0];
    if (route)
      for (const [point, prefix, name, idx] of [
        [route.geometry.coordinates[0], "A", trip.origin.label, 0],
        [route.geometry.coordinates.at(-1)!, "B", trip.destination.label, -1],
      ] as const) {
        const node = document.createElement("div");
        node.className = "stop-tag";
        const letter = document.createElement("b");
        letter.textContent = prefix;
        node.append(letter, textNode(name.split(",")[0]));
        L.marker(latlng(point), {
          icon: L.divIcon({
            className: "endpoint",
            html: node,
            iconAnchor: [11, 11],
            iconSize: [24, 24],
          }),
          pane: "labels",
          title: name,
        })
          .addTo(group)
          .on("click", () => {
            const r = data.routes.find((r) => r.id === selected) || route;
            showPoint(r, idx === 0 ? 0 : r.checkpoints.length - 1);
          });
      }
    return () => {
      group.remove();
    };
  }, [data, selected, trip]);
  const frame = data.corridor.frames[offset] || [];
  const cells = data.corridor.cells.length;
  const unknown = data.corridor.cells.filter(
    (_, i) => !frame[i] || frame[i] === "Unknown",
  ).length;
  return (
    <section className="panel map-panel">
      <div className="map-heading">
        <div className="panel-title">
          <MapIcon size={19} />
          <h2>Corridor map</h2>
        </div>
        <button
          className={"layer " + (visible ? "enabled" : "")}
          aria-pressed={visible}
          onClick={() => setVisible(!visible)}
        >
          <Layers2 size={14} /> Risk layer
        </button>
      </div>
      <div className="map-wrap">
        <div
          ref={mount}
          className="map"
          aria-label="Interactive route and weather map"
        />
        <div className="compass" aria-hidden="true">
          <span>▲</span>N
        </div>
        <div className="map-buttons">
          <button aria-label="Zoom in" onClick={() => map.current?.zoomIn()}>
            <Plus size={15} />
          </button>
          <button aria-label="Zoom out" onClick={() => map.current?.zoomOut()}>
            <Minus size={15} />
          </button>
          <button aria-label="Fit all routes" onClick={fit}>
            <LocateFixed size={15} />
          </button>
        </div>
      </div>
      {tileError && (
        <small className="note">
          Some street tiles are unavailable. The route and risk layers remain
          interactive.
        </small>
      )}
      <div className="forecast">
        <div className="forecast-title">
          <strong>
            <Clock3 size={15} /> Forecast timeline
          </strong>
          <output htmlFor="offset">+{offset} h</output>
        </div>
        <div className="timestamp">
          {when(
            new Date(
              Date.parse(data.reference) + offset * 3600000,
            ).toISOString(),
            trip.timezone,
            true,
          )} · Checkpoints use their own arrival times.
        </div>
        <input
          aria-label="Forecast hour offset"
          id="offset"
          type="range"
          min="0"
          max="48"
          step="1"
          value={offset}
          onChange={(e) => setOffset(Number(e.target.value))}
          style={
            { "--progress": (offset / 48) * 100 + "%" } as React.CSSProperties
          }
        />
        <div className="ticks">
          <span>0h</span>
          <span>12h</span>
          <span>24h</span>
          <span>36h</span>
          <span>48h</span>
        </div>
        {unknown > 0 && (
          <small className="note" role="status">
            {unknown} of {cells} cells have unavailable weather.
          </small>
        )}
        <div className="legend">
          <Wind size={13} />
          {levels.map((l: Level) => (
            <span key={l}>
              <i style={{ background: colors[l] }} />
              {l}
            </span>
          ))}
        </div>
      </div>
    </section>
  );
}
