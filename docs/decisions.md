# WarmReach — Technical Decisions

This file records current technical decisions and implementation status. New shared-interface decisions should be added with date, rationale and impact.

## Decision 1 — Volunteer-assisted reporting

**Date:** 17 December 2026  
**Decision:** The primary workflow is a field volunteer recording a report on behalf of someone who may not have a phone or connectivity.  
**Rationale:** A victim-facing online form alone does not address the offline field scenario.  
**Impact:** The client must support local persistence and delayed synchronisation.

## Decision 2 — Offline event identity

**Date:** 17 December 2026  
**Decision:** The client generates a UUID `event_id` once per logical event and reuses it on every retry. The backend generates `request_id` after first acceptance.  
**Rationale:** Client retry identity must remain stable while server request identity remains authoritative.  
**Impact:** The frontend must persist event ID and payload together before sending. Two devices independently creating separate events are separate submissions; idempotency does not automatically detect two reports about the same real-world need.

## Decision 3 — Single-event sync first

**Date:** 17 December 2026  
**Decision:** Implement `POST /v1/sync/events` for one event before considering batch sync.  
**Rationale:** Smaller contract and easier verification within the hackathon timeframe.  
**Status:** Implemented in local FastAPI prototype.

## Decision 4 — Payload hash for idempotency integrity

**Date:** 17 December 2026  
**Decision:** Store a SHA-256 hash of canonical event content (`event_type`, `schema_version`, `payload`). Exclude `client_created_at`.  
**Rationale:** Identical retries should be acknowledged; reuse of the same event ID with changed content should be rejected.  
**Status:** Implemented and tested.

## Decision 5 — HTTP response semantics for sync

**Date:** 17 December 2026  
**Decision:**
- First acceptance: `201 Created`.
- Identical retry: `200 OK` with `ALREADY_PROCESSED`.
- Same ID with changed content: `409 Conflict`.

**Status:** Implemented and tested.

## Decision 6 — Optimistic concurrency for request status

**Date:** 17 December 2026  
**Decision:** Status update includes `expected_version`. Successful status changes increment the request version. Stale versions and invalid transitions return `409`. A no-op update to the existing status does not increment the version.  
**Rationale:** Prevent stale coordinator screens from silently overwriting newer updates.  
**Status:** Implemented and tested in the in-memory prototype. Production must use an atomic database conditional update.

## Decision 7 — Status lifecycle

**Allowed transitions:**
- `PENDING_REVIEW` → `REVIEWED` or `CLOSED`
- `REVIEWED` → `ASSIGNED` or `CLOSED`
- `ASSIGNED` → `ASSISTED` or `CLOSED`
- `ASSISTED` → `CLOSED`
- `CLOSED` → no further transitions

**Status:** Implemented and tested.

## Decision 8 — In-memory storage is temporary

**Date:** 17 December 2026  
**Decision:** Keep the local prototype simple, but do not treat in-memory dictionaries as production storage.  
**Rationale:** Fast local iteration; no persistence or multi-worker consistency.  
**Next step:** DynamoDB with conditional writes/transactions.

## Decision 9 — Bedrock is deferred

**Date:** 17 December 2026  
**Decision:** Do not make Bedrock a dependency for the core workflow.  
**Rationale:** Core sync, persistence, security and deployment take priority.  
**Guardrail:** If later enabled, use for assistive extraction only, with schema validation and human review.

## Decision 10 — Synthetic demo data

**Date:** 17 December 2026  
**Decision:** Use fictional/coarse locations and synthetic request/resource records.  
**Rationale:** Protect vulnerable people and avoid unsupported claims about real capacity or partnerships.


## Integration branch · 18 December 2026 · proposed for team review

Use SQLite for the offline demo and conditional DynamoDB transactions for
the cloud adapter. Keep the documented sync and status paths. The loopback
launcher is separate from Lambda. No hosted service or spending is authorised
by this entry. See [integration notes](INTEGRATION.md) for verification.
