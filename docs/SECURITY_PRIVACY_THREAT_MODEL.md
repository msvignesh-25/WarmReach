# WarmReach — Security, Privacy and Threat Model

**Status:** Working threat model aligned with the current implementation (`backend/app/main.py`, `backend/app/storage.py`, `infrastructure/template.yaml`). Authentication/RBAC, atomic fulfilment, recovery, and reconciliation controls are verified locally (117 Python tests, 4 Chrome E2E scenarios). No production security audit has been completed, and live AWS acceptance tests for recovery/reconciliation remain pending.

## 1. Assets

- Assistance request content.
- Event IDs, payload hashes and request IDs.
- Request status and version.
- Volunteer/coordinator identity and role claims.
- Resource records and availability metadata.
- AWS credentials, IAM roles and deployment configuration.
- Audit and operational logs.

## 2. Trust boundaries

1. Field device and browser storage.
2. Public network between client and API.
3. API validation and application logic.
4. SQLite or DynamoDB.
5. Coordinator interface and privileged operations.
6. AWS account, IAM and deployment pipeline.

## 3. Threats and controls

| Threat | Potential impact | Current / required control |
|---|---|---|
| Retry after timeout | Duplicate assistance requests | Implemented event-ID idempotency; client must reuse the same ID |
| Concurrent inventory allocation | Overselling or negative stock | Inventory version is checked in a transaction with the request/task writes; competing reservations return `409` |
| False or premature fulfilment | Request closed before assistance is delivered | Assignment, collection, delivery report, and coordinator verification are separate states; closure requires verified delivery or explicit cancellation |
| Volunteer accesses another task | Exposure or tampering with assignments | Task reads are filtered by verified JWT `sub`; task actions require the assigned volunteer, coordinator verification requires coordinator role |
| Same event ID reused with changed content | Event confusion or tampering | Implemented canonical payload hash comparison; reject with `409` |
| Stale coordinator update | Overwriting a newer status | Implemented `expected_version`; SQLite and DynamoDB adapters use conditional transactions, with DynamoDB simulated locally |
| Invalid status transition | Incorrect workflow progression | Implemented transition allowlist |
| Lost offline event | Report never reaches backend | IndexedDB outbox tested across offline reload |
| Device loss or browser compromise | Exposure of queued reports | Minimise stored data; assess device protection and local data retention before deployment |
| Unauthorised status update | False completion or assignment | Coordinator role enforced in the backend |
| Credential leakage | AWS account compromise | Never commit credentials; use least-privilege roles and short-lived credentials |
| Sensitive location disclosure | Harm to vulnerable people | Use fictional/coarse demo locations; restrict detailed data |
| False resource availability | Misleading users or responders | Clearly label synthetic records; verify real data before use |
| Oversized or abusive requests | Resource exhaustion | Local 64 KiB body limit and validation redaction are tested; verify gateway throttling and monitoring before deployment |

## 4. Current prototype security limitations

- The loopback demo grants synthetic roles freely. Do not publish it.
- The browser stores plaintext demo reports across sessions. Clear site data after testing.
- The local demo uses SQLite; the optional DynamoDB adapter uses conditional transactions and has been simulated with Moto. The memory fallback is process-local and loses data on restart.
- Live provider setup, cloud access policies, rate controls and monitoring need review.

The current prototype has not undergone a production security audit. Do not treat local authentication tests as evidence of deployed AWS security or expose it as a trusted public service. Do not use it for real vulnerable-person data.

## 5. Authentication and authorisation controls

The API supports one configured JWT verifier at a time:

- **Local development/tests:** HS256 signature verification with `AUTH_JWT_SECRET`, plus configured issuer and audience. The local secret must be at least 32 characters.
- **Intended production identity:** RS256 verification with the HTTPS `AUTH_JWT_JWKS_URL`, exact Cognito issuer, and app client ID in `AUTH_JWT_AUDIENCE`. Cognito tokens must have `token_use=access` and a matching `client_id`.

Both modes require `exp` and `sub`. Invalid or missing credentials return `401`; authenticated tokens without a permitted role return `403`. Startup fails when issuer/audience are missing, neither or both verifier mechanisms are configured, the local secret is too short, or the JWKS URL is not HTTPS.

Supported roles are `volunteer` and `coordinator`. Local tokens use only the signed `role` claim; Cognito tokens use only the signed `cognito:groups` list. Unknown role names grant no permissions. A caller-provided `X-Role` header or request-body role is ignored.

