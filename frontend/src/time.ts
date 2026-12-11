import { Temporal } from "@js-temporal/polyfill";
export function wallTime(iso: string, zone: string) {
  return Temporal.Instant.from(iso)
    .toZonedDateTimeISO(zone)
    .toPlainDateTime()
    .toString({ smallestUnit: "minute" });
}
export function resolveDeparture(
  wall: string,
  zone: string,
  fold = "",
): string {
  if (!wall) throw Error("Choose a departure date and time.");
  let date: Temporal.PlainDateTime;
  try {
    date = Temporal.PlainDateTime.from(wall, { overflow: "reject" });
  } catch {
    throw Error("Enter a valid departure date and time.");
  }
  const early = date.toZonedDateTime(zone, { disambiguation: "earlier" });
  const late = date.toZonedDateTime(zone, { disambiguation: "later" });
  if (!early.toPlainDateTime().equals(date))
    throw Error(
      "This local time falls in a daylight-saving gap. Choose another time.",
    );
  if (early.epochMilliseconds !== late.epochMilliseconds && !fold)
    throw Error(
      "This time occurs twice. Select the first or second occurrence.",
    );
  return (fold === "later" ? late : early).toString({
    timeZoneName: "never",
    calendarName: "never",
    smallestUnit: "second",
  });
}
export function when(iso: string, zone: string, full = false) {
  const instant = new Date(iso);
  return new Intl.DateTimeFormat("en-US", {
    ...(full ? ({ month: "short", day: "numeric" } as const) : {}),
    hour: "numeric",
    minute: "2-digit",
    second: instant.getUTCSeconds() ? "2-digit" : undefined,
    timeZone: zone,
    timeZoneName: "short",
  }).format(instant);
}

export function travel(seconds: number) {
  // Show the same elapsed seconds as the ETA, including across midnight.
  const minutes = Math.floor(seconds / 60);
  const remainder = Math.floor(seconds % 60);
  const duration = `${Math.floor(minutes / 60)}h ${String(minutes % 60).padStart(2, "0")}m`;
  return remainder ? `${duration} ${String(remainder).padStart(2, "0")}s` : duration;
}
