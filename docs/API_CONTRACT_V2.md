# WarmReach API Contract — Offline Sync Revision

**Status: Proposed.** Backend, frontend and data-model owners must agree before implementation.

## Event model
- `event_id`: client-generated UUID created once per event and reused on every retry.
- `request_id`: server-side assistance request identifier.
- `client_created_at`: informational, untrusted client timestamp.
- `server_received_at`: server-generated UTC timestamp.
- `version`: server-side record version for optimistic concurrency.

## Single event endpoint
`POST /v1/sync/events`

Example:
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

First acceptance (`201`):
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

Duplicate retry (`200`):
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

Same event ID with a different payload hash must return `409 Conflict`. Never create a second request for a repeated ID.

## Other endpoints
- `GET /v1/assistance-requests`
- `GET /v1/assistance-requests/{request_id}`
- `PATCH /v1/assistance-requests/{request_id}/status`
- `GET /v1/resources`

Status update example:
```json
{
  "status": "REVIEWED",
  "expected_version": 1
}
```
Return `409 Conflict` on stale version; do not silently overwrite.

Transitions:
- `PENDING_REVIEW` → `REVIEWED` or `CLOSED`
- `REVIEWED` → `ASSIGNED` or `CLOSED`
- `ASSIGNED` → `ASSISTED` or `CLOSED`
- `ASSISTED` → `CLOSED`
- `CLOSED` → no further transitions

## Client states
`PENDING_SYNC`, `SYNCING`, `SYNCED`, `SYNC_FAILED`. A timeout is uncertain, not proof of rejection. Retry with the same `event_id`.

## Validation and authorisation
- Categories: `blanket`, `warm_clothing`, `food`, `shelter`, `other`.
- Description 10–1000 characters; 1–10 requested items.
- Use fictional/coarse demo area only.
- Reject unknown event types/schema versions and oversized payloads.
- Deployed event submission requires authenticated volunteer identity.
- Listing all reports and coordinator status updates require coordinator role.
- Backend derives roles from verified identity claims, never a client-supplied `role`.

## Migration note
Existing `/assistance-requests` FastAPI routes are a temporary in-memory prototype. Keep them working while adding the sync endpoint alongside them. Migrate the frontend and remove obsolete routes only after team agreement and passing tests. Single-event sync first; batch sync is a stretch goal.
