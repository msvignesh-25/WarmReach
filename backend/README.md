# WarmReach Backend

## Start locally

Use the [root setup](../README.md) for the loopback PWA and API demo.
The app is mounted at /api in that launcher. For API-only use, configure
AUTH_JWT_ISSUER and AUTH_JWT_AUDIENCE, plus exactly one of AUTH_JWT_SECRET
(at least 32 random characters for local testing only) or AUTH_JWT_JWKS_URL
(HTTPS Cognito key set). Set WARMREACH_DB to a writable SQLite path or
WARMREACH_TABLE to a provisioned DynamoDB table. Leaving both unset uses
volatile dictionaries. Do not combine them. The loopback demo defaults to
`WARMREACH_DB=warmreach-demo.sqlite3`. To use DynamoDB, leave `WARMREACH_DB`
empty, set `WARMREACH_TABLE` to the provisioned table name, and configure the
AWS SDK region/credentials outside the application. The DynamoDB adapter has been simulated locally with Moto. A supplied deployment report records a live synthetic persistence check; see the [AWS deployment and verification guide](../docs/AWS_DEPLOYMENT_AND_VERIFICATION.md). Broader production durability and operations remain unverified.

From the repo root run `python -m uvicorn backend.app.main:app`.
Use a signed Bearer access token for report operations. See the
[role matrix](../docs/member3-reliability.md) and [storage model](../docs/INTEGRATION.md).
For local HS256 API-only use, configure `AUTH_JWT_SECRET` (32+ random
characters), `AUTH_JWT_ISSUER`, and `AUTH_JWT_AUDIENCE`, and leave
`AUTH_JWT_JWKS_URL` empty. For Cognito mode, leave the secret empty and set the
exact issuer, app client ID as audience, and HTTPS JWKS URL. The application
does not load `.env` automatically. The loopback demo provisions its own
temporary synthetic identity; do not expose it beyond localhost.

## Routes currently implemented

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | Returns API health |
| POST | `/assistance-requests` | Volunteer or coordinator; creates request (initial version `1`) |
| GET | `/assistance-requests` | Coordinator; lists requests |
| GET | `/assistance-requests/{request_id}` | Coordinator; retrieves one request |
| PATCH | `/assistance-requests/{request_id}/status` | Coordinator; requires `status` and `expected_version` |
| GET | `/resources` | Returns synthetic demo resources |
| POST | `/v1/sync/events` | Volunteer or coordinator; accepts one event and performs idempotency checks |

Protected routes require `Authorization: Bearer <JWT>`. Local HS256 tokens take their role only from the verified `role` claim. Cognito RS256 tokens take roles only from the verified `cognito:groups` list. Supported role names are exactly `volunteer` and `coordinator`; client-supplied role headers or body fields are ignored. Missing or invalid authentication returns `401`; an authenticated token without permission returns `403`.

The `/v1/assistance-requests...` routes shown as a future target in some contract sections are **not currently implemented**. The working prototype paths are the unversioned `/assistance-requests...` paths above.


## Request fulfilment

The coordinator can create/list synthetic resource points (`POST/GET /resource-points`), add stock (`POST /resource-points/{point_id}/inventory`), list/adjust inventory (`GET /resource-inventory`, `PATCH /resource-inventory/{resource_id}`), and allocate stock using a verified volunteer access token (`POST /assistance-requests/{request_id}/assignments`). Inventory updates and assignment reservations require optimistic versions; reservation and task/request writes are atomic in SQLite and DynamoDB adapters. DynamoDB list operations scan the small prototype table.

`GET /tasks` returns all tasks to a coordinator and only tasks for the verified JWT subject to a volunteer. An assigned volunteer can `POST /tasks/{task_id}/response` with `{ "expected_version": 1, "action": "accept" }` or `"decline"`; declining releases reserved stock and returns the request to `REVIEWED`. After acceptance, the volunteer records collection (`POST /tasks/{task_id}/collection`), then delivery (`POST /tasks/{task_id}/delivery`) with delivered resource IDs/quantities and `volunteer_confirmation: true`. A coordinator verifies or rejects the report at `POST /tasks/{task_id}/verification`. Verification advances the request to `ASSISTED`; only that verified state can be closed through the status PATCH endpoint.

Two additional coordinator-only atomic workflows handle exceptions:
- `POST /tasks/{task_id}/recovery` (`expected_version`, non-blank `reason`): recovers an uncollected `OFFERED` or `ACCEPTED` assignment to `RECOVERED`, atomically releases reserved stock back to `available_quantity`, returns the request to `REVIEWED` (`assignment_id: null`, `last_recovered_task_id`), and writes task, request, and inventory audit records.
- `POST /tasks/{task_id}/reconciliation` (`expected_version`, non-blank `reason`, `resources` with `resource_id`, `returned_quantity`, `lost_quantity`): reconciles a `COLLECTED` or `DELIVERY_REJECTED` task to `RECONCILED`. Every collected resource must appear once with `returned_quantity + lost_quantity == collected` and `> 0`. Returned units move from `consumed_quantity` back to `available_quantity`, lost units remain in `consumed_quantity` and are audited as `lost_quantity`, and the request returns to `REVIEWED` (`assignment_id: null`, `last_reconciled_task_id`, `delivery_verified: false`).

