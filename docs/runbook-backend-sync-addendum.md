# WarmReach Runbook Addendum — Backend Event Sync

**Purpose:** Add the verified backend milestone to the existing `docs/runbook.md` without replacing the original AWS setup and cost-control instructions.

## 1. Current implementation

The local FastAPI prototype now supports:
- Single-event synchronisation at `POST /v1/sync/events`.
- Idempotent handling using client-generated event IDs.
- Canonical payload hashing and conflicting-payload rejection.
- Server-generated request IDs and receipt timestamps.
- Request versioning and optimistic concurrency checks.
- Status-transition validation.

The implementation is still in-memory. It is not a deployed AWS backend.

## 2. Start the backend

From the repository root, activate `.venv` and run:

```bash
uvicorn backend.app.main:app --reload
```

Open:

```text
http://127.0.0.1:8000/docs
```

## 3. Run the test suite

From the repository root:

```bash
python -m pytest -v backend/tests/
```

Latest verified result:

```text
9 passed
```

## 4. Sync behaviour to demonstrate

| Test | Expected result |
|---|---|
| Submit a new event | `201 Created`, `ACCEPTED` |
| Submit same event ID and same content again | `200 OK`, `ALREADY_PROCESSED` |
| Reuse event ID with changed payload | `409 Conflict` |
| Retrieve the request created by sync | Request exists |
| Submit status update with current version | Status changes and version increments |
| Submit stale version | `409 Conflict` |
| Submit invalid transition | `409 Conflict` |

## 5. Frontend integration rules

- Generate a UUID once per logical report.
- Persist the event ID and payload in IndexedDB before network submission.
- Retry using the exact same event ID and payload.
- Do not generate a new event ID merely because a request timed out.
- Store the request version returned by the backend.
- Include that version as `expected_version` when changing status.
- Handle `409` as a conflict requiring refresh/review, not as a generic success.

## 6. Before AWS deployment

Do not directly deploy the in-memory prototype as a production service. First:
1. Implement DynamoDB persistence.
2. Make event idempotency atomic with a conditional write or transaction.
3. Make version comparison and status update atomic.
4. Add authentication and coordinator/volunteer authorisation.
5. Configure least-privilege IAM.
6. Check account, region, credits, budgets and expected service costs.
7. Add CloudWatch logging without exposing sensitive report content.
