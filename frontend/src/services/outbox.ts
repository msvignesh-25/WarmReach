import { openDB, type DBSchema } from "idb";
import type { Row } from "../types/domain";

interface QueueSchema extends DBSchema {
  reports: { key: string; value: Row };
}

const database = openDB<QueueSchema>("warmreach", 1, {
  upgrade(db) {
    db.createObjectStore("reports", { keyPath: "event_id" });
  },
});

export async function all(): Promise<Row[]> {
  return (await (await database).getAll("reports")).sort((a, b) =>
    b.client_created_at.localeCompare(a.client_created_at),
  );
}

export async function save(row: Row): Promise<void> {
  await (await database).put("reports", row);
}

export async function clearDelivered(): Promise<void> {
  const tx = (await database).transaction("reports", "readwrite");
  for (const row of await tx.store.getAll()) {
    if (row.state === "SYNCED") await tx.store.delete(row.event_id);
  }
  await tx.done;
}
