# Member 1 — Backend / AWS / Integration Progress

## 2026-12-18 · Integration branch contribution

Added SQLite and DynamoDB transactions, versioned audit records, a loopback demo, Lambda adapter and SAM template. Verified the API adapter and simulated DynamoDB. Live AWS, costs and IAM remain pending.

The backend also verifies local HS256 JWTs or Cognito-compatible RS256 access
tokens through JWKS, applies volunteer/coordinator permissions, and rejects
invalid authentication configuration at startup. Test evidence and its revision
scope are summarized in the [team handoff](../TEAM_HANDOFF.md). No live Cognito,
AWS deployment, or production security audit has been verified.

See [integrated evidence and next steps](../INTEGRATION.md).

## 17 December 2026 — Backend event sync and status versioning

### Completed
- Implemented `POST /v1/sync/events`.
- Added client event ID handling and server-generated request IDs.
- Added canonical payload hashing using SHA-256.
- Added idempotent duplicate handling.
- Added conflicting event ID/payload detection.
- Added `version` to assistance request records.
- Added `expected_version` to status update requests.
- Added stale-version rejection.
- Added status transition validation.
- Added automated tests for sync and versioning.
- Created feature branch `feat/member1-event-sync`.
- Opened a pull request, reviewed and verified it, then merged it into `main`.

### Verification
Executed from repository root:

```bash
python -m pytest -v backend/tests/
```

Result:

```text
9 passed, 1 warning
```

The warning was a Starlette deprecation warning concerning the `httpx` integration in `starlette.testclient`. It did not cause test failures.

Also ran:

```bash
git diff --check
```

No whitespace errors were reported before commit.

### Verified test coverage
`test_sync.py`:
- New event returns `201`.
- Identical retry returns `200` without creating a duplicate.
- Same event ID with changed payload returns `409`.
- Synced request is retrievable.

`test_status_versioning.py`:
- Successful status update increments version.
- Stale version returns `409`.
- Invalid transition returns `409`.
- Same status does not increment version.
- Missing `expected_version` returns `422`.

### Limitations at the 17 December 2026 milestone (historical)
- `requests_store` and `events_store` are in-memory dictionaries.
- Data is lost when the backend process restarts.
- In-memory version checks are not atomic across multiple workers.
- Authentication and role-based authorisation are not implemented.
- DynamoDB persistence and AWS deployment are not yet implemented.

### Next tasks at that milestone
- Coordinate frontend use of stable event IDs and `expected_version`.
- Design DynamoDB event/request records and conditional writes.
- Add authentication and server-side role checks.
- Prepare AWS deployment after cost and IAM review.
- Add integration tests for persistence and offline retry behaviour.
