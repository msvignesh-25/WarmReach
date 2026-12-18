# WarmReach Backend

## Current status

The backend is a local FastAPI prototype. It currently uses in-memory Python dictionaries for assistance requests and processed sync events. Data is lost when the process restarts.

Implemented:
- Health check.
- Assistance-request CRUD-style prototype routes (create, list, retrieve, status update).
- Single-event synchronisation endpoint.
- Payload-hash-based idempotency checks.
- Request versioning and stale-update rejection.
- Status-transition validation.
- Automated tests: 9 passing.

Not implemented yet:
- DynamoDB persistence.
- Atomic conditional writes across multiple workers.
- Authentication and role-based authorisation.
- AWS Lambda/API Gateway deployment.
- Browser-side offline queue.

## Project layout

```text
backend/
├── app/
│   └── main.py
├── tests/
│   ├── test_sync.py
│   └── test_status_versioning.py
└── requirements.txt
```

## Setup

Run from the repository root:

```bash
python -m venv .venv
```

Activate `.venv`, then:

```bash
python -m pip install -r backend/requirements.txt
python -m pip install pytest httpx
```

Run the API:

```bash
uvicorn backend.app.main:app --reload
```

Interactive Swagger UI:

```text
http://127.0.0.1:8000/docs
```

## Routes currently implemented

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | Returns API health |
| POST | `/assistance-requests` | Creates a prototype request; initial version is `1` |
| GET | `/assistance-requests` | Lists in-memory requests |
| GET | `/assistance-requests/{request_id}` | Retrieves one request |
| PATCH | `/assistance-requests/{request_id}/status` | Requires `status` and `expected_version` |
| GET | `/resources` | Returns synthetic demo resources |
| POST | `/v1/sync/events` | Accepts one event and performs idempotency checks |

The `/v1/assistance-requests...` routes shown as a future target in some contract sections are **not currently implemented**. The working prototype paths are the unversioned `/assistance-requests...` paths above.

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

Allowed transitions:

```text
PENDING_REVIEW -> REVIEWED | CLOSED
REVIEWED       -> ASSIGNED | CLOSED
ASSIGNED       -> ASSISTED | CLOSED
ASSISTED       -> CLOSED
CLOSED         -> no further transition
```

This is prototype-level optimistic concurrency. The dictionary lookup and update are not an atomic multi-worker transaction. Production storage must use a conditional update/transaction (for example, a DynamoDB condition on the expected version).

## Validation

The current request model enforces:
- Description: 10–1000 characters.
- Category: `blanket`, `warm_clothing`, `food`, `shelter`, or `other`.
- Requested items: 1–10.
- Location text: 2–120 characters.
- Language: defaults to `en`, length 2–10.

Use fictional/coarse demo locations only.

## Tests

From the repository root:

```bash
python -m pytest -v backend/tests/
```

Expected current result:

```text
9 passed
```

Test modules:
- `test_sync.py`
- `test_status_versioning.py`

## Production hardening backlog

1. Persist requests and event-idempotency records in DynamoDB.
2. Use atomic conditional writes for idempotency and optimistic concurrency.
3. Add authenticated volunteer and coordinator identities.
4. Enforce role authorisation on the server using verified identity claims.
5. Add structured audit events and CloudWatch observability.
6. Add payload-size limits, rate limits and operational error handling.
7. Integrate the browser's durable IndexedDB outbox and retry workflow.
8. Deploy through API Gateway and Lambda with least-privilege IAM.
