# WarmReach — Team Handoff

**Updated:** 20 December 2026 (restructured frontend, audited docs, verified local suites)

## 1. Current project state

WarmReach is a volunteer-assisted, offline-first cold-wave assistance coordination prototype.

The latest `main` integrates the merged sync and authentication milestones,
offline PWA, local persistence, resource suggestions, and AWS packaging work.
Run the [local demo](../README.md) and review the [acceptance evidence](INTEGRATION.md).
SQLite and local test identities are functional. DynamoDB/Moto and Lambda adapter
checks remain local simulations. The supplied deployment report records the `warmreach-demo` stack and synthetic Cognito/API/DynamoDB checks in `ap-south-1`; see [AWS deployment and verification](AWS_DEPLOYMENT_AND_VERIFICATION.md). Browser authentication, deployed offline sync, fulfilment workflow on AWS, and production readiness remain unverified.

## 2. Read first

1. `README.md`
2. `docs/PROJECT_DIRECTION.md`
3. `docs/API_CONTRACT_V2.md`
4. `docs/IMPLEMENTATION_PLAN_HYBRID.md`
5. `docs/SECURITY_PRIVACY_THREAT_MODEL.md`
6. `docs/decisions.md`
7. `backend/README.md`

## 3. Current backend contract

Protected routes require a bearer JWT. Local HS256 tokens use only the signed `role` claim; Cognito RS256 access tokens use only the signed `cognito:groups` list. Supported role names are `volunteer` and `coordinator`. Missing/invalid credentials return `401`; a valid identity without the required role returns `403`.

| Endpoint | Access |
|---|---|
| `GET /health` | Public |
| `GET /resources` | Public |
| `POST /assistance-requests` | Volunteer, Coordinator |
| `POST /v1/sync/events` | Volunteer, Coordinator |
| `GET /assistance-requests` | Coordinator |
| `GET /assistance-requests/{request_id}` | Coordinator |
| `PATCH /assistance-requests/{request_id}/status` | Coordinator |

See `README.md` for environment configuration examples. The API validates tokens but does not issue or refresh them.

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


### Fulfilment handoff

The local backend owns the fulfilment state machine, stock writes, atomic recovery (`POST /tasks/{task_id}/recovery`), and reconciliation (`POST /tasks/{task_id}/reconciliation`). Do not use generic status PATCH calls to skip assignment or verification. New offline reports include an explicit quantity for the selected category; legacy reports without quantities retain the one-unit default. Assignment must exactly meet requested quantities. The coordinator UI (`frontend/src/pages/CoordinatorPage.tsx`) displays the requested quantity, reserves that quantity from one selected stock item, and provides inline forms for recovery and reconciliation. It requires a verified volunteer token outside the loopback demo; the demo allows only its fixed synthetic volunteer subject. Inventory adjustments are signed deltas with reasons and cannot remove reserved stock. Peer-to-peer exchange is not implemented.

On 20 December 2026, all **117 Python tests**, the **TypeScript + Vite production build**, **4 Chrome E2E scenarios**, **GitHub Actions CI (`local-demo`)**, and **31/31 live AWS acceptance checks** (`warmreach-demo`, `ap-south-1`, tag `48965f60`) passed. The restructured frontend (`main` `5ae6fa3`) was redeployed in place to Lambda `warmreach-demo-Backend-mCMhvVgcZa9y` (version `1`, serving `index-C_oJRsmr.js` / `index-BOQIA4Yc.css`). The final 1080p demo video (`2m 50s`, selectable English CC) is available at [docs/WarmReach-final-demo.mp4](WarmReach-final-demo.mp4) with [subtitles](WarmReach-final-demo.srt) and [script](WarmReach-final-demo-script.md).
## 4. Integration handoff

- Member 1 — Review SAM permissions, identity provider, budget and live persistence.
- Member 2 — Rehearse offline capture in a disposable profile on a target device.
- Member 3 — Repeat browser, permissions and interruption tests on the deployed build.
- Member 4 — Review team credits, demo recording, judging access and submission checklist.

## 5. Verification

See [reproduction steps](../README.md) and [recorded results](member3-results.txt).
On 20 December 2026, the restructured branch passed **117 Python tests** (1 Starlette `TestClient` deprecation warning), the **TypeScript + Vite production build**, and **4 Chrome E2E scenarios** locally. Live AWS acceptance testing for recovery and reconciliation against `warmreach-demo` (`ap-south-1`, `UPDATE_COMPLETE`) remains pending. See [AWS deployment and verification](AWS_DEPLOYMENT_AND_VERIFICATION.md).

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
