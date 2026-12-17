# WarmReach — Revised Implementation Plan

## Phase 0 — Team alignment
- Read `PROJECT_DIRECTION.md` and this plan.
- Agree on `API_CONTRACT_V2.md`.
- Record the decision in `docs/decisions.md`.
- Bedrock is not on the critical path.

## Phase 1 — Local vertical slice
1. Keep existing FastAPI prototype running.
2. Add event ingestion with `event_id` idempotency.
3. Add durable IndexedDB local storage/outbox.
4. Add visible pending-sync queue and manual Sync now.
5. Complete one synthetic report from offline capture to backend acknowledgement.
6. Add coordinator view and status transition validation.

**Exit criterion:** a report created offline appears exactly once in the backend after reconnection.

## Phase 2 — Reliability
- Retry after simulated timeout.
- Submit same event ID repeatedly.
- Same ID with altered payload must conflict.
- Test invalid/oversized payload.
- Test stale status/version conflict.
- Exercise offline → online → offline.
- Measure sync success ratio and queue drain time under repeatable conditions.

## Phase 3 — Security
- Define volunteer/coordinator roles.
- Add deployed-demo authentication.
- Enforce server-side authorisation.
- Test unauthenticated and wrong-role requests.
- Threat-model lost device, token theft, replay, malicious payload and unauthorised updates.
- Avoid sensitive report content in logs.

## Phase 4 — AWS deployment
Target: API Gateway, Lambda, DynamoDB, Cognito if feasible, CloudWatch and least-privilege IAM. Deploy the smallest working slice first. Verify region, billing, credits and budget alerts before creating resources. A budget alert is not a hard spending cap.

## Phase 5 — CI/CD and observability
- GitHub Actions tests on pull requests.
- Prefer AWS OIDC federation for deployment; do not store long-lived AWS keys.
- CloudWatch visibility for accepted, duplicate, rejected and failed sync events.
- Check logs/build artifacts for secrets.

## Phase 6 — Optional Bedrock
Only after core acceptance criteria pass. Verify model availability, permissions, region and cost. Use synthetic notes only; produce schema-validated category/field suggestions for human review. If uncertain, omit it.

## Workstream ownership
| Member | Primary ownership |
|---|---|
| 1 | Backend, AWS integration, idempotency, IAM/CloudWatch/security integration |
| 2 | React PWA, IndexedDB outbox, offline capture, sync UI, coordinator UI |
| 3 | Reliability/security test support; optional Bedrock only after core |
| 4 | Data model, matching, synthetic fixtures, QA, documentation and test matrix |

Redistribute only by team agreement; record changes in decisions and progress logs.

## PR discipline
Separate feature branches; pull latest main; no secrets or real personal data; API/data changes need team review. PRs state purpose, files changed, tests, limitations and evidence.

## Demo definition of done
Offline capture; reconnect/sync; duplicate prevention; volunteer denied coordinator-only action; failed sync remains queued and retries; real AWS use shown; CloudWatch and GitHub Actions evidence; limitations and synthetic data disclosed.