| Endpoint | Access |
|---|---|
| `GET /health` | Public |
| `GET /resources` | Public |
| `POST /assistance-requests` | Volunteer, Coordinator |
| `POST /v1/sync/events` | Volunteer, Coordinator |
| `GET /assistance-requests` | Coordinator |
| `GET /assistance-requests/{request_id}` | Coordinator |
| `PATCH /assistance-requests/{request_id}/status` | Coordinator |

## 6. Event integrity and retry rules

- The client creates a UUID event ID once per logical event.
- The client persists the event before attempting upload.
- Retries reuse the same event ID and event content.
- The backend hashes canonical JSON containing event type, schema version and payload.
- The informational client timestamp is excluded from the payload hash.
- Same ID and same hash is an idempotent retry.
- Same ID and different hash is rejected with `409 Conflict`.

## 7. Concurrency rules

A coordinator reads a request and its version, then sends the version as `expected_version` when updating status. SQLite and DynamoDB modes enforce the comparison atomically and write status audit data; in-memory fallback protects only within one process. Live AWS durability and audit operation remain unverified.

## 8. Privacy requirements

- Collect only fields needed for coordination.
- Do not collect or expose unnecessary names, phone numbers, photographs or precise coordinates.
- Use synthetic data for development and demos.
- Detailed request listing, retrieval, resource points/inventory, assignment, delivery verification and status management are coordinator-only. Volunteers may list and change only tasks assigned to their verified JWT subject. These controls have local tests; continue verifying the deployed identities and data policy before any real use.
- Define retention and deletion rules before handling real data.
- Do not include sensitive report content in application logs.

## 9. AI safety

Bedrock is optional and deferred. If introduced, it may assist with structured extraction from report text only. Validate output against a schema and require human confirmation. It must not diagnose, assign urgency, allocate resources or autonomously dispatch responders.

## 10. Security verification checklist

- [x] Duplicate event retry does not create a second request in the local test suite.
- [x] Reusing an event ID with changed content is rejected.
- [x] Stale status version is rejected.
- [x] Invalid status transition is rejected.
- [x] Missing, malformed, expired, and invalid-signature tokens are rejected locally.
- [x] Cognito access-token claims, client ID, issuer, signature, and JWKS lookup failure are covered with generated keys and mocked JWKS.
- [x] Volunteer/coordinator endpoint boundaries and startup verifier configuration are covered by local tests.
- [x] SQLite and DynamoDB storage adapters with conditional writes; DynamoDB tested with Moto.
- [x] Local request-body size limits and validation-error redaction.
- [ ] Verify live DynamoDB durability, IAM and audit behavior in AWS.
- [ ] Live Cognito user-pool and AWS JWKS verification.
- [ ] Frontend login/token lifecycle.
- [ ] Gateway rate limits and production abuse monitoring.
- [ ] Production CORS review and deployed frontend/backend origin verification.
- [ ] Audit logging and CloudWatch alarms.
- [ ] Data retention and deletion policy.
- [ ] Security review before any real-world pilot.

## 11. Fulfilment controls and limitations

The current backend keeps points, inventory, tasks, requests, and audits in the existing single-table keyspace. Inventory reservation, request/task advancement, recovery of uncollected assignments (`POST /tasks/{task_id}/recovery`), and reconciliation of returned/lost stock (`POST /tasks/{task_id}/reconciliation`) each execute in a single conditional transaction; competing coordinators cannot oversell the same observed stock version. Declines and recoveries release reserved stock back to available; collection consumes reserved stock; reconciliation restores returned stock from consumed to available and records lost stock in the append-only audit log. Only coordinator verification can set the request to `ASSISTED`, and only verified requests may close. Pending/reviewed requests have an explicit cancellation endpoint.

Local tests exercise SQLite and DynamoDB through Moto, including concurrent competing reservations. This does not prove live AWS race behavior. New requests carry explicit per-category quantities and allocation must exactly match them; legacy requests without the field retain the one-unit-per-category default. The loopback demo permits only the fixed `demo-volunteer` identity. Other verifier modes require a signed volunteer access token, validate it through the configured JWT verifier, and take the subject and role from verified claims; a body-supplied subject is ignored. This proves the token's signed claims but does not query Cognito's administrative directory or detect revocation before token expiry. Delivery verification remains a coordinator attestation, with no independent recipient confirmation. All current records are synthetic.

Peer device transfer is not implemented. There is no envelope, simulator, acknowledgement protocol, or real transport in this branch. A browser PWA cannot assume Wi-Fi Direct access. Web Bluetooth is secure-context-only and limited availability; WebRTC still needs a signaling channel. A native Android Wi-Fi Direct companion is a candidate only if target devices are Android and field testing validates it. Review the current [API contract](API_CONTRACT_V2.md) and [implementation plan](IMPLEMENTATION_PLAN_HYBRID.md) before claiming peer exchange.
