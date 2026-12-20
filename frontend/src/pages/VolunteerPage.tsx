import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  ArrowRight,
  Box,
  ClipboardCheck,
  ClipboardPlus,
  Layers,
  RefreshCw,
} from "lucide-react";
import { StatusPill } from "../components/StatusPill";
import { ApiFailure, api, send } from "../services/api";
import { all, clearDelivered, save } from "../services/outbox";
import { categories, type Category, type Row, type Task } from "../types/domain";
import { errorMessage, label } from "../utils/format";

type VolunteerPageProps = {
  online: boolean;
  signed: boolean;
};

export function VolunteerPage({ online, signed }: VolunteerPageProps) {
  const [rows, setRows] = useState<Row[]>([]);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [category, choose] = useState<Category>("blanket");
  const lock = useRef(false);
  const pending = rows.filter((r) => r.state !== "SYNCED");
  const syncedCount = rows.length - pending.length;

  async function refresh() {
    setRows(await all());
  }

  async function sync(manual = false) {
    if (lock.current || !signed || !navigator.onLine) return;
    lock.current = true;
    setBusy(true);
    try {
      for (const item of (await all()).reverse()) {
        if (item.state === "SYNCED" || (!manual && item.blocked)) continue;
        if (!navigator.onLine) break;
        const row = { ...item, attempts: item.attempts + 1 };
        await save({ ...row, state: "SYNCING", error: undefined });
        await refresh();
        try {
          const requestId = await send(row);
          await save({
            ...row,
            state: "SYNCED",
            requestId,
            error: undefined,
            blocked: false,
          });
        } catch (e) {
          await save({
            ...row,
            state: "SYNC_FAILED",
            error: errorMessage(e),
            blocked:
              e instanceof ApiFailure &&
              [401, 403, 409, 413, 422].includes(e.status),
          });
        }
        await refresh();
      }
    } catch {
      setNote("Storage unavailable. Check this device before continuing.");
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }

  useEffect(() => {
    refresh().catch(() => setNote("Unable to read device storage."));
  }, []);

  useEffect(() => {
    if (signed && online) void sync();
  }, [signed, online]);

  useEffect(() => {
    if (!online || busy || !signed) return;
    const candidates = pending.filter((row) => !row.blocked);
    if (!candidates.length) return;
    const delay = Math.min(
      60000,
      1000 * 2 ** Math.min(6, Math.min(...candidates.map((r) => r.attempts))),
    );
    const timer = setTimeout(() => void sync(), delay);
    return () => clearTimeout(timer);
  }, [rows, busy, signed, online]);

  async function capture(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const data = new FormData(form);
    const description = String(data.get("description")).trim();
    if (description.length < 10) {
      setNote("Enter at least 10 characters after trimming.");
      return;
    }
    try {
      await save({
        event_id: crypto.randomUUID(),
        event_type: "ASSISTANCE_REQUEST_CREATED",
        schema_version: 1,
        client_created_at: new Date().toISOString(),
        state: "PENDING_SYNC",
        attempts: 0,
        payload: {
          description,
          location_text: String(data.get("area")),
          need_category: category,
          items_requested: [category],
          requested_quantities: {
            [category]: Number(data.get("requested_quantity")),
          },
          language: "en",
        },
      });
      form.reset();
      choose("blanket");
      setNote("Saved on this device.");
      await refresh();
      void sync();
    } catch {
      setNote(
        "Could not confirm local storage. Check the queue before retrying.",
      );
    }
  }

  return (
    <>
      <section className="page-intro">
        <h1>Field reports</h1>
        <p>
          Save a need on this device. Reports stay queued offline and sync
          safely with the same event ID when connectivity returns.
        </p>
      </section>

      <div className="columns">
        <form className="card" onSubmit={capture}>
          <h2>
            <ClipboardPlus /> New report
          </h2>
          <label>
            Demo area
            <select name="area">
              {["01", "02", "03", "04"].map((i) => (
                <option key={i} value={"DEMO_AREA_" + i}>
                  Area {i}
                </option>
              ))}
            </select>
          </label>
          <fieldset>
            <legend>Primary need</legend>
            <div className="chips">
              {Object.entries(categories).map(([key, value]) => (
                <button
                  key={key}
                  type="button"
                  aria-pressed={category === key}
                  onClick={() => choose(key as Category)}
                >
                  {value}
                </button>
              ))}
            </div>
          </fieldset>
          <label>
            What is needed?
            <textarea
              name="description"
              minLength={10}
              maxLength={1000}
              required
              placeholder="Example: Two blankets for the demo shelter."
            />
          </label>
          <label>
            Quantity needed
            <input
              name="requested_quantity"
              type="number"
              min="1"
              max="100000"
              defaultValue="1"
              required
            />
          </label>
          <button className="primary" type="submit">
            Save report <ArrowRight />
          </button>
          <small role="status">{note}</small>
        </form>

        <section className="card">
          <div className="split">
            <h2>
              <Layers /> Device queue
            </h2>
            <button
              type="button"
              disabled={!online || busy || !signed}
              onClick={() => sync(true)}
            >
              <RefreshCw className={busy ? "spin" : ""} />
              {busy ? "Syncing" : "Sync now"}
            </button>
          </div>
          <p className="queue-summary">
            {pending.length} pending · {syncedCount} synced
          </p>
          {!rows.length && (
            <div className="empty">
              <Box />
              <span>Saved reports will appear here.</span>
            </div>
          )}
          {rows.map((r) => (
            <article key={r.event_id} className="record-row">
              <StatusPill state={r.state} text={r.state} />
              <h3>
                {categories[r.payload.need_category]} ·{" "}
                {r.payload.location_text}
              </h3>
              <p>{r.payload.description}</p>
              <small>
                {new Date(r.client_created_at).toLocaleString()} ·{" "}
                <code>{r.event_id.slice(0, 8)}</code>
                {r.attempts > 0 ? ` · ${r.attempts} attempt(s)` : ""}
              </small>
              {r.error && <p role="alert">{r.error}</p>}
            </article>
          ))}
          {rows.length > pending.length && (
            <button
              type="button"
              className="secondary-full"
              onClick={() =>
                clearDelivered()
                  .then(refresh)
                  .catch(() => setNote("Storage unavailable."))
              }
            >
              Clear synced from device
            </button>
          )}
        </section>
      </div>

      <VolunteerTasks signed={signed} online={online} />
    </>
  );
}

function VolunteerTasks({
  signed,
  online,
}: {
  signed: boolean;
  online: boolean;
}) {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [notice, setNotice] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);

  async function refresh() {
    const result = await api("/tasks");
    setTasks(result.data.items);
  }

  useEffect(() => {
    if (signed && online) void refresh().catch((e) => setNotice(errorMessage(e)));
  }, [signed, online]);

  async function change(task: Task, path: string, body: unknown) {
    setBusyId(task.task_id);
    try {
      await api(`/tasks/${task.task_id}/${path}`, "POST", body);
      setNotice("Assignment updated.");
      await refresh();
    } catch (e) {
      setNotice(errorMessage(e));
    } finally {
      setBusyId(null);
    }
  }

  if (!signed || !online) return null;

  return (
    <section className="card tasks-panel">
      <h2>
        <ClipboardCheck /> Assigned tasks
      </h2>
      <p>These updates require a live connection.</p>
      {notice && <p role="status">{notice}</p>}
      {!tasks.length && (
        <div className="empty compact">No assignments for this volunteer.</div>
      )}
      {tasks.map((task) => {
        const disabled = busyId === task.task_id;
        return (
          <article key={task.task_id} className="record-row">
            <StatusPill
              state={task.status}
              text={`${label(task.status)} · v${task.version}`}
            />
            <p className="detail-line">
              Request {task.request_id.slice(0, 8)} · collection point{" "}
              {task.collection_point}
            </p>
            <p className="detail-line">
              {task.allocations
                .map((item) => `${item.quantity} ${categories[item.resource_type]}`)
                .join(", ")}
            </p>
            {task.status === "OFFERED" && (
              <div className="chips">
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() =>
                    change(task, "response", {
                      expected_version: task.version,
                      action: "accept",
                    })
                  }
                >
                  Accept
                </button>
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() =>
                    change(task, "response", {
                      expected_version: task.version,
                      action: "decline",
                    })
                  }
                >
                  Decline
                </button>
              </div>
            )}
            {task.status === "ACCEPTED" && (
              <button
                type="button"
                disabled={disabled}
                onClick={() =>
                  change(task, "collection", {
                    expected_version: task.version,
                  })
                }
              >
                Record collection
              </button>
            )}
            {["COLLECTED", "DELIVERY_REJECTED"].includes(task.status) && (
              <button
                type="button"
                disabled={disabled}
                onClick={() =>
                  change(task, "delivery", {
                    expected_version: task.version,
                    delivered: (task.collected_resources || []).map((item) => ({
                      resource_id: item.resource_id,
                      quantity: item.quantity,
                    })),
                    volunteer_confirmation: true,
                  })
                }
              >
                Report delivery
              </button>
            )}
          </article>
        );
      })}
    </section>
  );
}
