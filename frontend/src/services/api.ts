import type { Report, Resource, Row } from "../types/domain";

export const apiBase = import.meta.env.VITE_API_BASE || "/api";

export const local =
  !import.meta.env.VITE_API_BASE &&
  ["127.0.0.1", "localhost"].includes(location.hostname);

let token = "";

export function setToken(value: string): void {
  token = value.trim();
}

export class ApiFailure extends Error {
  constructor(public status: number) {
    super(
      (
        {
          401: "Sign in again to continue.",
          403: "Your account cannot perform this action.",
          409: "Conflict. Refresh and review the latest record.",
          413: "Report too large. Check the saved data.",
          422: "Invalid report. Review the saved data.",
        } as Record<number, string>
      )[status] || "Service unavailable. Try again.",
    );
  }
}

export async function api(path: string, method = "GET", body?: unknown) {
  if (!token) throw new ApiFailure(401);
  const response = await fetch(apiBase + path, {
    method,
    cache: "no-store",
    signal: AbortSignal.timeout(10000),
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) throw new ApiFailure(response.status);
  return { status: response.status, data: await response.json() };
}

export async function send(row: Row): Promise<string> {
  const { event_id, event_type, schema_version, client_created_at, payload } =
    row;
  const { data, status } = await api("/v1/sync/events", "POST", {
    event_id,
    event_type,
    schema_version,
    client_created_at,
    payload,
  });
  const valid =
    (status === 201 &&
      data.result === "ACCEPTED" &&
      data.duplicate === false) ||
    (status === 200 &&
      data.result === "ALREADY_PROCESSED" &&
      data.duplicate === true);
  if (
    !valid ||
    data.event_id !== event_id ||
    typeof data.request_id !== "string" ||
    !data.request_id.trim() ||
    !Number.isInteger(data.version) ||
    data.version < 1 ||
    !Number.isFinite(Date.parse(data.server_received_at))
  ) {
    throw Error("Invalid acknowledgement. Retrying safely.");
  }
  return data.request_id as string;
}

export function matches(report: Report, resources: Resource[]): Resource[] {
  return resources
    .filter(
      (r) =>
        r.is_demo_data &&
        r.available_quantity > 0 &&
        r.resource_type === report.need_category,
    )
    .sort(
      (a, b) =>
        Number(b.service_area === report.location_text) -
          Number(a.service_area === report.location_text) ||
        b.available_quantity - a.available_quantity ||
        a.resource_id.localeCompare(b.resource_id),
    );
}
