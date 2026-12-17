# WarmReach Technical Decisions

Record decisions affecting multiple members. Include date, status, reason, affected components and who agreed.

## 2026-12-17 — Initial technology direction

**Status: Proposed; individual service choices require team confirmation.**

- Frontend: React + Vite + TypeScript.
- Backend: Python on AWS Lambda.
- API: Amazon API Gateway HTTP API.
- Database: Amazon DynamoDB.
- AI: Amazon Bedrock, subject to model availability, permissions, region and cost.
- Hosting: AWS Amplify Hosting.
- Monitoring: Amazon CloudWatch.
- Permissions: AWS IAM.
- Cognito and S3 are optional; add only if time and requirements justify them.
- Docker is optional for local development/testing, not a required deployed runtime.

## 2026-12-17 — Team ownership update

**Status: Proposed role allocation; confirm with all four members.**

- Member 1: Backend development, AWS integration, cloud deployment and security.
- Member 2: React frontend, PWA, IndexedDB/offline storage and sync UI.
- Member 3: Network resilience testing, reliability testing and security validation.
- Member 4: Data modelling, matching, QA, documentation and submission.

Bedrock is optional and deferred. Any later Bedrock work will be considered a shared optional task after the core workflow works.

The revised allocation supersedes the earlier Member 1/Member 3 Bedrock ownership arrangement.

## Decision template

### YYYY-MM-DD — Decision title

- **Status:** Proposed / Accepted / Rejected / Superseded
- **Decision:**
- **Reason:**
- **Affected files/components:**
- **Agreed by:**
- **Follow-up:**
# Decision Addendum — 17 December 2026

## D-2026-12-17-01: Hybrid offline-first volunteer coordination
**Decision:** WarmReach follows a hybrid direction: a working volunteer-coordination application, with networking resilience and cloud security as substantial engineering components.

**Reason:** A victim-facing online form assumes access to a device, connectivity and ability to use an app. A volunteer can record a need on behalf of someone encountered during outreach, even when the volunteer's device is temporarily offline.

**Consequences:** Field app needs durable local storage and pending-sync queue; cloud API needs event IDs and idempotency; backend needs authentication and server-side role checks; tests include connectivity loss, retry, duplicate delivery and stale updates; demo uses synthetic records and simulated resources.

## D-2026-12-17-02: Bedrock deferred
**Decision:** Bedrock is optional and not part of the critical path. It may later suggest categories/structured fields from synthetic volunteer notes, always requiring human review. It must not make urgency, dispatch, allocation or availability decisions.

## D-2026-12-17-03: Existing API retained
**Decision:** Keep the FastAPI prototype working while adding the sync endpoint alongside it. Team must approve `docs/API_CONTRACT_V2.md` before implementation and migration.
