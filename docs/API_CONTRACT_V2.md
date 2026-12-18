# WarmReach API Contract — Offline Synchronisation

**Status:** Partially implemented in the local FastAPI prototype. JWT authentication and role checks are implemented locally; live Cognito, frontend sign-in, and production deployment remain unverified. This document distinguishes current behaviour from planned production behaviour. Coordinate changes with frontend and data owners before changing shared fields.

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

Allowed transitions:

```text
PENDING_REVIEW -> REVIEWED | CLOSED
REVIEWED       -> ASSIGNED | CLOSED
ASSIGNED       -> ASSISTED | CLOSED
ASSISTED        -> CLOSED
CLOSED          -> no further transitions
```

## 5. Validation and demo data

- Categories: `blanket`, `warm_clothing`, `food`, `shelter`, `other`.
- Description: 10–1000 characters.
- Requested items: 1–10.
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
