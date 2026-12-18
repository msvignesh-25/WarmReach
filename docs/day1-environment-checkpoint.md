# WarmReach — Day 1 Environment and Backend Checkpoint

**Updated:** 17 December 2026

> **Historical snapshot:** This checkpoint records the environment and backend status on 17 December 2026. Authentication/RBAC and later test results were added after this checkpoint; see the current [README](../README.md), [team handoff](TEAM_HANDOFF.md), and [Member 1 progress](progress/member1.md).

## 1. Member 1 local environment

Reported environment:
- Windows 11.
- Git Bash / Git.
- Python 3.12.10.
- Docker Desktop and CLI available; Docker is not required to run the FastAPI prototype.
- Python virtual environment at repository root: `.venv`.
- FastAPI local server runs with Uvicorn.

Tool availability can change; each member should verify their own machine.

## 2. Backend setup

From repository root:

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r backend/requirements.txt
python -m pip install pytest httpx
```

PowerShell activation:

```powershell
.\.venv\Scripts\Activate.ps1
```

Run:

```bash
uvicorn backend.app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## 3. Backend milestone completed

The backend event-sync and status-versioning changes were reviewed and merged into `main`.

Implemented:
- `POST /v1/sync/events`.
- First event acceptance returns `201`.
- Identical retry returns `200`.
- Same event ID with changed payload returns `409`.
- Server-generated request ID and receipt timestamp.
- Payload SHA-256 hashing over canonical event content.
- Request `version` field.
- `expected_version` on status updates.
- Stale-version and invalid-transition rejection.
- No version increment for a no-op status update.

## 4. Test evidence

Run from repository root:

```bash
python -m pytest -v backend/tests/
```

Verified output:

```text
9 passed
```

The run emitted one Starlette deprecation warning related to the `httpx` test-client integration. The warning did not fail the suite.

Whitespace check:

```bash
git diff --check
```

Verified with no output before the changes were committed.

## 5. Current limitations

- Request and event stores are in-memory.
- Restarting the API clears records.
- No IndexedDB client outbox yet.
- No automatic reconnect worker yet.
- No authentication/role authorisation yet.
- No DynamoDB or AWS deployment yet.
- Version check is not an atomic database operation.

## 6. Next checkpoint

- [ ] Frontend confirms it will persist event IDs and payloads together.
- [ ] Frontend includes `expected_version` in status updates.
- [ ] Network tests cover timeout, retry, reconnect and duplicate acknowledgement.
- [ ] Backend persistence design uses DynamoDB conditional writes.
- [ ] Authentication and role checks are designed before public deployment.
