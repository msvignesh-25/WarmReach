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
  recovery_reason?: string;
  reconciliation_reason?: string;
};

export type SyncState = "PENDING_SYNC" | "SYNCING" | "SYNCED" | "SYNC_FAILED";

export type Row = {
  event_id: string;
  client_created_at: string;
  event_type: "ASSISTANCE_REQUEST_CREATED";
  schema_version: 1;
  payload: Payload;
  state: SyncState;
  attempts: number;
  error?: string;
  requestId?: string;
  blocked?: boolean;
};

/** Allowed generic status PATCH transitions (assignment/verification own the rest). */
export const transitions: Record<string, string[]> = {
  PENDING_REVIEW: ["REVIEWED"],
  REVIEWED: [],
  ASSIGNED: [],
  ASSISTED: ["CLOSED"],
  CLOSED: [],
};
