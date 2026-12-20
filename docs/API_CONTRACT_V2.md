# WarmReach API Contract — Offline Synchronisation

**Status:** Verified against `backend/app/main.py` and `backend/app/storage.py` (117 passing Python tests locally). AWS deployment `warmreach-demo` (`ap-south-1`) is reported at `UPDATE_COMPLETE`; dedicated live AWS acceptance testing for recovery and reconciliation remains pending. Coordinate changes with frontend and data owners before changing shared fields.

## 1. Event model

| Field | Owner | Meaning |
|---|---|---|
| `event_id` | Client | UUID created once per logical event and reused on every retry |
| `request_id` | Server | Identifier generated when the event is first accepted |
| `client_created_at` | Client | Informational timestamp; not trusted as server receipt time |
| `server_received_at` | Server | UTC timestamp assigned when the event is first accepted |
| `version` | Server | Request version used for optimistic concurrency |

The client must persist the event and its `event_id` locally before attempting network submission. A retry after timeout must reuse the same ID and payload.

## 2. Implemented endpoint: single-event sync

`POST /v1/sync/events`

Current supported event:
- `event_type`: `ASSISTANCE_REQUEST_CREATED`
- `schema_version`: `1`

Example request:

```json
{
  "event_id": "9e49d78d-2f6a-4df4-9e50-6e4b4efbd12a",
  "event_type": "ASSISTANCE_REQUEST_CREATED",
  "schema_version": 1,
  "client_created_at": "2026-12-17T10:30:00Z",
  "payload": {
    "description": "Synthetic demo report: a person needs a warm blanket.",
    "need_category": "blanket",
    "items_requested": ["blanket"],
    "requested_quantities": {"blanket": 2},
    "location_text": "DEMO_AREA_01",
    "language": "en"
  }
}
```

### First acceptance — `201 Created`

```json
{
  "event_id": "9e49d78d-2f6a-4df4-9e50-6e4b4efbd12a",
  "request_id": "server-generated-id",
  "result": "ACCEPTED",
  "duplicate": false,
  "server_received_at": "2026-12-17T10:30:04Z",
  "version": 1
}
```

### Identical retry — `200 OK`

```json
{
  "event_id": "9e49d78d-2f6a-4df4-9e50-6e4b4efbd12a",
  "request_id": "server-generated-id",
  "result": "ALREADY_PROCESSED",
  "duplicate": true,
  "server_received_at": "2026-12-17T10:30:04Z",
  "version": 1
}
```

### Conflicting reuse — `409 Conflict`

If an existing `event_id` is submitted with a different canonical payload hash, the backend rejects it with `409 Conflict`. It must not create another request for that ID.

### Hash definition

The prototype computes SHA-256 over canonical JSON containing:
- `event_type`
- `schema_version`
- `payload`

Canonical JSON uses sorted keys and compact separators. `client_created_at` is excluded because it is informational and may differ between retries. The payload content and event type/schema version determine whether a retry is identical.

## 3. Implemented prototype routes

