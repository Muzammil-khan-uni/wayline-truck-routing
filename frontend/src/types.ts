import type { Geometry, LineString } from "geojson";
export const levels = [
  "Low",
  "Moderate",
  "High",
  "Severe",
  "No Travel",
  "Unknown",
] as const;
export type Level = (typeof levels)[number];
export const colors: Record<Level, string> = {
  Low: "#30896c",
  Moderate: "#c4a327",
  High: "#dd8322",
  Severe: "#c55443",
  "No Travel": "#a1345a",
  Unknown: "#77838d",
};
export const paths = ["#186956", "#326daa", "#955339"];
export type Position = [number, number];
export type Place = {
  label: string;
  longitude: number;
  latitude: number;
  timezone: string;
};
export type Config = {
  mode: "demo" | "live";
  places: Place[];
  reference: string;
  scenarios: string[];
};
export type Trip = {
  origin: Place;
  destination: Place;
  departure: string;
  timezone: string;
  interval_mi: number;
  load_lb: number;
  scenario: string;
};
export type Reason = {
  hazard: "wind_mph" | "rain_in_hr" | "snow_in_hr";
  value: number | null;
  level: Level;
  override: string | null;
};
export type Checkpoint = {
  mile: number;
  position: Position;
  eta: string;
  weather: {
    wind_mph: number | null;
    rain_in_hr: number | null;
    snow_in_hr: number | null;
    valid_start: string;
    valid_end: string;
    retrieved: string | null;
    wind_at: string;
    source: string;
  };
  risk: {
    level: Level;
    known: Level | null;
    complete: boolean;
    reasons: Reason[];
  };
};
export type RouteData = {
  id: string;
  name: string;
  distance_mi: number;
  duration_s: number;
  timing: string;
  geometry: LineString;
  checkpoints: Checkpoint[];
  intervals: { start_mi: number; end_mi: number; level: Level }[];
  summary: {
    average: number | null;
    status: "Eligible" | "Blocked" | "Incomplete";
    reason: string;
    complete: number;
    total: number;
    arrival: string;
    miles: Record<Level, number>;
  };
};
export type Analysis = {
  id: string;
  mode: Config["mode"];
  reference: string;
  retrieved: string;
  profile: string;
  source: string;
  warnings: string[];
  routes: RouteData[];
  recommendation: {
    id: string | null;
    reason: string;
    criterion: string | null;
    eligible_ids: string[];
  };
  corridor: {
    cells: { geometry: Geometry; position: Position }[];
    frames: Level[][];
    buffer_km: number;
  };
};
