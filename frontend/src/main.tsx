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
    </>
  );
}

function Desk({ signed, online }: { signed: boolean; online: boolean }) {
  const [reports, setReports] = useState<Report[]>([]);
  const [stock, setStock] = useState<Resource[]>([]);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  async function load() {
    setBusy(true);
    setNote("");
    try {
      const [list, resources] = await Promise.all([
        api("/assistance-requests"),
        api("/resources"),
      ]);
      setReports(
        list.data.items.sort((a: Report, b: Report) =>
          b.created_at.localeCompare(a.created_at),
        ),
      );
      setStock(resources.data.items);
    } catch (e) {
      setReports([]);
      setNote(message(e));
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    if (signed && online) void load();
  }, [signed, online]);
  async function update(row: Report, status: string) {
    setBusy(true);
    setNote("");
    try {
      const result = await api(
        "/assistance-requests/" + row.request_id + "/status",
        "PATCH",
        { expected_version: row.version, status },
      );
      setReports((previous) =>
        previous.map((item) =>
          item.request_id === row.request_id ? result.data : item,
        ),
      );
      setNote("Saved " + label(status) + " · version " + result.data.version);
    } catch (e) {
      setNote(message(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="split">
        <h1>Review desk</h1>
        <button disabled={busy || !signed || !online} onClick={load}>
          <RefreshCw />
          Refresh
        </button>
      </div>
      <p>
        Check each suggestion before follow-up. Demo stock is never reserved
        automatically.
      </p>
      {note && <p role="status">{note}</p>}
      {!online || !signed ? (
        <p>Connect and sign in to review reports.</p>
      ) : (
        <>
          {busy && <p>Working…</p>}
          {!busy && !reports.length && !note && (
            <div className="card empty">
              <CheckCircle2 />
              No reports yet.
            </div>
          )}
          <div className="grid">
            {reports.map((r) => {
              const match = matches(r, stock)[0];
              return (
                <article key={r.request_id} className="card">
                  <span className="pill">
                    {label(r.status)} · v{r.version}
                  </span>
                  <h2>{categories[r.need_category]}</h2>
                  <small>
                    <MapPin />
                    {r.location_text} · {r.request_id.slice(0, 8)}
                  </small>
                  <p>{r.description}</p>
                  <aside>
                    {match
                      ? "DEMO DATA · " +
                        match.display_name +
                        " · " +
                        match.available_quantity +
                        " available in " +
                        match.service_area
                      : "No matching demo stock"}
                  </aside>
                  <div className="chips">
                    {transitions[r.status]?.map((next) => (
                      <button
                        key={next}
                        disabled={busy}
                        onClick={() => update(r, next)}
                      >
                        {label(next)}
                      </button>
                    ))}
                  </div>
                </article>
              );
            })}
          </div>
        </>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
