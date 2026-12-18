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
uses signed JWTs, conditional writes and a versioned status audit. No live
AWS resources have been verified.

## Verification

With the same environment and built frontend, run from the repo root:

```sh
python -m pytest -q --runxfail backend/tests tests/reliability
cd frontend
npx playwright install chromium
npm test
```

74 Python tests and four browser tests passed locally. One Starlette TestClient
deprecation warning remains. The browser runner uses port 8766 and disposable
storage. Set CHROME_BIN to test with an installed Chrome executable instead.

[Architecture, matching, QA and demo guide](docs/INTEGRATION.md) ·
[Recorded results](docs/member3-results.txt) · [AWS release and verification](infrastructure/README.md)

## Workflow

1. A volunteer records an assistance report using the field workflow.
2. The client creates a UUID `event_id` once and persists the event locally before attempting upload.
3. When connectivity is available, the client sends the event to `POST /v1/sync/events`.
4. The backend validates the event, checks its ID and payload hash, and creates a server-side assistance request if it is new.
5. If the client times out, it retries using the **same** `event_id`.
6. A coordinator reviews the request and updates its status using the current record version.
7. The client can distinguish pending, syncing, synced, and failed states.

## Architecture

React, TypeScript and Vite build the field and coordinator views. An IndexedDB
outbox stores reports before upload. A service worker caches the app shell.
FastAPI verifies access and applies changes atomically through SQLite in the
demo or DynamoDB in the cloud adapter. We tested DynamoDB with Moto and the
Lambda adapter with a local event. Live API Gateway, Cognito, CloudWatch and
hosting remain pending. [Backend setup](backend/README.md)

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

The contract document distinguishes implemented prototype routes from planned versioned routes. Consult [`docs/API_CONTRACT_V2.md`](docs/API_CONTRACT_V2.md) before integrating another component.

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
