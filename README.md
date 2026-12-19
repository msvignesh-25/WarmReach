# WarmReach

**Community-powered cold-wave assistance and resource coordination**

WarmReach is a volunteer-assisted, offline-first coordination prototype for cold-wave assistance. A field volunteer records an assistance report on behalf of someone who may not have a phone or reliable connectivity. The report can be retained on the volunteer's device and synchronised when connectivity returns. Coordinators review requests and track follow-up.

The engineering focus is reliable offline-to-cloud synchronisation, network resilience, and secure backend coordination.

[Watch the 50-second captioned walkthrough](docs/WarmReach-demo.mp4)

## Run the integrated demo

Use Python 3.12 and Node.js 24 with npm. From the repository root create a
virtual environment with `python -m venv .venv`. Activate it with
`.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on Linux.

```sh
python -m pip install -r tests/reliability/requirements.txt
cd frontend
npm ci
npm run build
cd ..
python -m backend.demo
```

Open http://127.0.0.1:8765 and wait for **Offline shell ready**. Only use
fictional demo data. The loopback launcher offers both demo roles and keeps
records in warmreach-demo.sqlite3. It is unsuitable for hosting. The backend
uses signed JWTs, conditional writes and a versioned status audit. A supplied report records a demo deployment in ap-south-1; see the [AWS deployment and verification guide](docs/AWS_DEPLOYMENT_AND_VERIFICATION.md). This is not a production-readiness claim.

## Verification

With the same environment and built frontend, run from the repo root:

```sh
python -m pytest -q --runxfail backend/tests tests/reliability
cd frontend
npx playwright install chromium
npm test
```

On 19 December 2026, revision 6bfac5f passed 74 Python tests and four Chrome scenarios locally. One Starlette TestClient deprecation warning remains. [GitHub Actions](https://github.com/msvignesh-25/WarmReach/actions/runs/50336012245) also passed. A supplied report records live demo-stack and synthetic API checks. Browser authentication, deployed offline sync, and production hardening remain unverified; see the [AWS deployment and verification guide](docs/AWS_DEPLOYMENT_AND_VERIFICATION.md).

See the [test output](docs/verification-6bfac5f.txt). The browser runner uses port 8766 and disposable storage. Set CHROME_BIN to use an installed Chrome executable.

[Architecture, matching, QA and demo guide](docs/INTEGRATION.md) ·
[Recorded results](docs/member3-results.txt) · [AWS release notes](infrastructure/README.md) · [AWS deployment and verification guide](docs/AWS_DEPLOYMENT_AND_VERIFICATION.md)

## Workflow

1. A volunteer records an assistance report using the field workflow.
2. The client creates a UUID `event_id` once and persists the event locally before attempting upload.
3. When connectivity is available, the client sends the event to `POST /v1/sync/events`.
4. The backend validates the event, checks its ID and payload hash, and creates a server-side assistance request if it is new.
5. If the client times out, it retries using the **same** `event_id`.
6. A coordinator reviews the request and any synthetic resource suggestion, then updates its status using the current record version.
7. The client can distinguish pending, syncing, synced, and failed states.

## Architecture

React, TypeScript and Vite build the field and coordinator views. An IndexedDB
outbox stores reports before upload. A service worker caches the app shell.
FastAPI verifies access and applies changes atomically through SQLite in the
demo or DynamoDB in the cloud adapter. DynamoDB was simulated locally with Moto, and a supplied report records live API Gateway, Cognito, and synthetic persistence checks. Browser login, deployed offline sync, operational monitoring review, and production hardening remain unverified. See the [AWS deployment and verification guide](docs/AWS_DEPLOYMENT_AND_VERIFICATION.md). [Backend setup](backend/README.md)

For direct API use, configure `AUTH_JWT_ISSUER`, `AUTH_JWT_AUDIENCE`, and
exactly one of `AUTH_JWT_SECRET` (local HS256) or `AUTH_JWT_JWKS_URL` (Cognito
RS256). Storage uses exactly one of `WARMREACH_DB` (SQLite path, as in the
local demo) or `WARMREACH_TABLE` (provisioned DynamoDB table name). The
`.env.example` selects SQLite by default; leave it empty when configuring the
DynamoDB table. DynamoDB was simulated locally with Moto; live AWS storage has
not been independently verified by local simulation alone; the supplied live persistence checks are summarized in the [AWS deployment and verification guide](docs/AWS_DEPLOYMENT_AND_VERIFICATION.md). The loopback demo configures its own synthetic HS256 identity.

## API summary

| Method | Current route | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/assistance-requests` | Create a request (prototype route) |
| GET | `/assistance-requests` | List requests (prototype route) |
| GET | `/assistance-requests/{request_id}` | Retrieve one request |
| PATCH | `/assistance-requests/{request_id}/status` | Update status using `expected_version` |
| GET | `/resources` | List synthetic resource records |
| POST | `/v1/sync/events` | Submit one synchronisation event |

