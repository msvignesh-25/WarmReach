# WarmReach — Security, Privacy and Threat Model

## Demo data policy
Synthetic data only. No real names, phone numbers, exact addresses, identity documents, medical details or identifiable vulnerable-person records. Use random UUIDs, synthetic descriptions and fictional coarse areas such as `DEMO_AREA_01`.

## Threats and controls
| Threat | Example | Control/test |
|---|---|---|
| Duplicate/replayed event | Client retries after timeout | Stable event ID and idempotency record |
| Payload tampering | Same ID with changed content | Store payload hash; reject mismatch |
| Unauthorised coordinator action | Volunteer calls PATCH directly | Server-side role check; expect 403 |
| Unauthenticated API use | No valid token | Authentication; expect 401 |
| Malicious/oversized payload | Unexpected or huge body | Schema validation and size limits |
| Lost field device | Queued reports remain locally | Minimise local data; document device risk |
| Stale offline update | Old state overwrites newer coordinator update | Version check; return 409 |
| Secret exposure | AWS key committed | No keys in repo; OIDC where feasible; rotate exposed keys |
| Sensitive logging | Full report body in CloudWatch | Structured metadata only; redact payload |
| Resource misinformation | Demo stock appears real | Persistent `DEMO DATA` label |

## Security acceptance tests
1. Unauthenticated request rejected.
2. Volunteer cannot perform coordinator-only operation.
3. Coordinator can perform permitted transition.
4. Invalid transition rejected.
5. Repeated event ID creates no second record.
6. Same ID with different payload rejected.
7. Invalid/oversized payload rejected.
8. Logs contain no secrets or unnecessary personal report text.

## Privacy and safety
Data minimisation, fictional coarse locations, restricted coordinator views and documented demo-data cleanup. Never place secrets or real personal data in GitHub issues, PRs, commits, fixtures or screenshots.

WarmReach is not an emergency service. It does not assess clinical condition, determine emergency severity, dispatch responders or guarantee resource availability.
