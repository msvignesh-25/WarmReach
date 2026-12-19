# WarmReach Runbook Addendum — Backend Event Sync

**Purpose:** Add the verified backend milestone to the existing `docs/runbook.md` without replacing the original AWS setup and cost-control instructions.

## 1. Current implementation

The local FastAPI prototype now supports:
- Single-event synchronisation at `POST /v1/sync/events`.
- Idempotent handling using client-generated event IDs.
- Canonical payload hashing and conflicting-payload rejection.
- Server-generated request IDs and receipt timestamps.
- Request versioning and optimistic concurrency checks.
- Status-transition validation.
- JWT authentication and volunteer/coordinator authorisation.
- Local HS256 verification and Cognito-compatible RS256/JWKS validation.
- Startup validation for authentication configuration.

The loopback demo uses SQLite. An optional DynamoDB adapter uses conditional
transactions and has been simulated with Moto; unset storage configuration
falls back to process-local memory. No live AWS deployment has been verified.
Live Cognito, frontend login/token lifecycle, and deployed CORS remain unverified.

## 2. Start the backend

Configure the authentication environment before starting. The app reads process environment variables and does not load `.env` automatically. For local development, set a random `AUTH_JWT_SECRET` of at least 32 characters, `AUTH_JWT_ISSUER`, and `AUTH_JWT_AUDIENCE`, and leave `AUTH_JWT_JWKS_URL` empty. For Cognito, leave the secret empty and set issuer, app client ID as audience, and HTTPS JWKS URL. Exactly one verifier is required. See `.env.example` and the README for examples. The API verifies tokens; it does not issue them.

From the repository root, activate `.venv` and run:

```bash
uvicorn backend.app.main:app --reload
```

Open:

```text
http://127.0.0.1:8000/docs
```

## 3. Run the test suite

From the repository root:

```bash
python -m pytest -v backend/tests tests/reliability
```

On 19 December 2026, revision 6bfac5f passed 74 Python tests and four Chrome scenarios locally. One Starlette TestClient deprecation warning remains. [GitHub Actions](https://github.com/msvignesh-25/WarmReach/actions/runs/50336012245) also passed. Live AWS verification remains pending. [Current output](verification-6bfac5f.txt).

Cognito tests use generated RSA keys and mocked JWKS, not a live user pool.

## 4. Authentication and access

The API supports `volunteer` and `coordinator` roles. Local HS256 tokens use only the verified `role` claim; Cognito RS256 access tokens use only the verified `cognito:groups` list. A request-body role or arbitrary role header does not grant permission.

| Endpoint | Access |
|---|---|
| `GET /health` | Public |
| `GET /resources` | Public |
| `POST /assistance-requests` | Volunteer, Coordinator |
| `POST /v1/sync/events` | Volunteer, Coordinator |
| `GET /assistance-requests` | Coordinator |
| `GET /assistance-requests/{request_id}` | Coordinator |
| `PATCH /assistance-requests/{request_id}/status` | Coordinator |

Missing or invalid credentials return `401 Unauthorized`; a valid token without the required role returns `403 Forbidden`.

## 5. Sync behaviour to demonstrate

| Test | Expected result |
|---|---|
| Submit a new event | `201 Created`, `ACCEPTED` |
| Submit same event ID and same content again | `200 OK`, `ALREADY_PROCESSED` |
| Reuse event ID with changed payload | `409 Conflict` |
| Retrieve the request created by sync | Request exists |
| Submit status update with current version | Status changes and version increments |
| Submit stale version | `409 Conflict` |
| Submit invalid transition | `409 Conflict` |

## 6. Frontend integration rules

- Generate a UUID once per logical report.
- Persist the event ID and payload in IndexedDB before network submission.
- Retry using the exact same event ID and payload.
- Do not generate a new event ID merely because a request timed out.
- Store the request version returned by the backend.
- Include that version as `expected_version` when changing status.
- Handle `409` as a conflict requiring refresh/review, not as a generic success.

## 7. Before AWS deployment

Do not expose the local demo as a production service. Before live deployment:
1. Verify Cognito user-pool integration, frontend sign-in/token lifecycle, and production token configuration.
2. Verify durable restart behavior and DynamoDB transactions against AWS.
3. Configure and review least-privilege IAM.
4. Check account, region, credits, budgets and expected service costs.
5. Review deployed frontend/backend CORS and throttling.
6. Verify CloudWatch operations without logging sensitive report content.
