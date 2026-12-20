# WarmReach — Hybrid Offline-First Implementation Plan

**Status:** Active plan. The fulfilment, recovery, and reconciliation workflows are implemented and verified locally (117 passing Python tests, 4 passing Chrome E2E scenarios). The `warmreach-demo` AWS stack (`ap-south-1`) is reported at `UPDATE_COMPLETE`; live acceptance testing for recovery/reconciliation, peer transfer, and production verification remain pending.

## 1. Objective

Build a volunteer-assisted coordination workflow that remains usable during intermittent connectivity. A volunteer records an assistance report on behalf of a person who may not have a phone or network access. The client stores the event locally and synchronises it when connectivity returns. Coordinators review and update request status.

The system is a coordination prototype, not an emergency response service.

## 2. Architecture direction

```text
Field volunteer
      |
      v
React PWA
      |
      +-- IndexedDB outbox
      |
      +-- connectivity-aware retry
      |
      v
HTTPS API
      |
      v
FastAPI prototype (current)
      |
      +-- event idempotency
      +-- request version checks
      +-- status transition validation
      +-- JWT authentication and role authorisation
      |
      v
SQLite demo or transient test stores
      |
      v
DynamoDB adapter (Moto tests; live synthetic persistence checks reported, broader verification pending)
```

Target cloud architecture:
- API Gateway for HTTPS API exposure.
- Lambda for backend execution.
- DynamoDB for durable request/event storage.
- Cognito as the intended production identity provider; live integration remains pending. The API already supports Cognito-compatible RS256/JWKS validation.
- IAM least privilege.
- CloudWatch logs and metrics.
- Amplify Hosting for the frontend, if confirmed by the team.

## 3. Delivery phases

### Phase 0 — Repository and contract
- [x] Repository and documentation established.
- [x] Offline sync event model documented.
- [x] Event ID and server request ID responsibilities defined.
- [x] Status transition model defined.
- [ ] Frontend and data owners confirm final contract details.

### Phase 1 — Local backend prototype
- [x] FastAPI health endpoint.
- [x] Assistance request create/list/get routes.
- [x] Synthetic resource endpoint.
- [x] Single-event sync endpoint.
- [x] SHA-256 canonical payload hashing.
- [x] Identical event retry returns original result.
- [x] Conflicting reuse of event ID returns `409`.
- [x] Request version field.
- [x] Optimistic concurrency check through `expected_version`.
- [x] Status transition validation.
- [x] JWT authentication and volunteer/coordinator role authorisation.
- [x] Backend authentication, sync, recovery, validation, persistence, gateway, inventory, assignment, collection, delivery and verification tests are present.
- [x] Coordinator resource-point and inventory APIs with versioned inventory adjustment.
- [x] Atomic stock reservation and request assignment; declines release reserved stock.
- [x] Volunteer-scoped task acceptance, collection and delivery reporting.
- [x] Coordinator delivery verification gates assistance completion and request closure.
- [x] Atomic recovery of uncollected assignments (`POST /tasks/{task_id}/recovery`) and reconciliation of returned/lost stock (`POST /tasks/{task_id}/reconciliation`).
- [x] Explicit cancellation for unassigned requests.

Acceptance evidence:
- First sync event returns `201`.
- Identical retry returns `200`.
- Same ID with changed content returns `409`.
- Valid status update increments version.
- Stale version and invalid transition return `409`.
- Missing expected version returns `422`.
- Current backend and reliability suite: `117 passed, 1 warning` locally (Starlette `TestClient` deprecation warning). See [README.md](../README.md) and [INTEGRATION.md](INTEGRATION.md).

### Phase 2 — Client offline queue
- [x] Generate event UUID once per logical report.
- [x] Persist event and ID in IndexedDB before network submission.
- [x] Display pending/syncing/synced/failed state.
- [x] Retry with the same event ID after timeout or reconnect.
- [x] Avoid losing queued events on refresh or tab closure.
- [x] Add tests for retry and local persistence behaviour.

### Phase 3 — Persistent backend
- [x] Define DynamoDB request and event-idempotency records.
- [x] Persist event hash, request ID, receipt timestamp and result.
- [x] Use conditional writes/transactions to prevent duplicate event creation.
- [x] Use conditional version update for status transitions.
- [x] Add integration tests against a test table or controlled local environment.

### Phase 4 — Identity and security
- [x] Authenticate volunteer event submission.
- [x] Restrict request listing and status changes to coordinator role.
- [x] Derive role from verified identity claims.
- [x] Add audit events for status changes.
- [x] Test 64 KiB body limits, validation redaction, and gateway adapter contracts locally.
- [ ] Verify live gateway throttling and deployed policies.

### Phase 5 — AWS deployment and observability
- [x] Deploy API through API Gateway and Lambda (deployment reported; see AWS deployment guide).
- [x] Configure table-scoped Lambda DynamoDB IAM permissions in the deployed template (live policy review still pending).
- [x] Configure the seven-day application log group (operational monitoring/alarms review pending).
- [x] Serve the built PWA through the same API Gateway/Lambda origin (reported deployment).
- [ ] Integrate frontend sign-in and token lifecycle with live Cognito.
- [x] Verify offline reload, interrupted delivery, replay, and coordinator review in local browser scenarios.
- [ ] Verify production environment variables and deployed frontend/backend CORS configuration.
- [ ] Verify process-restart durability using persistent storage.
- [ ] Review billing, credits and cleanup before and after testing.

### Phase 6 — Peer store-and-forward (planned; not implemented)
- [ ] Define a versioned, transport-neutral event envelope with origin event ID, device ID, timestamp, payload hash, message ID, hop/forwarding metadata, and integrity information.
- [ ] Implement a simulator for duplicate transfer, multi-hop forwarding, interrupted retry, integrity failure, acknowledgements, and eventual cloud sync.
- [ ] Evaluate a native Android transport on named target devices before making real-device claims. Ordinary browser/PWA support cannot be assumed: Web Bluetooth has limited browser availability, and WebRTC needs an out-of-band or local signaling channel.

### Phase 7 — Explainable priority and duplicate review (planned)
- [ ] Add transparent configurable rule-based scoring and coordinator-reviewed duplicate indicators. No weights are scientifically validated; humans decide.

### Phase 8 — Optional AI
Bedrock remains deferred until the core workflow works. If enabled, use it only for assistive extraction or structuring of synthetic report text, validate output, and require human review. Do not use AI to determine emergency severity, diagnose, allocate resources, or dispatch responders.

## 4. Team ownership

| Member | Primary ownership |
|---|---|
| Member 1 | Backend, AWS integration, deployment and security |
| Member 2 | React PWA, IndexedDB and sync user experience |
| Member 3 | Network resilience, reliability and security validation |
| Member 4 | Data model, matching, QA, documentation and submission |

## 5. Definition of done

A phase is complete only when:
1. The code is present in the shared branch after review/merge.
2. Tests or manual verification are run and recorded.
3. Known limitations are documented.
4. The next owner can reproduce the result from the README/runbook.
5. No secrets or real vulnerable-person data are committed.
