import { useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, MapPin, PackageCheck, RefreshCw } from "lucide-react";
import { StatusPill } from "../components/StatusPill";
import { api, local, matches } from "../services/api";
import {
  categories,
  transitions,
  type Category,
  type InventoryItem,
  type Report,
  type Resource,
  type ResourcePoint,
  type Task,
} from "../types/domain";
import { errorMessage, label } from "../utils/format";

type CoordinatorPageProps = {
  signed: boolean;
  online: boolean;
};

export function CoordinatorPage({ signed, online }: CoordinatorPageProps) {
  const [reports, setReports] = useState<Report[]>([]);
  const [stock, setStock] = useState<Resource[]>([]);
  const [points, setPoints] = useState<ResourcePoint[]>([]);
  const [inventory, setInventory] = useState<InventoryItem[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [recoveringId, setRecoveringId] = useState<string | null>(null);
  const [reconcilingId, setReconcilingId] = useState<string | null>(null);

  async function load() {
    setBusy(true);
    setNote("");
    try {
      const [list, resources, pointList, inventoryList, taskList] =
        await Promise.all([
          api("/assistance-requests"),
          api("/resources"),
          api("/resource-points"),
          api("/resource-inventory"),
          api("/tasks"),
        ]);
      setReports(
        list.data.items.sort((a: Report, b: Report) =>
          b.created_at.localeCompare(a.created_at),
        ),
      );
      setStock(resources.data.items);
      setPoints(pointList.data.items);
      setInventory(inventoryList.data.items);
      setTasks(taskList.data.items);
    } catch (e) {
      setReports([]);
      setNote(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    if (signed && online) void load();
  }, [signed, online]);

  async function update(row: Report, status: string) {
    try {
      await api(`/assistance-requests/${row.request_id}/status`, "PATCH", {
        expected_version: row.version,
        status,
      });
      setNote("Saved " + label(status));
      await load();
    } catch (e) {
      setNote(errorMessage(e));
    }
  }

  async function createPoint(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const values = new FormData(form);
    try {
      await api("/resource-points", "POST", {
        name: String(values.get("name")),
        area: String(values.get("area")),
        provider: String(values.get("provider")),
      });
      form.reset();
      await load();
      setNote("Synthetic resource point saved.");
    } catch (e) {
      setNote(errorMessage(e));
    }
  }

  async function addInventory(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const values = new FormData(form);
    try {
      await api(`/resource-points/${values.get("point_id")}/inventory`, "POST", {
        resource_type: values.get("resource_type"),
        available_quantity: Number(values.get("available_quantity")),
        reason: String(values.get("reason")),
      });
      form.reset();
      await load();
      setNote("Synthetic inventory saved.");
    } catch (e) {
      setNote(errorMessage(e));
    }
  }

  async function adjustInventory(
    item: InventoryItem,
    e: FormEvent<HTMLFormElement>,
  ) {
    e.preventDefault();
    const values = new FormData(e.currentTarget);
    try {
      await api(`/resource-inventory/${item.resource_id}`, "PATCH", {
        expected_version: item.version,
        quantity_delta: Number(values.get("quantity_delta")),
        reason: String(values.get("reason")),
      });
      await load();
      setNote("Inventory updated.");
    } catch (e) {
      setNote(errorMessage(e));
    }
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
        expected_version: row.version,
        ...authTarget,
        allocations: resourceIds.map((resource_id, index) => ({
          resource_id,
          quantity:
            row.requested_quantities?.[requestCategories[index] as Category] ??
            1,
        })),
      });
      await load();
      setNote("Stock reserved and volunteer assigned.");
    } catch (e) {
      setNote(errorMessage(e));
    }
  }

  async function verify(task: Task, verified: boolean) {
    try {
      await api(`/tasks/${task.task_id}/verification`, "POST", {
        expected_version: task.version,
        verified,
        note: verified
          ? null
          : "Coordinator requests another delivery check.",
      });
      await load();
      setNote(
        verified
          ? "Delivery verified."
          : "Delivery returned for another check.",
      );
    } catch (e) {
      setNote(errorMessage(e));
    }
  }

  async function submitRecovery(task: Task, e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const reason = String(new FormData(e.currentTarget).get("reason") || "").trim();
    if (!reason) {
      setNote("Enter a reason for recovering this assignment.");
      return;
    }
    try {
      await api(`/tasks/${task.task_id}/recovery`, "POST", {
        expected_version: task.version,
        reason,
      });
      setRecoveringId(null);
      await load();
      setNote("Assignment recovered; reserved stock was released.");
    } catch (e) {
      setNote(errorMessage(e));
    }
  }

  async function submitReconciliation(
    task: Task,
    e: FormEvent<HTMLFormElement>,
  ) {
    e.preventDefault();
    const values = new FormData(e.currentTarget);
    const reason = String(values.get("reason") || "").trim();
    if (!reason) {
      setNote("Enter a reason for reconciling collected stock.");
      return;
    }
    const resources = [];
    for (const allocation of task.allocations) {
      const returned_quantity = Number(
        values.get(`returned_${allocation.resource_id}`),
      );
      const lost_quantity = Number(
        values.get(`lost_${allocation.resource_id}`),
      );
      if (
        !Number.isInteger(returned_quantity) ||
        !Number.isInteger(lost_quantity) ||
        returned_quantity < 0 ||
        lost_quantity < 0 ||
        returned_quantity + lost_quantity !== allocation.quantity
      ) {
        setNote(
          `Returned and lost quantities must total ${allocation.quantity} for ${categories[allocation.resource_type]}.`,
        );
        return;
      }
      resources.push({
        resource_id: allocation.resource_id,
        returned_quantity,
        lost_quantity,
      });
    }
    try {
      await api(`/tasks/${task.task_id}/reconciliation`, "POST", {
        expected_version: task.version,
        reason,
        resources,
      });
      setReconcilingId(null);
      await load();
      setNote(
        "Collection reconciled; the request is ready for coordinator review.",
      );
    } catch (e) {
      setNote(errorMessage(e));
    }
  }

  async function cancel(row: Report) {
    const reason = window.prompt(
      "Enter a short synthetic cancellation reason:",
    );
    if (!reason) return;
    try {
      await api(`/assistance-requests/${row.request_id}/cancellation`, "POST", {
        expected_version: row.version,
        reason,
      });
      await load();
      setNote("Request cancelled.");
    } catch (e) {
      setNote(errorMessage(e));
    }
  }

  const pendingCount = reports.filter(
    (r) => r.status === "PENDING_REVIEW",
  ).length;
  const activeTaskCount = tasks.filter((t) =>
    ["OFFERED", "ACCEPTED", "COLLECTED", "DELIVERY_REPORTED", "DELIVERY_REJECTED"].includes(
      t.status,
    ),
  ).length;
  const totalAvailable = inventory.reduce(
    (sum, item) => sum + item.available_quantity,
    0,
  );
  const totalReserved = inventory.reduce(
    (sum, item) => sum + item.reserved_quantity,
    0,
  );

  return (
    <>
      <section className="page-intro">
        <div className="split">
          <h1>Coordination desk</h1>
          <button
            type="button"
            disabled={busy || !signed || !online}
            onClick={load}
          >
            <RefreshCw className={busy ? "spin" : ""} />
            Refresh
          </button>
        </div>
        <p>
          Use synthetic data. Resource reservations are version-checked; only a
          coordinator can verify reported delivery.
        </p>
      </section>

      {note && <p role="status">{note}</p>}

      {!online || !signed ? (
        <div className="card empty">
          Connect and sign in to coordinate assistance.
        </div>
      ) : (
        <>
          <div className="metrics" aria-label="Coordination summary">
            <div className="metric">
              <span>Requests</span>
              <strong>{reports.length}</strong>
            </div>
            <div className="metric">
              <span>Pending review</span>
              <strong>{pendingCount}</strong>
            </div>
            <div className="metric">
              <span>Active tasks</span>
              <strong>{activeTaskCount}</strong>
            </div>
            <div className="metric">
              <span>Stock available / reserved</span>
              <strong>
                {totalAvailable} / {totalReserved}
              </strong>
            </div>
          </div>

          <section className="card">
            <h2>
              <PackageCheck /> Resource points and inventory
            </h2>
            <div className="columns form-pair">
              <form onSubmit={createPoint} className="subform">
                <h3>Register point</h3>
                <label>
                  Point name
                  <input
                    name="name"
                    minLength={2}
                    maxLength={100}
                    required
                    placeholder="Demo north point"
                  />
                </label>
                <label>
                  Designated area
                  <input
                    name="area"
                    minLength={2}
                    maxLength={120}
                    required
                    placeholder="DEMO_AREA_01"
                  />
                </label>
                <label>
                  Provider
                  <input
                    name="provider"
                    minLength={2}
                    maxLength={100}
                    required
                    placeholder="Synthetic demo provider"
                  />
                </label>
                <button type="submit" disabled={busy}>
                  Register synthetic point
                </button>
              </form>

              <form onSubmit={addInventory} className="subform">
                <h3>Add stock</h3>
                <label>
                  Resource point
                  <select name="point_id" required defaultValue="">
                    <option value="">Choose point</option>
                    {points.map((point) => (
                      <option key={point.point_id} value={point.point_id}>
                        {point.name} · {point.area}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Category
                  <select name="resource_type">
                    {Object.entries(categories).map(([key, value]) => (
                      <option key={key} value={key}>
                        {value}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Available quantity
                  <input
                    name="available_quantity"
                    type="number"
                    min="1"
                    max="100000"
                    defaultValue="1"
                    required
                  />
                </label>
                <label>
                  Stock source / entry reason
                  <input
                    name="reason"
                    minLength={3}
                    maxLength={200}
                    required
                    placeholder="Synthetic stock receipt"
                  />
                </label>
                <button type="submit" disabled={busy || !points.length}>
                  Add inventory
                </button>
              </form>
            </div>

            {!inventory.length && (
              <div className="empty compact">No inventory recorded.</div>
            )}
            {inventory.map((item) => (
              <article key={item.resource_id} className="record-row">
                <h3>
                  {categories[item.resource_type]} · {item.point_name} · DEMO
                  DATA
                </h3>
                <p className="detail-line">
                  {item.location} · {item.provider} · {item.available_quantity}{" "}
                  available · {item.reserved_quantity} reserved · v
                  {item.version}
                </p>
                <form
                  className="inline-adjust"
                  onSubmit={(e) => void adjustInventory(item, e)}
                >
                  <label>
                    Stock adjustment (+ add, − remove unreserved)
                    <input
                      name="quantity_delta"
                      type="number"
                      min={-item.available_quantity}
                      max="100000"
                      defaultValue="0"
                      required
                    />
                  </label>
                  <label>
                    Reason for adjustment
                    <input
                      name="reason"
                      minLength={3}
                      maxLength={200}
                      required
                      placeholder="Synthetic count correction"
                    />
                  </label>
                  <button type="submit" disabled={busy}>
                    Apply adjustment
                  </button>
                </form>
                <small>
                  {item.consumed_quantity} consumed · reserved stock cannot be
                  removed by this adjustment.
                </small>
              </article>
            ))}
          </section>

          <h2 className="section-title">Requests</h2>
          {busy && <p>Working…</p>}
          {!busy && !reports.length && !note && (
            <div className="card empty">
              <CheckCircle2 />
              <span>No reports yet.</span>
            </div>
          )}
          <div className="grid">
            {reports.map((r) => {
              const match = matches(r, stock)[0];
              return (
                <article key={r.request_id} className="card">
                  <StatusPill
                    state={r.status}
                    text={`${label(r.status)} · v${r.version}`}
                  />
                  <h2>{categories[r.need_category]}</h2>
                  <small>
                    <MapPin />
                    {r.location_text} · <code>{r.request_id.slice(0, 8)}</code>
                  </small>
                  <p>{r.description}</p>
                  <aside>
                    {match
                      ? `DEMO DATA · ${match.display_name} · ${match.available_quantity} available in ${match.service_area}`
                      : "No static demo suggestion"}
                  </aside>
                  <div className="chips">
                    {transitions[r.status]?.map((next) => (
                      <button
                        type="button"
                        key={next}
                        disabled={busy}
                        onClick={() => void update(r, next)}
                      >
                        {label(next)}
                      </button>
                    ))}
                    {["PENDING_REVIEW", "REVIEWED"].includes(r.status) && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void cancel(r)}
                      >
                        Cancel request
                      </button>
                    )}
                  </div>
                  {r.status === "REVIEWED" && (
                    <form
                      className="assign-form"
                      onSubmit={(e) => void allocate(r, e)}
                    >
                      <h3>Reserve stock and assign volunteer</h3>
                      {local ? (
                        <label>
                          Volunteer identity (local demo)
                          <input
                            name="volunteer_sub"
                            value="demo-volunteer"
                            readOnly
                          />
                        </label>
                      ) : (
                        <label>
                          Volunteer Cognito access token
                          <input
                            name="volunteer_access_token"
                            type="password"
                            autoComplete="off"
                            required
                            maxLength={8192}
                          />
                        </label>
                      )}
                      {Array.from(new Set(r.items_requested)).map(
                        (category) => {
                          const quantity =
                            r.requested_quantities?.[category as Category] ?? 1;
                          return (
                            <div key={category}>
                              <label>
                                Stock for {categories[category as Category]}
                                <select
                                  name="resource_id"
                                  required
                                  defaultValue=""
                                >
                                  <option value="">
                                    Choose stock with {quantity} available
                                  </option>
                                  {inventory
                                    .filter(
                                      (item) =>
                                        item.resource_type === category &&
                                        item.available_quantity >= quantity,
                                    )
                                    .map((item) => (
                                      <option
                                        key={item.resource_id}
                                        value={item.resource_id}
                                      >
                                        {item.point_name} ·{" "}
                                        {item.available_quantity} available
                                      </option>
                                    ))}
                                </select>
                              </label>
                              <small>
                                {quantity} requested · same quantity will be
                                allocated
                              </small>
                            </div>
                          );
                        },
                      )}
                      <small>
                        Allocation must exactly fulfil all requested category
                        quantities, using one collection point; partial
                        fulfilment is unsupported.
                      </small>
                      <button
                        type="submit"
                        className="primary"
                        disabled={busy || !inventory.length}
                      >
                        Reserve and assign
                      </button>
                    </form>
                  )}
                </article>
              );
            })}
          </div>

          <section className="card tasks-panel">
            <h2>Volunteer tasks</h2>
            {!tasks.length && (
              <div className="empty compact">No assignments yet.</div>
            )}
            {tasks.map((task) => (
              <article key={task.task_id} className="record-row">
                <StatusPill
                  state={task.status}
                  text={`${label(task.status)} · v${task.version}`}
                />
                <p className="detail-line">
                  Request {task.request_id.slice(0, 8)} · volunteer{" "}
                  {task.volunteer_sub}
                </p>
                <p className="detail-line">
                  Task allocation:{" "}
                  {task.allocations
                    .map(
                      (item) =>
                        `${item.quantity} ${categories[item.resource_type]}`,
                    )
                    .join(", ")}
                  . Task status is separate from request status.
                </p>
                {task.recovery_reason && (
                  <small>Recovery reason: {task.recovery_reason}</small>
                )}
                {task.reconciliation_reason && (
                  <small>
                    Reconciliation reason: {task.reconciliation_reason}
                  </small>
                )}
                {task.status === "DELIVERY_REPORTED" && (
                  <div className="chips">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => void verify(task, true)}
                    >
                      Verify delivery
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => void verify(task, false)}
                    >
                      Request re-check
                    </button>
                  </div>
                )}

                {["OFFERED", "ACCEPTED"].includes(task.status) &&
                  (recoveringId === task.task_id ? (
                    <form
                      className="subform inline-panel"
                      onSubmit={(e) => void submitRecovery(task, e)}
                    >
                      <label>
                        Reason for recovery
                        <input
                          name="reason"
                          required
                          maxLength={200}
                          placeholder="Volunteer unavailable before collection"
                        />
                      </label>
                      <div className="chips">
                        <button type="submit" disabled={busy}>
                          Confirm recovery
                        </button>
                        <button
                          type="button"
                          onClick={() => setRecoveringId(null)}
                        >
                          Cancel
                        </button>
                      </div>
                    </form>
                  ) : (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => setRecoveringId(task.task_id)}
                    >
                      Recover uncollected assignment
                    </button>
                  ))}

                {["COLLECTED", "DELIVERY_REJECTED"].includes(task.status) &&
                  (reconcilingId === task.task_id ? (
                    <form
                      className="subform inline-panel"
                      onSubmit={(e) => void submitReconciliation(task, e)}
                    >
                      <label>
                        Reason for reconciliation
                        <input
                          name="reason"
                          required
                          maxLength={200}
                          placeholder="Returned undamaged or damaged in transit"
                        />
                      </label>
                      {task.allocations.map((allocation) => (
                        <div key={allocation.resource_id} className="inline-adjust">
                          <label>
                            Returned {categories[allocation.resource_type]} (0–
                            {allocation.quantity})
                            <input
                              name={`returned_${allocation.resource_id}`}
                              type="number"
                              min="0"
                              max={allocation.quantity}
                              defaultValue={allocation.quantity}
                              required
                            />
                          </label>
                          <label>
                            Lost / damaged{" "}
                            {categories[allocation.resource_type]}
                            <input
                              name={`lost_${allocation.resource_id}`}
                              type="number"
                              min="0"
                              max={allocation.quantity}
                              defaultValue="0"
                              required
                            />
                          </label>
                        </div>
                      ))}
                      <div className="chips">
                        <button type="submit" disabled={busy}>
                          Confirm reconciliation
                        </button>
                        <button
                          type="button"
                          onClick={() => setReconcilingId(null)}
                        >
                          Cancel
                        </button>
                      </div>
                    </form>
                  ) : (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => setReconcilingId(task.task_id)}
                    >
                      Reconcile returned or lost stock
                    </button>
                  ))}
              </article>
            ))}
          </section>
        </>
      )}
    </>
  );
}
