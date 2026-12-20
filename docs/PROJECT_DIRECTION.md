# WarmReach — Project Direction

**Last updated:** 20 December 2026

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

The local implementation includes offline capture and synchronization plus backend resource reservation, volunteer task progression, delivery reporting, coordinator verification, atomic recovery of uncollected assignments (`POST /tasks/{task_id}/recovery`), and reconciliation of returned/lost stock (`POST /tasks/{task_id}/reconciliation`). A demo stack deployment (`warmreach-demo` in `ap-south-1`, `UPDATE_COMPLETE`) and earlier synthetic AWS checks are reported in the [deployment guide](AWS_DEPLOYMENT_AND_VERIFICATION.md); live acceptance testing for the newly deployed recovery and reconciliation workflows, browser login, deployed offline sync, and production readiness remain unverified. Peer-to-peer store-and-forward, offline inventory reservations, self-service volunteer claiming, and partial delivery / mid-route shelter-needs amendments are **not** implemented.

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
- A local loopback launcher and Lambda/API Gateway adapter. A demo AWS stack and synthetic API/Cognito/DynamoDB checks are reported in the deployment guide; broader live and production checks remain pending.
- Deterministic synthetic resource suggestions remain advisory and separate from the new persisted inventory workflow. Coordinators can register synthetic resource points, reserve inventory with version-checked writes, assign volunteers, and verify reported delivery. The workflow is a demo; request quantities and real-world fulfilment validation remain limited.

### Remaining verification and planned work

- Repeat deployed Cognito/JWKS, persistence, IAM, CORS, and CloudWatch operational checks against the reported AWS demo stack.
- Full backend restart-durability acceptance for the integrated workflow.
- Real Cognito sign-in and frontend access-token lifecycle.
- Production CORS configuration and verification.
- Multi-device peer store-and-forward protocol and a real transport.
- Explainable prioritisation and duplicate review.
- Optional Bedrock extraction after core workflow.

## 6. Intended cloud architecture

The reported demo deployment uses API Gateway, Lambda and DynamoDB with Cognito and CloudWatch in `ap-south-1`; see the deployment guide for what was reported and what remains unverified. Amplify Hosting remains a separate possible option, not the current serving path.

The current API verifies local HS256 tokens with an environment-provided development secret, or Cognito-compatible RS256 access tokens using configured JWKS. Local tests use synthetic signed tokens and mocked JWKS/RSA keys. Live Cognito token validation, browser sign-in, production configuration, deployed CORS, and full operations remain unverified. See the [API contract](API_CONTRACT_V2.md) and [security threat model](SECURITY_PRIVACY_THREAT_MODEL.md) for endpoint permissions and remaining controls.

## 7. Non-goals and safety boundaries

- WarmReach is not an emergency service and does not replace ERSS 112.
- It does not diagnose medical conditions or determine emergency severity.
- It does not autonomously dispatch responders or allocate scarce resources.
- It does not claim live shelter availability without verified data.
- It does not claim partnerships with NGOs, shelters or public agencies without permission.
- Use synthetic records and fictional/coarse locations in the hackathon demo.
- Bedrock is optional and deferred; deterministic and human-reviewed workflows take priority.
