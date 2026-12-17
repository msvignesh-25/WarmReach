# WarmReach — Team Handoff

**Updated:** 17 December 2026

## 1. Current project state

WarmReach is a volunteer-assisted, offline-first cold-wave assistance coordination prototype.

The backend feature branch `feat/member1-event-sync` was reviewed and merged into `main`. The merged backend milestone includes:
- `POST /v1/sync/events`.
- Event ID idempotency.
- Canonical payload hashing and conflicting-payload rejection.
- Server-generated request IDs and receipt timestamps.
- Request versioning.
- Optimistic concurrency checks using `expected_version`.
- Status-transition validation.
- Nine automated tests passing.

The backend remains a local FastAPI prototype with in-memory storage. It is not yet deployed to AWS and does not yet include authentication or durable storage.

## 2. Read first

1. `README.md`
2. `docs/PROJECT_DIRECTION.md`
3. `docs/API_CONTRACT_V2.md`
4. `docs/IMPLEMENTATION_PLAN_HYBRID.md`
5. `docs/SECURITY_PRIVACY_THREAT_MODEL.md`
6. `docs/decisions.md`
7. `backend/README.md`

## 3. Current backend contract

### Event sync
`POST /v1/sync/events`

- New event: `201 Created`.
- Identical retry: `200 OK`, `ALREADY_PROCESSED`.
- Same event ID with different content: `409 Conflict`.

The frontend must generate an event ID once, persist it with the event, and reuse it on every retry. Do not generate a new ID after a timeout.

### Status update
`PATCH /assistance-requests/{request_id}/status`

Example body:

```json
{
  "status": "REVIEWED",
  "expected_version": 1
}
```

A successful transition increments the version. A stale version returns `409`. The frontend must send the latest version it read.

### Important path distinction
The current prototype uses unversioned `/assistance-requests...` paths for request retrieval and status operations. The `/v1/assistance-requests...` paths in future API discussions are not yet implemented.

## 4. Next work by owner

### Member 1 — Backend / AWS
- Review the merged implementation on `main`.
- Add persistent storage design and DynamoDB conditional writes.
- Plan authentication and server-side role checks.
- Prepare API Gateway/Lambda deployment only after cost and IAM checks.
- Keep the API contract aligned with frontend changes.

### Member 2 — Frontend / offline workflow
- Implement IndexedDB outbox.
- Persist event and UUID before network submission.
- Implement `PENDING_SYNC`, `SYNCING`, `SYNCED`, `SYNC_FAILED`.
- Retry with the same event ID.
- Include `expected_version` in status updates.
- Handle `409` stale-version responses.

### Member 3 — Network resilience / security validation
- Test request submission under disconnected, high-latency and interrupted network conditions.
- Verify retry behaviour and duplicate suppression.
- Test reconnect and delayed sync.
- Review error handling and data exposure.
- Do not treat local in-memory storage as durable.

### Member 4 — Data / QA / documentation
- Align data model with the API contract.
- Maintain synthetic demo records.
- Add integration and workflow tests.
- Verify resource data is clearly labelled as demo data.
- Maintain demo script and submission evidence.

## 5. Local backend verification

From repository root:

```bash
python -m pytest -v backend/tests/
```

Latest verified result: `9 passed`.

Run the local API:

```bash
uvicorn backend.app.main:app --reload
```

Swagger UI: `http://127.0.0.1:8000/docs`

## 6. Git collaboration

Use feature branches and pull requests. Before starting:

```bash
git status
git switch main
git pull origin main
git switch -c feat/your-short-task
```

Do not switch branches with uncommitted work. Do not commit `.venv`, caches, credentials, `.env` files or sensitive data.

## 7. Non-negotiable safety rules

- Synthetic/coarse demo data only.
- No invented real shelter capacity or partnerships.
- No personal details of vulnerable people in public views.
- Human review before action.
- No AI diagnosis, emergency prioritisation, autonomous allocation or dispatch.
- No AWS secrets in source code, frontend bundles, GitHub issues or chat.
