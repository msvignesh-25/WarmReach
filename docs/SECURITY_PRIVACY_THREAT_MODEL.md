# WarmReach — Security, Privacy and Threat Model

**Status:** Working threat model for the local prototype and planned deployment. The backend authentication/RBAC controls are implemented and covered by local tests; no production security audit or live AWS verification has been completed.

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
- Detailed request listing, retrieval, and status updates are coordinator-only in the local API; verify these controls against deployed identities before handling real data.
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
