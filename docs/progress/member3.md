# Member 3 — Network resilience and security testing

## 2026-12-18 · Integration branch contribution

Verified the integrated suite with 73 Python tests and four browser scenarios. Anonymous, volunteer and coordinator checks passed. No live cloud tests were performed.

See [integrated evidence and next steps](../INTEGRATION.md).

## PR #5 integration and retest

- Integrated main at 0ac9800, keeping the authenticated versions of all four
  conflicting reliability files and the earlier Member 3 documentation.
- Updated backend/app/main.py, backend/tests/conftest.py and backend/tests/test_auth.py
  for provider-specific role selection and local audience checks.
- Updated tests/reliability/test_validation.py, docs/member3-reliability.md,
  docs/member3-results.txt and this log. No new endpoints or payload fields.
- Ran python -m pytest -v -s --strict-markers --runxfail backend/tests tests/reliability.
  All 65 passed. One HTTPX deprecation warning. The three previous failures now
  return 401. Volunteer denial preserved version 1 and coordinator review reached version 2.
- Still pending are browser testing with Member 2, live Cognito and deployment
  verification with Member 1, persistent storage and the shared payload size policy.

## 2026-12-18 · Historical results before authentication (PR #4)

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
