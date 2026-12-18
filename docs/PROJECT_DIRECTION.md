# WarmReach — Project Direction

**Last updated:** 17 December 2026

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

The backend currently implements the sync endpoint and status-versioning logic locally. The PWA offline queue and deployed cloud backend are not yet complete.

## 4. Core engineering principles

- Offline-first client workflow.
- Stable client-generated event IDs.
- Server-generated request IDs and receipt timestamps.
- Idempotent retries.
- Payload integrity checking.
- Optimistic concurrency for coordinator updates.
- Human review and explicit authorisation.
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
- Nine automated tests passing.

### Planned
- React PWA and IndexedDB outbox.
- Automatic retry after connectivity restoration.
- DynamoDB persistence and atomic conditional writes.
- Authentication and role-based authorisation.
- API Gateway/Lambda deployment.
- CloudWatch monitoring.
- Optional Bedrock extraction after core workflow.

## 6. Intended cloud architecture

The target deployment is a serverless AWS architecture using API Gateway, Lambda and DynamoDB, with IAM least privilege and CloudWatch observability. Amplify Hosting is the proposed frontend hosting option. These services must not be represented as deployed until verified in the AWS account.

## 7. Non-goals and safety boundaries

- WarmReach is not an emergency service and does not replace ERSS 112.
- It does not diagnose medical conditions or determine emergency severity.
- It does not autonomously dispatch responders or allocate scarce resources.
- It does not claim live shelter availability without verified data.
- It does not claim partnerships with NGOs, shelters or public agencies without permission.
- Use synthetic records and fictional/coarse locations in the hackathon demo.
- Bedrock is optional and deferred; deterministic and human-reviewed workflows take priority.
