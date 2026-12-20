# WarmReach — Final Demo Video Script & Production Guide

**Target length:** 4:30 – 5:00  
**Resolution:** 1080p (1920×1080), 30 fps  
**Browser zoom:** 110–125% for readable UI text  
**Data rule:** Synthetic `DEMO DATA` only — never show real personal info, AWS credentials, access tokens, or account-sensitive identifiers.

---

## Pre-recording checklist

- Run either the verified local demo (`python -m backend.demo`, `http://127.0.0.1:8765`) or the live deployed URL **only after** completing the 8 remaining live AWS acceptance tests listed in [AWS_DEPLOYMENT_AND_VERIFICATION.md](AWS_DEPLOYMENT_AND_VERIFICATION.md).
- Use a fresh disposable browser profile so no old queue entries clutter the screen.
- Close unrelated tabs, notifications, and bookmarks bar.
- Prepare one clean synthetic scenario:
  - Area: `DEMO_AREA_01`
  - Resource point: `North Community Shelter Point` (`Synthetic Relief Org`)
  - Stock: `4` Blankets
  - Report: `"DEMO DATA: Two blankets needed near North Bus Stand shelter."` (`quantity = 2`)
  - Optional recovery demo: second synthetic task recovered before collection to show reserved stock returning to available.

---

## Storyboard & narration

### Part 1 — Problem and motivation (0:00–0:40)

**Visuals:** Title slide with WarmReach mark, brief 4-point visual overlay showing:
1. Disconnected volunteers & coordinators
2. Fragmented resource availability
3. Duplicate or conflicting allocations (oversubscription)
4. Unreliable field connectivity

**Narration:**
> During severe cold waves, community volunteers are often the first to identify people who need blankets, warm clothing, food, or shelter. But coordination breaks down fast: volunteers and coordinators work across disconnected tools, inventory counts go stale, and two coordinators can accidentally promise the same stock at the same time — while field connectivity drops right when reports need to be sent. WarmReach is a community-powered coordination prototype built specifically to solve reliable resource allocation and resilient field reporting.

---

### Part 2 — Solution and architecture (0:40–1:20)

**Visuals:** Clean single-slide architecture diagram:

```text
Volunteer & Coordinator PWA (React / TypeScript / Vite)
  ├── Offline field report queue (IndexedDB + Service Worker shell)
  └── Same-origin HTTPS API calls
        │
        ▼
Amazon API Gateway (HTTP API)
        │
        ▼
Python FastAPI Backend (AWS Lambda)
  ├── Amazon Cognito JWT validation & RBAC (volunteer / coordinator)
  ├── Atomic conditional writes (version checks, idempotency, audit trail)
  └── CloudWatch JSON logs (7-day retention)
        │
        ▼
Amazon DynamoDB (Single-table store: report / event / point / inventory / task / audit)
```

**Caption:** *Atomic conditional writes prevent inventory oversubscription.*

**Narration:**
> WarmReach pairs a volunteer-assisted web app with a serverless AWS backend. Volunteers can capture assistance reports even when offline; the app saves each report locally in IndexedDB with a stable event ID and synchronizes it safely once connectivity returns. Requests flow through API Gateway to a Python FastAPI backend running on AWS Lambda, authenticated by Amazon Cognito with role-based access control. Every inventory reservation and status change runs as an atomic conditional transaction in DynamoDB — so if two coordinators try to reserve the same stock at once, only one succeeds and the other receives a conflict instead of oversubscribing inventory.

---

### Part 3 — Actual application demonstration (1:20–3:30)

**Visuals:** Smooth screen recording of the actual application (minimal cursor movement, trim waiting/loading).

1. **Coordinator views & sets up inventory (1:20–1:45)**
   - Open Coordinator view, highlight the summary KPI strip (`Requests`, `Pending review`, `Active tasks`, `Stock available / reserved`).
   - Register `North Community Shelter Point` (`DEMO_AREA_01`, `Synthetic Relief Org`).
   - Add `4` Blankets (`"Synthetic stock receipt"`). Point out `4 available · 0 reserved · v1`.