Unassigned `PENDING_REVIEW` or `REVIEWED` requests can be explicitly cancelled at `POST /assistance-requests/{request_id}/cancellation`.

All points, stock, tasks and reports in the UI are synthetic. New request payloads may include `requested_quantities`, a category-to-positive-integer map whose keys must exactly match `items_requested`. For backward compatibility, older clients omitting the map mean one unit per requested category. Assignment must match every requested quantity exactly; partial fulfilment is rejected. Inventory `available_quantity` means unreserved stock; signed adjustments require a reason and cannot remove reserved or consumed stock. Reservation, release and collection move balances among available, reserved and consumed. These changes are append-only audited.

Assignment identity is derived from a verified volunteer access token in normal verifier mode; any supplied subject string is ignored. The loopback demo accepts only the fixed synthetic subject `demo-volunteer`. Do not use that local identity rule as production identity validation. Request status transitions remain constrained: use fulfilment endpoints for assignment and assistance, verify delivery before closure, and cancel only an unassigned request.

The PWA's offline queue still synchronizes with the cloud API; it does not exchange queued events directly between nearby devices. Peer protocol, simulator, and real-device transport remain planned.
## Event synchronisation

`POST /v1/sync/events` accepts an event containing:
- `event_id`: client-generated UUID.
- `event_type`: currently `ASSISTANCE_REQUEST_CREATED`.
- `schema_version`: currently `1`.
- `client_created_at`: client timestamp, treated as informational.
- `payload`: validated assistance-request data.

The backend calculates SHA-256 over canonical JSON containing `event_type`, `schema_version`, and `payload`. The client timestamp is excluded from the hash.

| Scenario | HTTP status | Result |
|---|---:|---|
| New event | `201` | `ACCEPTED`; creates one request |
| Same event ID and same content | `200` | `ALREADY_PROCESSED`; returns original request ID |
| Same event ID but different content | `409` | Conflict; no second request is created |

The client must persist the event ID and reuse it on every retry. A timeout does not prove that the server rejected the event.

## Status versioning

A status update body must include the version the client last read:

```json
{
  "status": "REVIEWED",
  "expected_version": 1
}
```

If the stored version differs from `expected_version`, the API returns `409 Conflict`. A valid status change increments the version. Repeating the current status does not increment it.

Allowed generic `PATCH /assistance-requests/{request_id}/status` transitions:

```text
PENDING_REVIEW -> REVIEWED
ASSISTED       -> CLOSED   (requires delivery_verified == true)
CLOSED         -> no further transition
```

`REVIEWED -> ASSIGNED` is owned by `POST /assistance-requests/{request_id}/assignments`. `ASSIGNED -> ASSISTED` is owned by `POST /tasks/{task_id}/verification`. Declining an offer, recovering an uncollected task, or reconciling a collected/rejected-delivery task atomically returns `ASSIGNED -> REVIEWED`. Unassigned `PENDING_REVIEW` or `REVIEWED` requests can be cancelled via `POST /assistance-requests/{request_id}/cancellation` (`status: CLOSED`, `closure_type: CANCELLED`).

SQLite and DynamoDB storage modes use transactional conditional writes for status versioning; the in-memory fallback is process-local. DynamoDB behaviour has been simulated locally with Moto, not verified against a live AWS table.

## Validation

The current request model enforces:
- Description: 10–1000 characters.
- Category: `blanket`, `warm_clothing`, `food`, `shelter`, or `other`.
- Requested items: 1–10.
- Location text: 2–120 characters.
- Language: defaults to `en`, length 2–10.

Use fictional/coarse demo locations only.

## Tests and deployment

Run `python -m pytest -q --runxfail backend/tests tests/reliability` from the
repository root. See [cloud rehearsal](../infrastructure/README.md) for
remaining deployment, access and cost checks.

On 20 December 2026, the local suite passed **117 Python tests** (1 Starlette `TestClient` deprecation warning) and four Chrome E2E scenarios against disposable SQLite storage. The AWS Mumbai (`ap-south-1`) demo stack `warmreach-demo` is deployed at `UPDATE_COMPLETE`; live acceptance testing for the newly deployed recovery and reconciliation workflows remains pending. See the [AWS deployment and verification guide](../docs/AWS_DEPLOYMENT_AND_VERIFICATION.md).

`WARMREACH_DB` selects SQLite;
`WARMREACH_TABLE` selects DynamoDB; leave both unset for volatile in-memory
storage. Do not set both.
