# Member 3 — Network resilience and security testing

## 2026-12-18

### Completed
- Added localhost disconnect and retry, intermittent delivery, delayed replay,
  stale updates, invalid inputs, log checks and anonymous access checks.
- Added test setup, measurements and browser scenarios in docs/member3-reliability.md.

### Files changed
- tests/reliability/{conftest.py,test_delivery.py,test_validation.py,requirements.txt}
- docs/member3-reliability.md and docs/progress/member3.md

### Verification
- From repository root, python -m pytest -q -s -rx backend/tests tests/reliability
  produced 22 passes and 3 expected failures on the 13c5de49 snapshot.
- 10/10 simulated queued events recovered or delivered. Three duplicate retries
  caused no additional reports. The final seven drained in 27.44 ms in one run.
- With --runxfail -k unauthenticated, three checks failed. Anonymous submission,
  listing and status updates succeeded. Do not treat these as security passes.

### In progress and blockers
- Awaiting frontend, verified identity fixtures, request size policy and V2 decision.
- No browser, cloud, process restart or authenticated volunteer tests claimed.

### Handoff
- Member 1 should verify authentication and coordinator-only enforcement before deployment.
- Member 2 can use the offline reload and reconnection checklist in the test report.
- Member 4 can include the recorded local results and limitations in the QA matrix.
