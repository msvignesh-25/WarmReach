# WarmReach Backend

## Start locally

Use the [root setup](../README.md) for the loopback PWA and API demo.
The app is mounted at /api in that launcher. For API-only use, configure
AUTH_JWT_ISSUER and AUTH_JWT_AUDIENCE, plus exactly one of AUTH_JWT_SECRET
(at least 32 random characters for local testing only) or AUTH_JWT_JWKS_URL
(HTTPS Cognito key set). Set WARMREACH_DB to a writable SQLite path or
WARMREACH_TABLE to a provisioned DynamoDB table. Leaving both unset uses
volatile dictionaries. Do not combine them.

From the repo root run `python -m uvicorn backend.app.main:app`.
Use a signed Bearer access token for report operations. See the
[role matrix](../docs/member3-reliability.md) and [storage model](../docs/INTEGRATION.md).

## Routes currently implemented

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | Returns API health |
| POST | `/assistance-requests` | Creates a prototype request; initial version is `1` |
| GET | `/assistance-requests` | Lists requests |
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

## Tests and deployment

Run `python -m pytest -q --runxfail backend/tests tests/reliability` from the
repository root. See [cloud rehearsal](../infrastructure/README.md) for
remaining deployment, access and cost checks.