### Authentication and roles

Protected routes require a `Bearer` JWT. Supported roles are `volunteer` and `coordinator`. Local HS256 tokens use the signed `role` claim; Cognito RS256 access tokens use the signed `cognito:groups` list. Role headers and request-body fields do not grant privileges.

| Endpoint | Access |
|---|---|
| `GET /health` | Public |
| `GET /resources` | Public |
| `POST /assistance-requests` | Volunteer, Coordinator |
| `POST /v1/sync/events` | Volunteer, Coordinator |
| `GET /assistance-requests` | Coordinator |
| `GET /assistance-requests/{request_id}` | Coordinator |
| `PATCH /assistance-requests/{request_id}/status` | Coordinator |

Missing, malformed, expired, or otherwise invalid credentials return `401 Unauthorized`. A valid token without a supported role for the endpoint returns `403 Forbidden`.

The contract document distinguishes implemented prototype routes from planned versioned routes. Consult [`docs/API_CONTRACT_V2.md`](docs/API_CONTRACT_V2.md) before integrating another component.


### Fulfilment and inventory API

| Method | Route | Access |
|---|---|---|
| POST / GET | `/resource-points` | Coordinator |
| POST | `/resource-points/{point_id}/inventory` | Coordinator |
| GET | `/resource-inventory` | Coordinator |
| PATCH | `/resource-inventory/{resource_id}` | Coordinator; signed quantity adjustment, reason, and `expected_version` |
| POST | `/assistance-requests/{request_id}/assignments` | Coordinator; reserves exact requested quantities and verifies volunteer token |
| GET | `/tasks` | Volunteer sees assigned tasks; coordinator sees all |
| POST | `/tasks/{task_id}/response` | Assigned volunteer; accept/decline |
| POST | `/tasks/{task_id}/collection` | Assigned volunteer |
| POST | `/tasks/{task_id}/delivery` | Assigned volunteer |
| POST | `/tasks/{task_id}/verification` | Coordinator |
| POST | `/assistance-requests/{request_id}/cancellation` | Coordinator; unassigned requests only |

A verified delivery advances a request to `ASSISTED`; only then may the coordinator close it. Declining an offer releases its reservation. New requests carry explicit per-category quantities; legacy clients that omit them remain compatible and default to one per category. Assignments must meet the exact requested quantities, so partial fulfilment is rejected. Local demo assignments accept only the fixed `demo-volunteer` subject; outside that launcher the coordinator must provide the target volunteer's signed access token, whose verified subject and volunteer role are used by the backend. See the detailed [API contract](docs/API_CONTRACT_V2.md). All inventory and request data used here are synthetic.
## Team ownership

| Member | Primary ownership |
|---|---|
| Member 1 | Backend, AWS integration, deployment and security |
| Member 2 | Frontend, PWA, local persistence and sync experience |
| Member 3 | Network resilience, reliability and security validation |
| Member 4 | Data modelling, matching, QA, documentation and submission |

Coordinate shared API and data-model changes before implementation. Record agreed changes in `docs/decisions.md`.

## Safety and privacy

- Use synthetic records and fictional/coarse locations for the demo.
- Clearly label sample resource data as `DEMO DATA`.
- Do not expose names, phone numbers, photographs, or precise locations of vulnerable people.
- Do not claim live shelter capacity, availability, or real-world partnerships without verification and permission.
- Require human review before a request is assigned or acted upon.
- WarmReach is not an emergency service and does not replace India's emergency response number 112 or professional services.
- Never commit credentials, `.env` files, private student documents, or sensitive personal data.
- Do not put AWS credentials in frontend/browser code.

## Documentation

- [API contract](docs/API_CONTRACT_V2.md)
- [Hybrid implementation plan](docs/IMPLEMENTATION_PLAN_HYBRID.md)
- [Project direction](docs/PROJECT_DIRECTION.md)
- [Security, privacy and threat model](docs/SECURITY_PRIVACY_THREAT_MODEL.md)
- [Team handoff](docs/TEAM_HANDOFF.md)
- [Technical decisions](docs/decisions.md)
- [Day 1 environment checkpoint](docs/day1-environment-checkpoint.md)
- [Runbook](docs/runbook.md)
- [Backend sync runbook addendum](docs/runbook-backend-sync-addendum.md)
- [Member 1 progress](docs/progress/member1.md)

- [Integration handoff](docs/INTEGRATION.md)
- [Member 2 progress](docs/progress/member2.md)
- [Member 3 progress](docs/progress/member3.md)
- [Member 4 progress](docs/progress/member4.md)
