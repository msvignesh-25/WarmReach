# WarmReach · local acceptance and handoff

## Working architecture

The volunteer saves a synthetic report in IndexedDB before the first POST.
The PWA stores a UUID, time, payload, state and retry information. A service worker
caches only the built shell. A successful acknowledgement must match the event,
status, result, timestamp and version before the device marks it synced.
Transient failures retry with exponential delays capped at 60 seconds while the
volunteer page is open. Switch back to Volunteer to resume. A 401, 403, 409 or 422
stops automatic retries. Reauthenticate or reconcile with a coordinator before
using Sync now. Clearing synced rows leaves pending reports intact.

The local launcher mounts FastAPI at /api and serves the production build on
127.0.0.1. Its role buttons deliberately provide synthetic identities to anyone
using this machine. Never expose the launcher on a shared network. Tokens live
in memory for up to 30 minutes. Reload to refresh the local session. Use one
disposable browser profile per exercise. IndexedDB survives sign-out and is
neither encrypted by the app nor isolated by user.

SQLite commits each report and receipt together. The optional DynamoDB adapter
uses a conditional transaction with the same semantics. Keys are report:{id},
event:{uuid} and audit:{id}:{version}. Each receipt stores the original request ID,
version, UTC timestamp and canonical hash. The event ID is global to the demo.
An accepted receipt replay yields 200 and its original request ID. An altered
payload yields 409. Status updates condition on the last observed version and
write the audit entry in the same transaction. The coordinator refreshes after
a conflict. Listing scans the demo dataset. Larger deployments need pagination
and a query-oriented index. A missing storage setting selects transient memory.

## Request fulfilment and resource matching

Coordinators can register synthetic resource points and inventory, review requests, reserve stock, and assign a volunteer by verified subject. Volunteers see only assigned tasks, then accept or decline, record collection, and report delivery. A coordinator verifies delivery before the request advances to `ASSISTED` and can be closed. Unassigned requests can be cancelled with a reason. Two exception-handling endpoints keep inventory consistent: `POST /tasks/{task_id}/recovery` releases reserved stock for uncollected (`OFFERED`/`ACCEPTED`) assignments, and `POST /tasks/{task_id}/reconciliation` reconciles collected or rejected-delivery tasks with explicit returned and lost quantities (returning the request to `REVIEWED` in both cases). Stock reservations, task/request updates, recovery, and reconciliation all use conditional transactions to prevent overselling.

New reports capture an explicit quantity for the selected category. Older queued reports remain compatible and are interpreted as one unit per requested category. Coordinators must allocate every requested category at its exact quantity; partial fulfilment is rejected. A collection point can contribute to one assignment. Suggestions remain advisory; no diagnosis or automatic dispatch occurs.

## QA evidence and demo script

The [Python evidence](member3-results.txt) includes 73 passing tests on Windows
with Python 3.12. The [browser scenarios](../frontend/e2e) passed in Chrome
against a fresh SQLite database. Chrome ran the volunteer view at 375 × 800
and the coordinator view at 1280 × 900. The dynamic tests use disposable
storage. No deployed account or real contact information is needed.

[Watch the local recording](WarmReach-demo.mp4). The 50-second clip covers
offline reload, interrupted delivery, duplicate recovery and coordinator review.
Use the separate test output for role-denial evidence.

1. Open the local demo. Wait for Offline shell ready. Explain why a volunteer
   records a need on behalf of a person without connectivity.
2. Use browser offline mode, submit the first example, show PENDING_SYNC and
   reload. Verify the original row remains. Reconnect and show SYNCED.
3. Use the browser suite to reproduce the dropped acknowledgement. The first
   POST succeeds, the response is lost and Sync now replays the same event.
   Verify one duplicate acknowledgement. A separate test rejects a mismatched
   receipt and inspects the shell cache for private routes.
4. Open Coordinator. Show demo stock and review the request. Advance to
   ASSIGNED, ASSISTED and CLOSED. The stale-write scenario verifies that
   refreshing after 409 preserves a competing update.
5. Show anonymous 401, volunteer 403 and coordinator 200 results from the
   Python evidence. The local demo uses test identities and simulated stock.
   A separate deployment report records live API/Cognito/DynamoDB checks; broader deployed browser, offline-sync and operational checks remain unverified. See the AWS deployment guide.

## Release and submission checklist

- [x] Run the production build, backend and offline browser tests.
- [x] Prepare the demo script, synthetic fixtures and local recording.
- [ ] Review the integration PR and CI results. Confirm final team credits and API scope.
- [ ] Verify AWS account, region, billing, budget alerts and IAM before allocating resources.
- [ ] Verify live identity, persistence, metrics, hosting and cleanup if deploying.
- [ ] Confirm event rules, deadline, required AWS proof and repository visibility.
- [ ] Obtain team approval for the recording and any public links. Check playback signed out.
- [ ] Complete the official form with verified team details and retain the confirmation.

Suggested project summary for the form

WarmReach lets volunteers record cold-wave assistance needs during connectivity
loss. A local outbox retries safely when the network returns. Coordinators
review synthetic resource suggestions and update follow-up status. Version
checks prevent stale changes, and a stable event ID prevents duplicate reports
after interrupted delivery. Local tests cover network failures and role
boundaries. This prototype uses fictional data and provides no emergency service.

## Latest local verification

On 20 December 2026, after the frontend restructuring (`frontend/src/pages/`, `frontend/src/components/`, `frontend/src/services/`, `frontend/src/types/`, `frontend/src/utils/`):

- **Backend and reliability tests:** `117 passed, 1 warning in 8.20s` (`.venv\Scripts\python -m pytest -q --runxfail backend/tests tests/reliability`). The single warning is the existing Starlette `TestClient` deprecation notice.
- **Frontend build:** `tsc --noEmit && vite build` passed (`dist/assets/index-C_oJRsmr.js` 254.78 kB, `dist/assets/index-BOQIA4Yc.css` 6.39 kB).
- **Playwright Chrome E2E tests:** `4 passed (3.5s)` (`NO_PROXY=127.0.0.1,localhost CHROME_BIN=... python run_browser_tests.py`).

All four browser scenarios passed against disposable SQLite storage on port 8766. Live AWS acceptance tests for recovery and reconciliation against the updated `warmreach-demo` stack remain pending.

## Hosted verification

[GitHub Actions run 50322355731](https://github.com/msvignesh-25/WarmReach/actions/runs/50322355731)
passed on Ubuntu for implementation commit bbe0218, including Python tests,
a clean npm install, the production build and Chromium browser scenarios.
This run used a disposable local API on the runner. No AWS account was involved.
