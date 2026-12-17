# WarmReach

**Community-powered cold-wave assistance and resource coordination**

WarmReach is a volunteer-assisted, offline-first coordination prototype for cold-wave assistance. A field volunteer records an assistance report on behalf of someone who may not have a phone or reliable connectivity. The report can be retained on the volunteer's device and synchronised when connectivity returns. Coordinators review requests and track follow-up.

The engineering focus is reliable offline-to-cloud synchronisation, network resilience, and secure backend coordination.

> **Prototype limitation:** The current FastAPI backend is a local prototype using in-memory storage. It is not yet a deployed AWS service and does not yet provide durable storage, authentication, or multi-instance consistency.

## Current implementation status

### Implemented and locally verified
- FastAPI health endpoint.
- Assistance-request creation, listing, retrieval, and status update prototype routes.
- `POST /v1/sync/events` for single-event synchronisation.
- Client-generated event IDs and server-generated request IDs.
- Canonical payload hashing to detect conflicting reuse of an event ID.
- Idempotent retry handling: first acceptance returns `201`, identical retry returns `200`, and changed content under the same event ID returns `409`.
- Request version field and optimistic concurrency checks for status updates.
- Allowed status-transition validation.
- Nine automated tests passing across event sync and status versioning.

### Not yet implemented
- Browser-side IndexedDB persistence and automatic reconnect/sync worker.
- Durable database storage (planned AWS target: DynamoDB).
- Atomic conditional writes for concurrent updates across backend instances.
- Authentication and role-based authorisation.
- AWS API Gateway/Lambda deployment and CloudWatch integration.
- Production-grade audit trail and operational monitoring.

Do not describe planned items as completed.

## Workflow

1. A volunteer records an assistance report using the field workflow.
2. The client creates a UUID `event_id` once and persists the event locally before attempting upload.
3. When connectivity is available, the client sends the event to `POST /v1/sync/events`.
4. The backend validates the event, checks its ID and payload hash, and creates a server-side assistance request if it is new.
5. If the client times out, it retries using the **same** `event_id`.
6. A coordinator reviews the request and updates its status using the current record version.
7. The client can distinguish pending, syncing, synced, and failed states.

The current backend implements steps 3–6 as an in-memory prototype. Client-side offline persistence and the complete deployed workflow remain future work.

## Technology

| Layer | Current / intended technology |
|---|---|
| Backend prototype | Python, FastAPI, Pydantic |
| API testing | FastAPI TestClient, pytest |
| Frontend | React, Vite, TypeScript (planned) |
| Offline queue | IndexedDB (planned) |
| Cloud API | Amazon API Gateway + AWS Lambda (planned) |
| Persistent storage | Amazon DynamoDB (planned) |
| Identity | Amazon Cognito or another agreed identity integration (planned) |
| Observability | Amazon CloudWatch (planned) |
| Hosting | AWS Amplify Hosting (planned) |

## Repository structure

```text
WarmReach/
├── backend/
│   ├── app/
│   │   └── main.py
│   ├── tests/
│   │   ├── test_sync.py
│   │   └── test_status_versioning.py
│   └── requirements.txt
├── frontend/
├── infrastructure/
├── ai/
├── sample-data/
└── docs/
    ├── API_CONTRACT_V2.md
    ├── IMPLEMENTATION_PLAN_HYBRID.md
    ├── PROJECT_DIRECTION.md
    ├── SECURITY_PRIVACY_THREAT_MODEL.md
    ├── TEAM_HANDOFF.md
    ├── day1-environment-checkpoint.md
    ├── decisions.md
    ├── runbook.md
    └── progress/
        └── member1.md
```

## Run the backend locally

From the repository root:

```bash
python -m venv .venv
```

Activate the environment.

**Git Bash:**
```bash
source .venv/Scripts/activate
```

**PowerShell:**
```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r backend/requirements.txt
python -m pip install pytest httpx
```

Start the API:

```bash
uvicorn backend.app.main:app --reload
```

Open the interactive API documentation at:

```text
http://127.0.0.1:8000/docs
```

Health check:

```text
GET http://127.0.0.1:8000/health
```

The current implementation stores requests and processed events in Python dictionaries. Restarting the process clears this data. Do not use it for real assistance records.

## Run automated tests

Run from the repository root:

```bash
python -m pytest -v backend/tests/
```

Latest verified result for the event-sync and status-versioning suite:

```text
9 passed
```

A Starlette deprecation warning was observed in the test environment concerning the `httpx` integration. It did not cause test failures.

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
