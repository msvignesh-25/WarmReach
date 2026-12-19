import { useState, useEffect, useRef, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import {
  CloudOff,
  CloudCheck,
  RefreshCw,
  ClipboardPlus,
  Layers,
  MapPin,
  CheckCircle2,
  Box,
  ArrowRight,
} from "lucide-react";
import {
  all,
  save,
  clearDelivered,
  send,
  api,
  ApiFailure,
  categories,
  transitions,
  matches,
  setToken,
  local,
  type Category,
  type Report,
  type Resource,
  type Row,
  type Task,
  type InventoryItem,
  type ResourcePoint,
} from "./data";
import "./style.css";

const label = (s: string) => s.replaceAll("_", " ").toLowerCase();
const message = (e: unknown) =>
  e instanceof Error ? e.message : "Operation failed.";
function App() {
  const [field, setField] = useState(true);
  const [online, setOnline] = useState(navigator.onLine);
  const [signed, setSigned] = useState(false);
  const [issue, setIssue] = useState("");
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const connectivity = () => setOnline(navigator.onLine);
    window.addEventListener("online", connectivity);
    window.addEventListener("offline", connectivity);
    if (import.meta.env.PROD && "serviceWorker" in navigator)
      navigator.serviceWorker
        .register("/sw.js")
        .then(() => navigator.serviceWorker.ready)
        .then(() => setReady(true))
        .catch(() =>
          setIssue("Offline reload unavailable. Keep this tab open."),
        );
  }, []);
  useEffect(() => {
    let active = true;
    if (local && online) {
      setSigned(false);
      setIssue("");
      const role = field ? "volunteer" : "coordinator";
      fetch("/demo-session/" + role, {
        method: "POST",
        headers: { "X-Demo": "local" },
        cache: "no-store",
      })
        .then((r) => {
          if (!r.ok) throw Error("Demo unavailable.");
          return r.json();
        })
        .then((data) => {
          if (active) {
            setToken(data.token);
            setSigned(true);
          }
        })
        .catch(() => {
          if (active) setIssue("Demo session unavailable. Reload to retry.");
        });
    }
    return () => {
      active = false;
    };
  }, [field, online]);
  function switchView(next: boolean) {
    if (next === field) return;
    if (local) {
      setSigned(false);
      setToken("");
    }
    setField(next);
  }
  return (
    <>
      <header>
        <div className="bar">
          <strong>
            <img src="/mark.svg" width="38" />
            WarmReach
          </strong>
          <nav>
            <button aria-pressed={field} onClick={() => switchView(true)}>
              Volunteer
            </button>
            <button aria-pressed={!field} onClick={() => switchView(false)}>
              Coordinator
            </button>
          </nav>
          <span className="connection">
            {online ? <CloudCheck /> : <CloudOff />}
            {online ? "Online" : "Offline"}
          </span>
        </div>
      </header>
      <main>
        <div className="meta">
          <b>DEMO DATA</b> Fictional areas only · No personal details
        </div>
        {!local &&
          (signed ? (
            <button
              onClick={() => {
                setToken("");
                setSigned(false);
              }}
            >
              Sign out
            </button>
          ) : (
            <form
              className="session"
              onSubmit={(e) => {
                e.preventDefault();
                setToken(String(new FormData(e.currentTarget).get("token")));
                setSigned(true);
              }}
            >
              <input
                name="token"
                type="password"
                required
                placeholder="Access token"
                aria-label="Access token"
              />
              <button>Sign in</button>
            </form>
          ))}
        {issue && <p role="alert">{issue}</p>}
        {field ? (
          <Field online={online} signed={signed} />
        ) : (
          <Desk key={String(signed)} signed={signed} online={online} />
        )}
        <footer>
          {ready ? "Offline shell ready" : "Offline shell not ready"} ·
          Synthetic exercise only. This app does not dispatch emergency help.
        </footer>
      </main>
    </>
  );
}

