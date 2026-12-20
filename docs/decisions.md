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
**Status:** Implemented. SQLite and DynamoDB modes use atomic conditional writes; DynamoDB is simulated locally and live AWS behavior remains unverified. In-memory fallback is process-local.

## Decision 7 — Status lifecycle

**Generic `PATCH /assistance-requests/{request_id}/status` transitions:**
- `PENDING_REVIEW` → `REVIEWED`
- `ASSISTED` → `CLOSED` (only when `delivery_verified` is true)
- `CLOSED` → no further transitions

**Workflow-owned transitions:**
- Assignment (`POST /assistance-requests/{request_id}/assignments`): `REVIEWED` → `ASSIGNED`
- Verification (`POST /tasks/{task_id}/verification`): `ASSIGNED` → `ASSISTED`
- Decline (`POST /tasks/{task_id}/response`), Recovery (`POST /tasks/{task_id}/recovery`), or Reconciliation (`POST /tasks/{task_id}/reconciliation`): `ASSIGNED` → `REVIEWED`
- Cancellation (`POST /assistance-requests/{request_id}/cancellation`): `PENDING_REVIEW` or `REVIEWED` → `CLOSED` (`closure_type=CANCELLED`)

**Status:** Implemented and tested.

## Decision 8 — In-memory storage is temporary

**Date:** 17 December 2026  
**Decision:** Keep a volatile in-memory fallback for isolated tests, but do not treat it as durable storage.
**Rationale:** Fast local iteration; no persistence or multi-worker consistency.  
**Current implementation:** SQLite is used by the local demo; an optional DynamoDB adapter uses conditional transactions. Unset storage configuration falls back to volatile in-memory stores.

## Decision 9 — Bedrock is deferred

**Date:** 17 December 2026  
**Decision:** Do not make Bedrock a dependency for the core workflow.  
**Rationale:** Core sync, persistence, security and deployment take priority.  
**Guardrail:** If later enabled, use for assistive extraction only, with schema validation and human review.

## Decision 10 — Synthetic demo data

**Date:** 17 December 2026  
**Decision:** Use fictional/coarse locations and synthetic request/resource records.  
**Rationale:** Protect vulnerable people and avoid unsupported claims about real capacity or partnerships.


## Integration implementation merged into main · 18 December 2026

Use SQLite for the offline demo and conditional DynamoDB transactions for
the cloud adapter. Keep the documented sync and status paths. The loopback
launcher is separate from Lambda. This implementation does not itself authorise
cloud spending; live deployment remains subject to team review. See
[integration notes](INTEGRATION.md) for verification.

## Decision 12 — JWT authentication and roles · merged 18 December 2026

Use one configured verifier: local HS256 with `AUTH_JWT_SECRET`, or Cognito
RS256 with the configured JWKS URL. Require issuer and audience, and in Cognito
mode validate access-token purpose and app client ID. Supported roles are
`volunteer` and `coordinator`, derived only from verified claims. Local tests
cover mocked JWKS and generated keys; live Cognito remains unverified.

## Decision 13 — Transactional request fulfilment · local implementation

Keep request reports, resource points, inventory, assignments, and audit rows in the existing single-table/key-value storage model using namespaced `pk` values. Use conditional transaction writes for stock reservations, assignment state and request versions; do not add a DynamoDB index or change the deployed template for this slice. List operations use scans and are suitable only for the small synthetic demo. Inventory tracks unreserved available, reserved, and consumed units; explicit signed adjustments require a reason and cannot reduce available stock below zero. Collection consumes a reservation, decline releases it, and a coordinator verifies volunteer-reported delivery before the request may close. New requests carry explicit per-category quantities; legacy requests without them remain compatible as one unit per listed category. Partial fulfilment is rejected. Production assignment requires a volunteer access token verified using the configured JWT verifier; the loopback demo accepts only its fixed synthetic volunteer subject. Token validity does not provide an administrative directory lookup or immediate token revocation check.

## Decision 14 — Peer transport remains unverified · planned

Build and test a transport-neutral, versioned store-and-forward envelope and simulated transport before integrating radio/network APIs. Do not claim Wi-Fi Direct, Bluetooth, or no-internet WebRTC works in the current PWA. Browser Web Bluetooth is limited-availability and secure-context-only; WebRTC requires signaling. If target devices are Android-only, evaluate a small native Android companion using Wi-Fi Direct on actual target devices. No peer protocol or real transport is implemented in this slice.

## Decision 15 — Atomic recovery and reconciliation workflows · implemented

Add coordinator-only `POST /tasks/{task_id}/recovery` (for uncollected `OFFERED`/`ACCEPTED` tasks) and `POST /tasks/{task_id}/reconciliation` (for `COLLECTED`/`DELIVERY_REJECTED` tasks) so stuck or rejected assignments can release or account for inventory without bypassing optimistic version checks or audit trails. Both return the parent request atomically to `REVIEWED` for safe reassignment or cancellation. Live AWS acceptance testing against the updated `warmreach-demo` stack remains pending.