The following routes are the paths currently implemented in `backend/app/main.py`:

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/assistance-requests` | Create a request |
| GET | `/assistance-requests` | List requests |
| GET | `/assistance-requests/{request_id}` | Retrieve a request |
| PATCH | `/assistance-requests/{request_id}/status` | Update status with version check |
| GET | `/resources` | List synthetic resources |

The versioned paths `/v1/assistance-requests...` are a possible future API migration target; they are not implemented in the current prototype.

### Authentication and endpoint access

Protected endpoints require `Authorization: Bearer <JWT>`. The application verifies the signature, configured issuer, expiration, and subject. Local HS256 tokens must also match `AUTH_JWT_AUDIENCE`; Cognito RS256 access tokens are verified with the configured JWKS and must contain `token_use: access` and the configured app client ID in `client_id`.

The verifier is configured with issuer and audience plus exactly one mechanism: a local `AUTH_JWT_SECRET`, or `AUTH_JWT_JWKS_URL` for Cognito-compatible RS256. Invalid configuration prevents application startup. See the README for safe environment examples.

Supported roles are `volunteer` and `coordinator`. Local HS256 identities use the signed `role` claim. Cognito identities use the signed `cognito:groups` list. The claims are selected according to the configured verifier; request-body roles and arbitrary role headers do not grant access.

| Endpoint | Access |
|---|---|
| `GET /health` | Public |
| `GET /resources` | Public |
| `POST /assistance-requests` | Volunteer, Coordinator |
| `POST /v1/sync/events` | Volunteer, Coordinator |
| `GET /assistance-requests` | Coordinator |
| `GET /assistance-requests/{request_id}` | Coordinator |
| `PATCH /assistance-requests/{request_id}/status` | Coordinator |

Missing or invalid credentials return `401 Unauthorized` with a Bearer challenge. A valid credential without the endpoint's required role returns `403 Forbidden`. Public routes do not require a token.

## 4. Status update and optimistic concurrency

The PATCH request body requires both fields:

```json
{
  "status": "REVIEWED",
  "expected_version": 1
}
```

Rules:
- Missing `expected_version` is rejected by request validation (`422`).
- If the supplied version differs from the stored version, return `409 Conflict`.
- A valid transition updates status and increments `version`.
- Repeating the current status returns the current record without incrementing the version.
- Invalid transitions return `409 Conflict`.

A stale-version response identifies the conflict and includes the current and expected versions.

The generic status PATCH route permits only the following transitions; it cannot skip the fulfilment workflow:

```text
PENDING_REVIEW -> REVIEWED
ASSISTED       -> CLOSED (requires verified delivery)
CLOSED         -> no further transitions
```

The assignment and delivery endpoints own `REVIEWED -> ASSIGNED -> ASSISTED`. The cancellation endpoint closes only an unassigned `PENDING_REVIEW` or `REVIEWED` request and records `closure_type=CANCELLED`.

## 5. Validation and demo data

- Categories: `blanket`, `warm_clothing`, `food`, `shelter`, `other`.
- Description: 10–1000 characters.
- Requested categories: 1–10. Optional `requested_quantities` maps each category in `items_requested` to an integer from 1–100000. New clients should provide it. Legacy payloads without it remain accepted and are interpreted as one unit per listed category.
- Location text: 2–120 characters.
- Language: default `en`, length 2–10.
- Use fictional/coarse demo locations only.
- Synthetic resource records must be labelled as demo data.

## 6. Client sync states

Recommended client states:
- `PENDING_SYNC`
- `SYNCING`
- `SYNCED`
- `SYNC_FAILED`

A timeout is an uncertain outcome, not proof of rejection. Retry with the same event ID and payload. Do not generate a new event ID for a retry.

## 7. Implemented protections

Report writes and sync require a verified volunteer or coordinator token. Listing,
retrieving and updating status require coordinator access. Health and demo stock
remain public. Missing or invalid credentials return 401. Insufficient permissions
return 403. The loopback demo adds an /api prefix through its mount only.

The PWA persists events in IndexedDB. SQLite and DynamoDB use transactions for
receipts and versioned status changes. If a competing transaction cannot yet
be read, a temporary 503 means retry with the same event. The default in-memory
fallback is process-local and loses data on restart. See the
[storage and audit model](INTEGRATION.md). POST and PATCH reject bodies over 64 KiB with HTTP 413 in this branch. Validation errors omit submitted values. Live cloud
monitoring and any future versioned route migration still require team review.

## 8. Request fulfilment extension

The fulfilment endpoints below are implemented in the current backend. They preserve the existing request and sync routes and use namespaced records in the existing single-table storage adapter (`point:`, `inventory:`, `task:`, and audit keys). DynamoDB scans are used for the small demo lists; this is not a large-scale access pattern. No table or IAM template change is required by this implementation.

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/resource-points` | Coordinator | Register a synthetic resource point (`name`, `area`, `provider`). |
| GET | `/resource-points` | Coordinator | List resource points. |
| POST | `/resource-points/{point_id}/inventory` | Coordinator | Add a synthetic category, starting unreserved quantity, and reason. |
| GET | `/resource-inventory` | Coordinator | List available/reserved stock. |
| PATCH | `/resource-inventory/{resource_id}` | Coordinator | Apply a non-zero signed `quantity_delta` with a reason and `expected_version`; negative adjustments can remove only unreserved available stock. |
| POST | `/assistance-requests/{request_id}/assignments` | Coordinator | Atomically reserve exact requested quantities, verify a volunteer access token, assign its verified subject, and advance request to `ASSIGNED`. |
| GET | `/tasks` | Volunteer: own tasks; Coordinator: all | List task assignments. |
| POST | `/tasks/{task_id}/response` | Assigned Volunteer | Accept or decline an offered task with `expected_version`. |
| POST | `/tasks/{task_id}/collection` | Assigned Volunteer | Record collection after accepting. |
| POST | `/tasks/{task_id}/delivery` | Assigned Volunteer | Report delivery and confirm it, after collection. |
| POST | `/tasks/{task_id}/verification` | Coordinator | Verify or return a reported delivery for another check. |
| POST | `/tasks/{task_id}/recovery` | Coordinator | Atomically recover an uncollected `OFFERED` or `ACCEPTED` assignment to `RECOVERED`, release reserved stock to `available_quantity`, return request to `REVIEWED` (`last_recovered_task_id`), and write audit records. |
| POST | `/tasks/{task_id}/reconciliation` | Coordinator | Atomically reconcile a `COLLECTED` or `DELIVERY_REJECTED` task to `RECONCILED` with per-resource `returned_quantity` and `lost_quantity` summing to collected quantity, restore returned stock from `consumed_quantity` to `available_quantity`, return request to `REVIEWED` (`last_reconciled_task_id`, `delivery_verified=false`), and write audit records. |
| POST | `/assistance-requests/{request_id}/cancellation` | Coordinator | Explicitly cancel an unassigned request with a reason and version. |

