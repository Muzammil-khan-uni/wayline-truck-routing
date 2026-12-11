import type { Analysis, Trip } from "./types";
export class ApiError extends Error {
  constructor(
    message: string,
    public fields: Record<string, unknown> = {},
  ) {
    super(message);
  }
}
export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  let res: Response;
  try {
    res = await fetch(
      (import.meta.env.VITE_API_BASE || "/api") + path,
      options,
    );
  } catch (error) {
    if (options.signal?.aborted) throw error;
    throw new ApiError(
      "Cannot reach the planner. Check the connection and retry.",
    );
  }
  const body = await res.json().catch(() => null);
  if (!res.ok || body === null)
    throw new ApiError(
      body?.error?.message ||
        "The planner is unavailable. Check the Django service and retry.",
      body?.error?.fields,
    );
  return body;
}
export const analyze = (trip: Trip, signal: AbortSignal) =>
  api<Analysis>("/route-analyses/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(trip),
    signal,
  });