2. **Offline report capture & sync (1:45–2:20)**
   - Switch to Volunteer view. Toggle browser Offline mode.
   - Submit report: `"DEMO DATA: Two blankets needed near North Bus Stand shelter."`, quantity `2`.
   - Show `PENDING_SYNC` badge, reload the page, show the report is still queued locally.
   - Toggle back Online → show automatic sync to `SYNCED`.
   - *Caption:* `Offline field reporting only — not peer-to-peer or offline inventory reservation.`
3. **Coordinator reviews, reserves & assigns (2:20–2:45)**
   - Switch to Coordinator view, click `reviewed` → `reviewed · v2`.
   - Select the Blanket stock (`4 available`), keep coordinator-driven assignment (`demo-volunteer` locally or verified volunteer access token in AWS), click `Reserve and assign`.
   - Show request advances to `assigned · v3` and inventory updates to **`2 available · 2 reserved`**.
4. **Volunteer fulfilment progression (2:45–3:05)**
   - Switch to Volunteer view → Assigned tasks (`offered · v1`).
   - Click `Accept` → `accepted · v2`.
   - Click `Record collection` → `collected · v3` (note: reserved stock moves to consumed).
   - Click `Report delivery` → `delivery reported · v4`.
5. **Coordinator verification & closure (3:05–3:20)**
   - Switch to Coordinator view → click `Verify delivery`.
   - Show request advances to `assisted · v4`, then click `closed` → `closed · v5`.
6. **Exception recovery or reconciliation (3:20–3:30)** *(include live only after AWS acceptance tests pass)*
   - Show clicking `Recover uncollected assignment` (inline reason form) to release reserved stock, or `Reconcile returned or lost stock` (inline returned/lost quantities) to restore returned units to available stock and audit lost units.

---

### Part 4 — Technical validation (3:30–4:20)

**Visuals:** Quick side-by-side / terminal snippet with clean font (trimmed, no noise) showing **verified** outputs:
- `pytest -q --runxfail backend/tests tests/reliability` → `117 passed, 1 warning in 8.20s`
- `npm run build` → `tsc --noEmit && vite build` passed
- Playwright Chrome E2E → `4 passed (3.5s)`:
  1. Offline report completes reserved, assigned & verified lifecycle
  2. Lost acknowledgement stays queued; manual retry reuses same `event_id`
  3. Invalid receipt stays queued; no session reaches shell cache
  4. Stale coordinator conflict (`409`) prevents silent overwrite

**Captions for key guarantees:**
- `Atomic allocation` — competing reservations yield one `201` and one `409`
- `Idempotent sync` — same `event_id` + hash → `200 ALREADY_PROCESSED`
- `Role-based access` — anonymous `401`, volunteer on coordinator routes `403`
- `Audit trail` — versioned append-only records for requests, tasks, and inventory

**Narration:**
> Behind the interface, WarmReach is backed by automated reliability testing. Across 117 Python tests — including concurrency, Moto DynamoDB transactions, authentication, recovery, and reconciliation — and 4 end-to-end Chrome browser tests, we verified that duplicate retries never create extra requests, stale updates return HTTP 409 instead of overwriting newer state, unauthenticated and unauthorized calls are rejected, and every mutation produces a versioned audit record.

---

### Part 5 — Closing (4:20–4:50)

**Visuals:** Clean summary card with 4 takeaways + project name + team credits.

- Reliable resource coordination with zero oversubscription
- Controlled atomic allocation, recovery, and reconciliation
- Full versioned auditability and Cognito role-based access
- Resilient offline-first field reporting

**Narration:**
> WarmReach brings reliable resource allocation, clear accountability, and resilient offline field reporting to cold-wave community outreach. Thank you for watching.
