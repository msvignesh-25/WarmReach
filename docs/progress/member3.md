# Member 3 — Network resilience and security testing

## 2026-12-18

### Completed
- Added localhost disconnect and retry, intermittent delivery, delayed replay,
  stale updates, invalid inputs, log checks and anonymous access checks.
- Added test setup, measurements and browser scenarios in docs/member3-reliability.md.

- Verified reordered JSON keys, distinct IDs with identical reports and valid payload limits.

### Files changed
- tests/reliability/{conftest.py,test_delivery.py,test_recovery.py,test_validation.py,requirements.txt}
- docs/member3-reliability.md, docs/member3-results.txt and docs/progress/member3.md

### Verification
- From repository root, python -m pytest -q -s -rx backend/tests tests/reliability
  produced 30 passes and 3 expected failures against main at 13c5de49.
- 10/10 simulated queued events recovered or delivered. Three duplicate retries
  caused no additional reports. The final seven drained in 26.66 ms in one run.
- Recovered 24/24 reports across six simulated 503 outages. Median time for four
  sequential retries was 21.8 ms without added delay and 260.1 ms with 50 ms per send.
- Confirmed that a real loopback read timeout followed by retry leaves one record.
  Malformed JSON returned 422 without creating a report.
- With --runxfail -k unauthenticated, three checks failed. Anonymous submission,
  listing and status updates succeeded. Do not treat these as security passes.

### In progress and blockers
- Awaiting frontend, verified identity fixtures, request size policy and V2 decision.
- No browser, cloud, process restart or authenticated volunteer tests claimed.

### Handoff
- Member 1 should verify authentication and coordinator-only enforcement before deployment.
- Member 2 can use the offline reload and reconnection checklist in the test report.
- Member 4 can include the recorded local results and limitations in the QA matrix.
