# WarmReach — Security, Privacy and Threat Model

**Status:** Working threat model for the prototype and planned deployment.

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
| Stale coordinator update | Overwriting a newer status | Implemented `expected_version` check; production must use atomic conditional write |
| Invalid status transition | Incorrect workflow progression | Implemented transition allowlist |
| Lost offline event | Report never reaches backend | IndexedDB outbox tested across offline reload |
| Device loss or browser compromise | Exposure of queued reports | Minimise stored data; assess device protection and local data retention before deployment |
| Unauthorised status update | False completion or assignment | Coordinator role enforced in the backend |
| Credential leakage | AWS account compromise | Never commit credentials; use least-privilege roles and short-lived credentials |
| Sensitive location disclosure | Harm to vulnerable people | Use fictional/coarse demo locations; restrict detailed data |
| False resource availability | Misleading users or responders | Clearly label synthetic records; verify real data before use |
| Oversized or abusive requests | Resource exhaustion | 64 KiB limit in FastAPI. Verify template throttling and monitoring before deployment |

## 4. Current prototype security limitations

- The loopback demo grants synthetic roles freely. Do not publish it.
- The browser stores plaintext demo reports across sessions. Clear site data after testing.
- Persistent modes use conditional writes and a status audit. Memory fallback is temporary.
- Live provider setup, cloud access policies, rate controls and monitoring need review.

The current prototype must not be exposed as a trusted public service or used for real vulnerable-person data.

## 5. Event integrity and retry rules

- The client creates a UUID event ID once per logical event.
- The client persists the event before attempting upload.
- Retries reuse the same event ID and event content.
- The backend hashes canonical JSON containing event type, schema version and payload.
- The informational client timestamp is excluded from the payload hash.
- Same ID and same hash is an idempotent retry.
- Same ID and different hash is rejected with `409 Conflict`.

## 6. Concurrency rules

A coordinator reads a request and its version, then sends the version as `expected_version` when updating status. The prototype rejects stale versions. Production must enforce the comparison and update atomically in the database.

## 7. Privacy requirements

- Collect only fields needed for coordination.
- Do not collect or expose unnecessary names, phone numbers, photographs or precise coordinates.
- Use synthetic data for development and demos.
- Restrict detailed request views to authorised users once authentication is implemented.
- Define retention and deletion rules before handling real data.
- Do not include sensitive report content in application logs.

## 8. AI safety

Bedrock is optional and deferred. If introduced, it may assist with structured extraction from report text only. Validate output against a schema and require human confirmation. It must not diagnose, assign urgency, allocate resources or autonomously dispatch responders.

## 9. Security verification checklist

- [x] Duplicate event retry does not create a second request in the local test suite.
- [x] Reusing an event ID with changed content is rejected.
- [x] Stale status version is rejected.
- [x] Invalid status transition is rejected.
- [ ] Durable storage and atomic conditional writes.
- [ ] Authentication and role-based authorisation.
- [ ] Request-size and rate limits.
- [ ] Production CORS review.
- [ ] Audit logging and CloudWatch alarms.
- [ ] Data retention and deletion policy.
- [ ] Security review before any real-world pilot.