Example coordinator allocation (token value is supplied at runtime, is verified and is never persisted):

```json
{
  "expected_version": 2,
  "volunteer_access_token": "<short-lived volunteer access token>",
  "allocations": [
    { "resource_id": "inventory-record-id", "quantity": 1 }
  ]
}
```

The inventory item contains `resource_id`, `resource_type`, `available_quantity` (unreserved stock), `reserved_quantity`, `consumed_quantity`, `point_id`, location, provider, `last_updated_at`, `version`, and `is_demo_data`. Stock addition and removal use explicit signed deltas and reasons. A removal cannot reduce unreserved stock below zero; reservations are not overwritten by an adjustment. Reservation moves units from available to reserved, decline moves them back, and collection moves them from reserved to consumed. Every inventory mutation has an append-only audit record containing entity, version, action, quantity, actor, timestamp and reason when applicable. Assignments must match every requested category quantity exactly and all stock must come from one point. Partial fulfilment is rejected.

For assignment outside the local launcher, the coordinator supplies a volunteer access token; the backend verifies its signature, issuer, expiry, subject, client and role claims using the configured verifier, then derives the task subject from verified claims. A body-provided subject is ignored. The local launcher permits only the fixed synthetic subject `demo-volunteer`. This validates signed Cognito access-token claims; it does not query an administrative user directory or detect token revocation before expiry. No Cognito administrative API or extra IAM permission is used.

A task records request ID, assigned volunteer subject, assignment time, status/version, allocated resources, collection point, collection record, delivery record, volunteer confirmation, and coordinator verification. Volunteers see only tasks whose `volunteer_sub` equals their verified JWT `sub`; coordinators may list all tasks. Assignment and stock writes use conditional transactions. Competing allocations on the same inventory version result in one success and a `409` conflict rather than overselling. Declining an offered task releases its reservation and returns the request to `REVIEWED`. Collection consumes the reserved quantity from the point's stock. A rejected delivery remains unfulfilled and can be reported again. Coordinator verification changes the request to `ASSISTED`; only then can the ordinary status endpoint close it. Direct status updates cannot create `ASSIGNED`/`ASSISTED` or close an unverified request. An unassigned request can instead be explicitly cancelled.

```text
Request: PENDING_REVIEW -> REVIEWED -> ASSIGNED -> ASSISTED -> CLOSED
Task:    OFFERED -> ACCEPTED -> COLLECTED -> DELIVERY_REPORTED -> VERIFIED
                         \-> DECLINED (reservation released; request -> REVIEWED)
Recovery:     OFFERED | ACCEPTED -> RECOVERED (reservation released; request -> REVIEWED)
Delivery:     DELIVERY_REPORTED -> DELIVERY_REJECTED -> DELIVERY_REPORTED
Reconcile:    COLLECTED | DELIVERY_REJECTED -> RECONCILED (returned->available, lost stays consumed; request -> REVIEWED)
Cancellation: PENDING_REVIEW | REVIEWED -> CLOSED (closure_type=CANCELLED)
```

Invalid state/version, insufficient stock, mismatched delivered quantities, or conflicting writes return `409`; malformed input returns `422`; a missing record returns `404`; missing/invalid credentials return `401`; an authenticated role or volunteer subject without permission returns `403`. Delivery verification is a coordinator attestation to the synthetic report, not independent proof of real-world receipt.

## 9. Peer store-and-forward status

The PWA currently stores reports on one device in IndexedDB and synchronizes them to the backend. It does not exchange queued reports directly between devices. No peer message envelope, simulated transport, or real radio transport is implemented yet. A future envelope should preserve the original `event_id`, distinguish peer receipt/forwarding from cloud synchronization, and include protocol version, origin device, timestamp, payload hash, message ID, hop metadata, and integrity information. The transport simulator and retry/duplicate tests are planned before real-device integration.
