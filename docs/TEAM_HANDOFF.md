# WarmReach — Team Handoff

**Updated:** 18 December 2026 (latest main integration)

## 1. Current project state

WarmReach is a volunteer-assisted, offline-first cold-wave assistance coordination prototype.

The latest `main` integrates the merged sync and authentication milestones,
offline PWA, local persistence, resource suggestions, and AWS packaging work.
Run the [local demo](../README.md) and review the [acceptance evidence](INTEGRATION.md).
SQLite and local test identities are functional. DynamoDB/Moto and Lambda adapter
checks remain local simulations. A supplied deployment report records the `warmreach-demo` stack and synthetic Cognito/API/DynamoDB checks in `ap-south-1`; see [AWS deployment and verification](AWS_DEPLOYMENT_AND_VERIFICATION.md). Browser authentication, deployed offline sync, and production readiness remain unverified.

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

## 4. Integration handoff

- Member 1 — Review SAM permissions, identity provider, budget and live persistence.
- Member 2 — Rehearse offline capture in a disposable profile on a target device.
- Member 3 — Repeat browser, permissions and interruption tests on the deployed build.
- Member 4 — Review team credits, demo recording, judging access and submission checklist.

## 5. Verification

See [reproduction steps](../README.md) and [recorded results](member3-results.txt).
On 19 December 2026, revision 6bfac5f passed 74 Python tests and four Chrome scenarios locally. One Starlette TestClient deprecation warning remains. [GitHub Actions](https://github.com/msvignesh-25/WarmReach/actions/runs/50336012245) also passed. A supplied report records live demo-stack checks; browser authentication, deployed offline sync, and production checks remain pending. See [AWS deployment and verification](AWS_DEPLOYMENT_AND_VERIFICATION.md). [Current output](verification-6bfac5f.txt).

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
