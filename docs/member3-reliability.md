# Member 3 reliability and security checks

## Scope and setup

Tests use synthetic DEMO DATA and the FastAPI routes on the integration branch based on main at 8b0fe95. The sync route
exists at /v1/sync/events. Listing and status updates still use /assistance-requests
without a version prefix. All accounts and signing keys in these tests are synthetic.

Run from the repository root in PowerShell with Python 3.12. The first two commands
create a local environment and install the backend and test dependencies. The third
runs all tests. The fourth checks the three anonymous operations and should pass.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r tests/reliability/requirements.txt
.\.venv\Scripts\python.exe -m pytest -q -s -rx backend/tests tests/reliability
.\.venv\Scripts\python.exe -m pytest -q --runxfail --tb=short tests/reliability -k unauthenticated
```

The TCP test binds an ephemeral IPv4 loopback port and shuts down its own server.
Other tests run in process. Each test replaces the in-memory stores for its duration.
No external accounts, cloud services or real reports are needed.

## Recorded local run · 18 December 2026

Windows, Python 3.12.14, FastAPI 0.168.3, pytest 9.2.0, HTTPX 0.29.0 and
Uvicorn 0.58.0. All 73 tests passed without expected failures. Starlette issued one HTTPX TestClient deprecation warning.

| Scenario | Method | Observed result |
| --- | --- | --- |
| Lost acknowledgement | Hold the HTTP body after acceptance, close the TCP client, resend identical bytes on a second connection | Same request ID and timestamp, duplicate acknowledged with 200, one stored report |
| Offline and intermittent delivery | Queue 10 synthetic events in the test, suppress five sends and discard three successful responses across multiple interruptions | 10/10 unique reports acknowledged, 8 failed attempts affecting 4 events, all 4 recovered, 3 duplicates recognised |
| Delayed arrival | Deliver oldest timestamp last and time the last seven events after reconnection | Seven acknowledged in 36.79 ms in one in-process run |
| Read timeout | Hold the response body beyond the 150 ms socket read deadline, then retry the same bytes | 201 followed by 200 with the original acknowledgement identifiers and only one record |
| Retry identity | Reverse JSON field order and replay two identical reports with distinct event IDs | Reordered keys yielded 200. Both independent reports retained their own request IDs |
| Valid boundaries | Sync and read back 10 characters with one item and 1,000 characters with ten items | Both payloads preserved exactly |
| Malformed JSON | Send an incomplete document | 422 and no stored report |
| Late replay and conflict | Review a report, retry five times, change the submitted items, then submit a stale update | Both conflicts returned 409. Reviewed record stayed at version 2 |
| Invalid data | Invalid UUID, type, schema, timestamp, category, description lengths and item counts | All nine returned 422 with no stored report. Corrected submissions succeeded |
| Log minimisation | Capture local Python logs at INFO and above during acceptance, replay and rejection | Synthetic description absent from captured logs |

The success ratio counts unique acknowledged events divided by unique queued events.
Drain time covers the final seven sends through the last acknowledgement. It excludes
offline time. The queue is a test fixture. This measurement cannot establish browser
persistence, real network throughput, concurrent safety or durability after a restart.

### Repeatable outage experiment

See the [recorded test output](member3-results.txt). From the repository root run
`python -m pytest -q -s tests/reliability/test_recovery.py` to repeat both profiles.
Each profile runs three cycles of four new events. A test wrapper returns 503 for
every initial send. The test verifies no server-side writes, reopens the four
temporary JSON files and retries sequentially after service returns. It removes
each file only after a matching 201 acknowledgement. The clock starts on recovery
and includes file I/O through removal of the last acknowledged event.

| Added delay per retry | Failed sends | Unique reports recovered | Drain times for four reports (ms) | Median (ms) |
| --- | ---: | ---: | --- | ---: |
| 0 ms | 12 | 12/12 | 26.9, 24.8, 27.6 | 26.9 |
| 50 ms | 12 | 12/12 | 264.9, 251.9, 264.0 | 264.0 |

Both profiles recovered 100% of the queued events. The added delay applies
inside the test wrapper. These timings measure local sequential retries only.
No PWA retry policy, browser storage or AWS service participated.

## Authentication retest on PR #5

| Operation | Anonymous | Volunteer | Coordinator |
| --- | --- | --- | --- |
| POST /v1/sync/events | 401 | 201 | 201 |
| GET /assistance-requests | 401 | 403 | 200 |
| PATCH /assistance-requests/{id}/status | 401 | 403 | 200 |

All three former anonymous failures now return a Bearer challenge. A denied volunteer
update preserved PENDING_REVIEW at version 1. An authorised coordinator review
advanced the report to REVIEWED at version 2.

Local tokens require the configured audience and use only the signed role.
Cognito access tokens require the configured client ID and take permissions only
from Cognito groups. Tests use temporary RSA keys and a simulated JWKS lookup.
They cover conflicting role sources, invalid signatures, expiry and incorrect issuers.
Live Cognito integration remains pending. The 64 KiB body cap and validation redaction passed local checks.

## Browser rehearsal for Member 2

Use a disposable local demo profile and synthetic records only. Record build ID,
browser, event counts, HTTP codes and elapsed times. Omit tokens and report text.

1. Load the app once online. Switch DevTools Network to Offline. Create two
   reports in different fictional demo areas. Confirm PENDING_SYNC and reload
   offline. Verify both rows and their original event IDs survive in IndexedDB.
2. Restore connectivity. Observe automatic sync and repeat with Sync now.
   Verify SYNCING then SYNCED and one stored report per ID. Measure from
   reconnection to the last acknowledgement using the same clock.
3. Interrupt a throttled sync. Confirm failed rows remain available, retries
   back off and use the original ID, and reconnecting drains the queue.
   Repeat three cycles, including an app restart. Record failures and recovery.
4. Review one report in the coordinator view before a stale offline update
   arrives. Confirm the conflict is visible and the newer state survives.
5. Clear only the disposable demo profile. Report observed results separately
   from the automated local measurements.

Four Chrome cases passed locally. See [integration evidence](INTEGRATION.md). Live cloud behaviour remains unverified.

## Member 3 demo cues

- **1:50–2:10** From the repo root run
  `python -m pytest -q -s tests/reliability/test_delivery.py`. Show the timeout,
  duplicate acknowledgement and single stored report. Then point to the stale
  update returning 409 with the reviewed record still at version 2.
- **2:10–2:30** Run
  `python -m pytest -q -s tests/reliability/test_validation.py -k "unauthenticated or volunteer or coordinator"`.
  Show the three 401 responses, denied volunteer update (403, version 1)
  and successful coordinator review (200, version 2). State that the test uses
  locally signed identities. Keep credentials off screen.
