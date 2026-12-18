# WarmReach — Hybrid Offline-First Implementation Plan

**Status:** Active plan reflecting the implementation merged into `main` through 18 December 2026. Live AWS deployment and production verification remain pending.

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
DynamoDB adapter (simulated tests)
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
- [x] Backend authentication, sync, recovery, validation, persistence, and gateway tests are present.

Acceptance evidence:
- First sync event returns `201`.
- Identical retry returns `200`.
- Same ID with changed content returns `409`.
- Valid status update increments version.
- Stale version and invalid transition return `409`.
- Missing expected version returns `422`.
- Initial backend suite reported `9 passed`. See INTEGRATION.md for the current suite.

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
- [ ] Deploy API through API Gateway and Lambda.
- [ ] Configure least-privilege IAM.
- [ ] Configure CloudWatch logs/metrics.
- [ ] Deploy frontend.
- [ ] Integrate frontend sign-in and token lifecycle with live Cognito.
- [x] Verify offline reload, interrupted delivery, replay, and coordinator review in local browser scenarios.
- [ ] Verify production environment variables and deployed frontend/backend CORS configuration.
- [ ] Verify process-restart durability using persistent storage.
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
