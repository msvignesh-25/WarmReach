# WarmReach — Project Direction

**Last updated:** 18 December 2026

## 1. Project definition

WarmReach is a volunteer-assisted, offline-first cold-wave assistance and resource coordination prototype.

The primary user in the field is the volunteer, not necessarily the person requesting assistance. A volunteer can record a report on behalf of someone who does not have a phone, data connection, or ability to use an online form.

## 2. Problem

During severe cold conditions, people may need blankets, warm clothing, food, shelter information, or other assistance. Reports and resource information can be fragmented. Connectivity may also be unreliable in the field.

## 3. Proposed workflow

1. A volunteer identifies a need through local outreach.
2. The volunteer records a report in the WarmReach client.
3. The client persists the report locally before attempting upload.
4. If offline, the report remains queued.
5. When connectivity returns, the client submits the event using its original event ID.
6. The backend accepts a new event once and safely acknowledges identical retries.
7. A coordinator reviews the request and updates its status.
8. Follow-up actions are recorded and synchronised.

The integrated local workflow includes offline PWA capture, persistent local queueing, retry, API synchronisation, and coordinator review. Live cloud deployment is pending.

## 4. Core engineering principles

- Offline-first client workflow.
- Stable client-generated event IDs.
- Server-generated request IDs and receipt timestamps.
- Idempotent retries.
- Payload integrity checking.
- Optimistic concurrency for coordinator updates.
- Human review and explicit authorisation.
- Verify JWTs server-side and grant coordinator permissions only from verified role claims.
- Minimal collection and exposure of sensitive information.
- Clear distinction between demo data and verified real-world data.

## 5. Current technical status

### Implemented in local FastAPI prototype
- Request create/list/retrieve/status routes.
- `POST /v1/sync/events`.
- SHA-256 hash of canonical event content.
- Duplicate retry acknowledgement.
- Conflicting event-ID reuse rejection.
- Request version field.
- `expected_version` check on status updates.
- Allowed status-transition validation.
- React offline capture, IndexedDB and automatic retry.
- SQLite storage and conditional DynamoDB transactions tested with Moto.
- Verified role enforcement and audit records. See INTEGRATION.md.
- A local loopback launcher and Lambda/API Gateway adapter; package and simulated cloud checks are local only.
- Deterministic synthetic resource suggestions support coordinator review; they do not reserve stock or dispatch assistance.

### Remaining verification and planned work

- Live API Gateway/Lambda deployment and CloudWatch monitoring.
- Full backend restart-durability acceptance for the integrated workflow.
- Real Cognito sign-in and frontend access-token lifecycle.
- Production CORS configuration and verification.
- Optional Bedrock extraction after core workflow.

## 6. Intended cloud architecture

The target deployment is a serverless AWS architecture using API Gateway, Lambda and DynamoDB, with IAM least privilege and CloudWatch observability. Amplify Hosting is the proposed frontend hosting option. These services must not be represented as deployed until verified in the AWS account.

The current API verifies local HS256 tokens with an environment-provided development secret, or Cognito-compatible RS256 access tokens using configured JWKS. Local tests use synthetic signed tokens and mocked JWKS/RSA keys. Live Cognito, frontend sign-in, production configuration, and deployed CORS have not been verified. See the [API contract](API_CONTRACT_V2.md) and [security threat model](SECURITY_PRIVACY_THREAT_MODEL.md) for endpoint permissions and remaining controls.

## 7. Non-goals and safety boundaries

- WarmReach is not an emergency service and does not replace ERSS 112.
- It does not diagnose medical conditions or determine emergency severity.
- It does not autonomously dispatch responders or allocate scarce resources.
- It does not claim live shelter availability without verified data.
- It does not claim partnerships with NGOs, shelters or public agencies without permission.
- Use synthetic records and fictional/coarse locations in the hackathon demo.
- Bedrock is optional and deferred; deterministic and human-reviewed workflows take priority.
