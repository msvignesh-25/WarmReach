# Member 3 reliability and security checks

## Scope and setup

Tests use synthetic DEMO DATA and the FastAPI routes already present in main at
13c5de49. No shared interface changes. V2 approval is unconfirmed. The sync route
exists at /v1/sync/events. Listing and status updates still use /assistance-requests
without a version prefix. Keep the prototype local until access controls are verified.

Run from the repository root in PowerShell with Python 3.12. The first two commands
create a local environment and install the backend and test dependencies. The third
runs the baseline and Member 3 tests. The last exposes missing authentication as
ordinary failures and should exit nonzero on this snapshot.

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
Uvicorn 0.58.0. The existing 9 tests and 13 new tests passed. Three new security
checks failed as expected. Starlette warned about deprecated HTTPX TestClient support.

| Scenario | Method | Observed result |
| --- | --- | --- |
| Lost acknowledgement | Hold the HTTP body after acceptance, close the TCP client, resend identical bytes on a second connection | Same request ID and timestamp, duplicate acknowledged with 200, one stored report |
| Offline and intermittent delivery | Queue 10 synthetic events in the test, suppress five sends and discard three successful responses across multiple interruptions | 10/10 unique reports acknowledged, 8 failed attempts affecting 4 events, all 4 recovered, 3 duplicates recognised |
| Delayed arrival | Deliver oldest timestamp last and time the last seven events after reconnection | Seven acknowledged in 27.44 ms in one in-process run |
| Late replay and conflict | Review a report, retry five times, change the submitted items, then submit a stale update | Both conflicts returned 409. Reviewed record stayed at version 2 |
| Invalid data | Invalid UUID, type, schema, timestamp, category, description lengths and item counts | All nine returned 422 with no stored report. Corrected submissions succeeded |
| Log minimisation | Capture local Python logs at INFO and above during acceptance, replay and rejection | Synthetic description absent from captured logs |

The success ratio counts unique acknowledged events divided by unique queued events.
Drain time covers the final seven sends through the last acknowledgement. It excludes
offline time. The queue is a test fixture. This measurement cannot establish browser
persistence, real network throughput, concurrent safety or durability after a restart.

## Security findings for Member 1

Strict run with --runxfail produced three failures. No credentials were sent.

| Operation | Required for deployed demo | Local result |
| --- | --- | --- |
| POST /v1/sync/events | 401 without credentials | 201 |
| GET /assistance-requests | 401 without credentials | 200 |
| PATCH /assistance-requests/{id}/status | 401 without credentials | 200 |

These are open release checks. Only anonymous success triggers the known-failure
marker. Unexpected errors fail normally. A passing check also flags the marker for
removal. When verified identities are available, update the positive fixtures to use
test identities. Check that a volunteer receives 403 on listing and status changes,
that the record remains unchanged, and that a coordinator can review it. Confirm
that client-supplied role fields cannot grant privileges. Agree the total request
size limit before adding a boundary test. Field limits alone do not prove a body cap.

## Browser handoff for Member 2 · pending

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

Also pending are process-restart durability, authenticated role boundaries and
deployed log checks. The snapshot contains no frontend or verified identity setup.
