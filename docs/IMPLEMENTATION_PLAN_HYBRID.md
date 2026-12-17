# WarmReach — Hybrid Offline-First Implementation Plan

**Status:** Active implementation plan. Progress below reflects the backend prototype milestone verified on 17 December 2026.

## 1. Objective

Build a volunteer-assisted coordination workflow that remains usable during intermittent connectivity. A volunteer records an assistance report on behalf of a person who may not have a phone or network access. The client stores the event locally and synchronises it when connectivity returns. Coordinators review and update request status.

The system is a coordination prototype, not an emergency response service.

## 2. Architecture direction

```text
Field volunteer
      |
      v
React PWA (planned)
      |
      +-- IndexedDB outbox (planned)
      |
      +-- connectivity-aware retry (planned)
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
      |
      v
In-memory stores (current)
      |
      v
DynamoDB persistence (planned)
```

Target cloud architecture:
- API Gateway for HTTPS API exposure.
- Lambda for backend execution.
- DynamoDB for durable request/event storage.
- Cognito or another agreed identity provider for authentication.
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
- [x] Nine automated tests passing.

Acceptance evidence:
- First sync event returns `201`.
- Identical retry returns `200`.
- Same ID with changed content returns `409`.
- Valid status update increments version.
- Stale version and invalid transition return `409`.
- Missing expected version returns `422`.
- Combined test suite reports `9 passed`.

### Phase 2 — Client offline queue
- [ ] Generate event UUID once per logical report.
- [ ] Persist event and ID in IndexedDB before network submission.
- [ ] Display pending/syncing/synced/failed state.
- [ ] Retry with the same event ID after timeout or reconnect.
- [ ] Avoid losing queued events on refresh or tab closure.
- [ ] Add tests for retry and local persistence behaviour.

### Phase 3 — Persistent backend
- [ ] Define DynamoDB request and event-idempotency records.
- [ ] Persist event hash, request ID, receipt timestamp and result.
- [ ] Use conditional writes/transactions to prevent duplicate event creation.
- [ ] Use conditional version update for status transitions.
- [ ] Add integration tests against a test table or controlled local environment.

### Phase 4 — Identity and security
- [ ] Authenticate volunteer event submission.
- [ ] Restrict request listing and status changes to coordinator role.
- [ ] Derive role from verified identity claims.
- [ ] Add audit events for status changes.
- [ ] Add payload limits, rate limiting and safe error handling.

### Phase 5 — AWS deployment and observability
- [ ] Deploy API through API Gateway and Lambda.
- [ ] Configure least-privilege IAM.
- [ ] Configure CloudWatch logs/metrics.
- [ ] Deploy frontend.
- [ ] Verify end-to-end sync with a disconnected/reconnected client.
- [ ] Review billing, credits and cleanup before and after testing.

### Phase 6 — Optional AI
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
