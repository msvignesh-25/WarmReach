import { openDB, type DBSchema } from "idb";

export const categories = {
  blanket: "Blanket",
  warm_clothing: "Warm clothing",
  food: "Food",
  shelter: "Shelter",
  other: "Other",
};
export type Category = keyof typeof categories;
export type Payload = {
  description: string;
  need_category: Category;
  items_requested: string[];
  requested_quantities?: Partial<Record<Category, number>>;
  location_text: string;
  language: string;
};
export type Report = Payload & {
  request_id: string;
  version: number;
  status: string;
  created_at: string;
};
export type Resource = {
  resource_id: string;
  resource_type: string;
  display_name: string;
  service_area: string;
  available_quantity: number;
  is_demo_data: boolean;
};
export type ResourcePoint = {
  point_id: string;
  name: string;
  area: string;
  provider: string;
  version: number;
  is_demo_data: boolean;
};
export type InventoryItem = {
  resource_id: string;
  point_id: string;
  point_name: string;
  resource_type: Category;
  available_quantity: number;
  reserved_quantity: number;
  consumed_quantity: number;
  location: string;
  provider: string;
  version: number;
  is_demo_data: boolean;
};
export type Task = {
  task_id: string;
  request_id: string;
  volunteer_sub: string;
  status: string;
  version: number;
  allocations: { resource_id: string; resource_type: Category; quantity: number }[];
  collection_point: string;
  collected_resources?: { resource_id: string; quantity: number }[];
};
export type Row = {
  event_id: string;
  client_created_at: string;
  event_type: "ASSISTANCE_REQUEST_CREATED";
  schema_version: 1;
  payload: Payload;
  state: "PENDING_SYNC" | "SYNCING" | "SYNCED" | "SYNC_FAILED";
  attempts: number;
  error?: string;
  requestId?: string;
  blocked?: boolean;
};
interface Queue extends DBSchema {
  reports: { key: string; value: Row };
}
const database = openDB<Queue>("warmreach", 1, {
  upgrade(db) {
    db.createObjectStore("reports", { keyPath: "event_id" });
  },
});
export async function all() {
  return (await (await database).getAll("reports")).sort((a, b) =>
    b.client_created_at.localeCompare(a.client_created_at),
  );
}
export async function save(row: Row) {
  await (await database).put("reports", row);
}
export async function clearDelivered() {
  const tx = (await database).transaction("reports", "readwrite");
  for (const row of await tx.store.getAll())
    if (row.state === "SYNCED") await tx.store.delete(row.event_id);
  await tx.done;
}

export const apiBase = import.meta.env.VITE_API_BASE || "/api";
export const local =
  !import.meta.env.VITE_API_BASE &&
  ["127.0.0.1", "localhost"].includes(location.hostname);
let token = "";
export function setToken(value: string) {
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
  const r = await fetch(apiBase + path, {
    method,
    cache: "no-store",
    signal: AbortSignal.timeout(10000),
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) throw new ApiFailure(r.status);
  return { status: r.status, data: await r.json() };
}
export async function send(row: Row) {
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
  )
    throw Error("Invalid acknowledgement. Retrying safely.");
  return data.request_id as string;
}
export const transitions: Record<string, string[]> = {
  PENDING_REVIEW: ["REVIEWED"],
  REVIEWED: [],
  ASSIGNED: [],
  ASSISTED: ["CLOSED"],
  CLOSED: [],
};
export function matches(report: Report, resources: Resource[]) {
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