function Field({ online, signed }: { online: boolean; signed: boolean }) {
  const [rows, setRows] = useState<Row[]>([]);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [category, choose] = useState<Category>("blanket");
  const lock = useRef(false);
  const pending = rows.filter((r) => r.state !== "SYNCED");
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
            error: message(e),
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
    const form = e.currentTarget,
      data = new FormData(form);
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
          requested_quantities: { [category]: Number(data.get("requested_quantity")) },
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
      <h1>Field reports</h1>
      <p>Save a need here. Reports sync when the connection returns.</p>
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
            <input name="requested_quantity" type="number" min="1" max="100000" defaultValue="1" required />
          </label>
          <button className="primary">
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
              disabled={!online || busy || !signed}
              onClick={() => sync(true)}
            >
              <RefreshCw />
              {busy ? "Syncing" : "Sync now"}
            </button>
          </div>
          <p>
            {pending.length} pending · {rows.length - pending.length} synced
          </p>
          {!rows.length && (
            <div className="empty">
              <Box />
              Saved reports will appear here.
            </div>
          )}
          {rows.map((r) => (
            <article key={r.event_id}>
              <span className={"pill " + r.state}>{r.state}</span>
              <h3>
                {categories[r.payload.need_category]} ·{" "}
                {r.payload.location_text}
              </h3>
              <p>{r.payload.description}</p>
              <small>
                {new Date(r.client_created_at).toLocaleString()} ·{" "}
                {r.event_id.slice(0, 8)}
              </small>
              {r.error && <p role="alert">{r.error}</p>}
            </article>
          ))}
          {rows.length > pending.length && (
            <button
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

function VolunteerTasks({ signed, online }: { signed: boolean; online: boolean }) {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [notice, setNotice] = useState("");
  async function refresh() {
    const result = await api("/tasks");
    setTasks(result.data.items);
  }
  useEffect(() => {
    if (signed && online) void refresh().catch((e) => setNotice(message(e)));
  }, [signed, online]);
  async function change(task: Task, path: string, body: unknown) {
    try {
      await api(`/tasks/${task.task_id}/${path}`, "POST", body);
      setNotice("Assignment updated.");
      await refresh();
    } catch (e) {
      setNotice(message(e));
    }
  }
  if (!signed || !online) return null;
  return (
    <section className="card">
      <h2>Assigned tasks</h2>
      <p>These updates require a connection.</p>
      {notice && <p role="status">{notice}</p>}
      {!tasks.length && <p>No assignments for this volunteer.</p>}
      {tasks.map((task) => (
        <article key={task.task_id}>
          <span className="pill">{label(task.status)} · v{task.version}</span>
          <p>Request {task.request_id.slice(0, 8)} · collection point {task.collection_point}</p>
          <p>{task.allocations.map((item) => `${item.quantity} ${categories[item.resource_type]}`).join(", ")}</p>
          {task.status === "OFFERED" && <div className="chips">
            <button onClick={() => change(task, "response", { expected_version: task.version, action: "accept" })}>Accept</button>
            <button onClick={() => change(task, "response", { expected_version: task.version, action: "decline" })}>Decline</button>
          </div>}
          {task.status === "ACCEPTED" && <button onClick={() => change(task, "collection", { expected_version: task.version })}>Record collection</button>}
          {["COLLECTED", "DELIVERY_REJECTED"].includes(task.status) && <button onClick={() => change(task, "delivery", {
            expected_version: task.version,
            delivered: (task.collected_resources || []).map((item) => ({ resource_id: item.resource_id, quantity: item.quantity })),
            volunteer_confirmation: true,
          })}>Report delivery</button>}
        </article>
      ))}
    </section>
  );
}
function Desk({ signed, online }: { signed: boolean; online: boolean }) {
  const [reports, setReports] = useState<Report[]>([]);
  const [stock, setStock] = useState<Resource[]>([]);
  const [points, setPoints] = useState<ResourcePoint[]>([]);
  const [inventory, setInventory] = useState<InventoryItem[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  async function load() {
    setBusy(true);
    setNote("");
    try {
      const [list, resources, pointList, inventoryList, taskList] = await Promise.all([
        api("/assistance-requests"), api("/resources"), api("/resource-points"),
        api("/resource-inventory"), api("/tasks"),
      ]);
      setReports(list.data.items.sort((a: Report, b: Report) => b.created_at.localeCompare(a.created_at)));
      setStock(resources.data.items);
      setPoints(pointList.data.items);
      setInventory(inventoryList.data.items);
      setTasks(taskList.data.items);
    } catch (e) {
      setReports([]);
      setNote(message(e));
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => { if (signed && online) void load(); }, [signed, online]);
  async function update(row: Report, status: string) {
    try {
      await api(`/assistance-requests/${row.request_id}/status`, "PATCH", { expected_version: row.version, status });
      setNote("Saved " + label(status));
      await load();
    } catch (e) { setNote(message(e)); }
  }
  async function createPoint(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const values = new FormData(form);
    try {
      await api("/resource-points", "POST", {
        name: String(values.get("name")), area: String(values.get("area")), provider: String(values.get("provider")),
      });
      form.reset(); await load(); setNote("Synthetic resource point saved.");
    } catch (e) { setNote(message(e)); }
  }
  async function addInventory(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const values = new FormData(form);
    try {
      await api(`/resource-points/${values.get("point_id")}/inventory`, "POST", {
        resource_type: values.get("resource_type"), available_quantity: Number(values.get("available_quantity")),
        reason: String(values.get("reason")),
      });
      form.reset(); await load(); setNote("Synthetic inventory saved.");
    } catch (e) { setNote(message(e)); }
  }
  async function adjustInventory(item: InventoryItem, e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const values = new FormData(e.currentTarget);
    try {
      await api(`/resource-inventory/${item.resource_id}`, "PATCH", {
        expected_version: item.version, quantity_delta: Number(values.get("quantity_delta")),
        reason: String(values.get("reason")),
      });
      await load(); setNote("Inventory updated.");
    } catch (e) { setNote(message(e)); }
  }
  async function allocate(row: Report, e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const values = new FormData(e.currentTarget);
    const resourceIds = values.getAll("resource_id").map(String);
    const requestCategories = Array.from(new Set(row.items_requested));
    const authTarget = local
      ? { volunteer_sub: String(values.get("volunteer_sub")) }
      : { volunteer_access_token: String(values.get("volunteer_access_token")) };
    try {
      await api(`/assistance-requests/${row.request_id}/assignments`, "POST", {
        expected_version: row.version, ...authTarget,
        allocations: resourceIds.map((resource_id, index) => ({
          resource_id, quantity: row.requested_quantities?.[requestCategories[index] as Category] ?? 1,
        })),
      });
      await load(); setNote("Stock reserved and volunteer assigned.");
    } catch (e) { setNote(message(e)); }
  }
  async function verify(task: Task, verified: boolean) {
    try {
      await api(`/tasks/${task.task_id}/verification`, "POST", {
        expected_version: task.version, verified,
        note: verified ? null : "Coordinator requests another delivery check.",
      });
      await load(); setNote(verified ? "Delivery verified." : "Delivery returned for another check.");
    } catch (e) { setNote(message(e)); }
  }
  async function recover(task: Task) {
    const reason = window.prompt("Reason for recovering this uncollected assignment:");
    if (!reason?.trim()) return;
    try {
      await api(`/tasks/${task.task_id}/recovery`, "POST", {
        expected_version: task.version, reason: reason.trim(),
      });
      await load(); setNote("Assignment recovered; reserved stock was released.");
    } catch (e) { setNote(message(e)); }
  }
  async function reconcile(task: Task) {
    const reason = window.prompt("Reason for reconciling collected stock:");
    if (!reason?.trim()) return;
    const resources = [];
    for (const allocation of task.allocations) {
      const returnedText = window.prompt(
        `How many ${categories[allocation.resource_type]} units were returned? (0–${allocation.quantity})`,
        String(allocation.quantity),
      );
      if (returnedText === null) return;
      const returned_quantity = Number(returnedText);
      const lostText = window.prompt(
        `How many ${categories[allocation.resource_type]} units were lost or damaged?`,
        String(allocation.quantity - returned_quantity),
      );
      if (lostText === null) return;
      const lost_quantity = Number(lostText);
      if (!Number.isInteger(returned_quantity) || !Number.isInteger(lost_quantity)
          || returned_quantity < 0 || lost_quantity < 0
          || returned_quantity + lost_quantity !== allocation.quantity) {
        setNote(`Returned and lost quantities must total ${allocation.quantity} for ${categories[allocation.resource_type]}.`);
        return;
      }
      resources.push({ resource_id: allocation.resource_id, returned_quantity, lost_quantity });
    }
    try {
      await api(`/tasks/${task.task_id}/reconciliation`, "POST", {
        expected_version: task.version, reason: reason.trim(), resources,
      });
      await load(); setNote("Collection reconciled; the request is ready for coordinator review.");
    } catch (e) { setNote(message(e)); }
  }
  async function cancel(row: Report) {
    const reason = window.prompt("Enter a short synthetic cancellation reason:");
    if (!reason) return;
    try {
      await api(`/assistance-requests/${row.request_id}/cancellation`, "POST", {
        expected_version: row.version, reason,
      });
      await load(); setNote("Request cancelled.");
    } catch (e) { setNote(message(e)); }
  }
  return (
    <>
      <div className="split">
        <h1>Coordination desk</h1>
        <button disabled={busy || !signed || !online} onClick={load}><RefreshCw />Refresh</button>
      </div>
      <p>Use synthetic data. Resource reservations are version-checked; only a coordinator can verify reported delivery.</p>
      {note && <p role="status">{note}</p>}
      {!online || !signed ? <p>Connect and sign in to coordinate assistance.</p> : <>
        <section className="card">
          <h2>Resource points and inventory</h2>
          <form onSubmit={createPoint}>
            <label>Point name<input name="name" minLength={2} maxLength={100} required placeholder="Demo north point" /></label>
            <label>Designated area<input name="area" minLength={2} maxLength={120} required placeholder="DEMO_AREA_01" /></label>
            <label>Provider<input name="provider" minLength={2} maxLength={100} required placeholder="Synthetic demo provider" /></label>
            <button disabled={busy}>Register synthetic point</button>
          </form>
          <form onSubmit={addInventory}>
            <label>Resource point<select name="point_id" required defaultValue="">
              <option value="">Choose point</option>{points.map((point) => <option key={point.point_id} value={point.point_id}>{point.name} · {point.area}</option>)}
            </select></label>
            <label>Category<select name="resource_type">{Object.entries(categories).map(([key, value]) => <option key={key} value={key}>{value}</option>)}</select></label>
            <label>Available quantity<input name="available_quantity" type="number" min="1" max="100000" defaultValue="1" required /></label>
            <label>Stock source / entry reason<input name="reason" minLength={3} maxLength={200} required placeholder="Synthetic stock receipt" /></label>
            <button disabled={busy || !points.length}>Add inventory</button>
          </form>
          {!inventory.length && <p>No inventory recorded.</p>}
          {inventory.map((item) => <article key={item.resource_id}>
            <h3>{categories[item.resource_type]} · {item.point_name} · DEMO DATA</h3>
            <p>{item.location} · {item.provider} · {item.available_quantity} available · {item.reserved_quantity} reserved · v{item.version}</p>
            <form onSubmit={(e) => void adjustInventory(item, e)}>
                <label>Stock adjustment (+ add, − remove unreserved)<input name="quantity_delta" type="number" min={-item.available_quantity} max="100000" defaultValue="0" required /></label>
              <label>Reason for adjustment<input name="reason" minLength={3} maxLength={200} required placeholder="Synthetic count correction" /></label>
              <button disabled={busy}>Apply adjustment</button>
            </form>
            <small>{item.consumed_quantity} consumed · reserved stock cannot be removed by this adjustment.</small>
          </article>)}
        </section>
        <h2>Requests</h2>
        {busy && <p>Working…</p>}
        {!busy && !reports.length && !note && <div className="card empty"><CheckCircle2 />No reports yet.</div>}
        <div className="grid">
          {reports.map((r) => {
            const match = matches(r, stock)[0];
            return <article key={r.request_id} className="card">
              <span className="pill">{label(r.status)} · v{r.version}</span>
              <h2>{categories[r.need_category]}</h2>
              <small><MapPin />{r.location_text} · {r.request_id.slice(0, 8)}</small>
              <p>{r.description}</p>
              <aside>{match ? `DEMO DATA · ${match.display_name} · ${match.available_quantity} available in ${match.service_area}` : "No static demo suggestion"}</aside>
              <div className="chips">{transitions[r.status]?.map((next) => <button key={next} disabled={busy} onClick={() => void update(r, next)}>{label(next)}</button>)}</div>
              {["PENDING_REVIEW", "REVIEWED"].includes(r.status) && <button disabled={busy} onClick={() => void cancel(r)}>Cancel request</button>}
              {r.status === "REVIEWED" && <form onSubmit={(e) => void allocate(r, e)}>
                <h3>Reserve stock and assign volunteer</h3>
              {local ? <label>Volunteer identity (local demo)<input name="volunteer_sub" value="demo-volunteer" readOnly /></label> : <label>Volunteer Cognito access token<input name="volunteer_access_token" type="password" autoComplete="off" required maxLength={8192} /></label>}
                {Array.from(new Set(r.items_requested)).map((category) => <div key={category}>
                  {(() => {
                    const quantity = r.requested_quantities?.[category as Category] ?? 1;
                    return <label>Stock for {categories[category as Category]}
                      <select name="resource_id" required defaultValue=""><option value="">Choose stock with {quantity} available</option>
                        {inventory.filter((item) => item.resource_type === category && item.available_quantity >= quantity).map((item) => <option key={item.resource_id} value={item.resource_id}>{item.point_name} · {item.available_quantity} available</option>)}
                      </select>
                    </label>;
                  })()}
                  <small>{r.requested_quantities?.[category as Category] ?? 1} requested · same quantity will be allocated</small>
                </div>)}
                <small>Allocation must exactly fulfil all requested category quantities, using one collection point; partial fulfilment is unsupported.</small>
                <button disabled={busy || !inventory.length}>Reserve and assign</button>
              </form>}
            </article>;
          })}
        </div>
        <section className="card">
          <h2>Volunteer tasks</h2>
          {!tasks.length && <p>No assignments yet.</p>}
          {tasks.map((task) => <article key={task.task_id}>
            <span className="pill">{label(task.status)} · v{task.version}</span>
            <p>Request {task.request_id.slice(0, 8)} · volunteer {task.volunteer_sub}</p>
            <p>Task allocation: {task.allocations.map((item) => `${item.quantity} ${categories[item.resource_type]}`).join(", ")}. Task status is separate from request status.</p>
            {task.status === "DELIVERY_REPORTED" && <div className="chips">
              <button disabled={busy} onClick={() => void verify(task, true)}>Verify delivery</button>
              <button disabled={busy} onClick={() => void verify(task, false)}>Request re-check</button>
            </div>}
            {["OFFERED", "ACCEPTED"].includes(task.status) && <button disabled={busy} onClick={() => void recover(task)}>Recover uncollected assignment</button>}
            {["COLLECTED", "DELIVERY_REJECTED"].includes(task.status) && <button disabled={busy} onClick={() => void reconcile(task)}>Reconcile returned or lost stock</button>}
          </article>)}
        </section>
      </>}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
