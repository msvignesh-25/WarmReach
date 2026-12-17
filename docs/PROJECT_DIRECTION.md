# WarmReach — Current Project Direction

**Approved direction:** Hybrid application + networking resilience + cloud security (17 Dec 2026).
**AI:** Amazon Bedrock is optional and deferred until the core system works.

## What we are building
WarmReach is a prototype for **volunteer-assisted, offline-first cold-wave assistance coordination**. A volunteer or authorised field worker records a need during outreach. The field application stores the report locally when offline and synchronises it when connectivity returns. A coordinator reviews the report, checks clearly labelled demo resources, assigns follow-up and records outcomes.

The person needing assistance is not required to own a smartphone, install an application or have internet access.

WarmReach is not an emergency-response service, a replacement for ERSS 112, or a claim of partnership with a government body or relief organisation.

## Workflow
1. Volunteer identifies a need through local outreach or offline contact.
2. Volunteer records a minimum-necessary report in the field application.
3. The report is durably queued on the device.
4. On reconnection, the client synchronises the queued event.
5. Backend validates and deduplicates it.
6. Coordinator reviews and updates the report.
7. Volunteer records follow-up; updates can also sync after an offline period.

## Engineering contribution
Demonstrate and evaluate:
- Offline-first capture and local persistence.
- Store-and-forward sync under intermittent connectivity.
- Retry/backoff and visible sync states.
- Idempotent processing to prevent duplicate records.
- Conflict handling for stale/concurrent updates.
- Authenticated volunteer/coordinator roles and server-side authorisation.
- Auditable status changes.
- AWS deployment, least-privilege IAM, monitoring and automated tests.
- Network impairment experiments with measurable sync outcomes.

Do not claim that offline data collection or volunteer coordination is itself novel. The defensible contribution is an implementation and evaluation of a secure, idempotent offline-to-cloud coordination workflow under impaired network conditions.

## Roles
**Field volunteer:** creates reports on behalf of people encountered during outreach; may view/update permitted assigned records; cannot perform coordinator-only actions.
**Coordinator:** reviews reports, assigns follow-up and updates permitted statuses.
**Demo mode:** synthetic records and simulated resources only; label them `DEMO DATA`.

## Architecture direction
**Field:** React + Vite + TypeScript PWA; IndexedDB outbox; service-worker app-shell caching; stable client-generated UUID `event_id`; visible `PENDING_SYNC`, `SYNCING`, `SYNCED`, `SYNC_FAILED` states. A PWA cannot guarantee background sync on every device/browser, so provide a visible **Sync now** action and sync on app start/online return.

**Cloud target:** API Gateway (HTTPS), Lambda, DynamoDB, Cognito if time permits, CloudWatch, least-privilege IAM. The existing FastAPI service is a local prototype, not automatically the final AWS architecture. Keep business logic separable.

**Optional Bedrock:** only after core acceptance criteria. It may suggest categories/structured fields from synthetic notes. Suggestions require human review. It must not assess urgency, dispatch, allocate resources, approve requests or assert availability. Verify model access, permissions, region, latency and cost first.

## Reliability semantics
- Client may deliver an event more than once.
- A given `event_id` must produce at most one intended state-changing effect.
- Reuse the same ID on retry, including after timeout.
- A successful response means durable acceptance.
- Same ID with altered payload must be rejected as conflict.
- Keep client timestamp as untrusted metadata; server generates acceptance timestamp.
- Do not silently overwrite newer coordinator state with stale offline state; use version checks or explicit conflict responses.

## Security
- HTTPS for cloud traffic.
- Authentication and server-side role checks.
- Validate payloads and enforce size limits.
- Least-privilege IAM; no credentials in Git.
- Keep secrets out of frontend bundles and logs.
- Prefer GitHub Actions OIDC over long-lived AWS access keys.
- Log security events without unnecessary personal details.
- Demonstrate that a volunteer is denied a coordinator-only operation.

## Privacy and safety
Use synthetic data only. Do not collect real names, phone numbers, exact home addresses, medical details or identity documents. Use fictional coarse demo areas. Clearly label simulated resource quantities and availability. The prototype must not delay or replace contacting appropriate emergency services.

## Required demonstration
1. Create a synthetic report while offline.
2. Show it retained locally as `PENDING_SYNC`.
3. Reconnect and sync; show backend acknowledgement and `SYNCED`.
4. Retry the same event ID; show no duplicate record.
5. Demonstrate volunteer denied coordinator-only action.
6. Show failed sync followed by successful retry.
7. Show relevant CloudWatch logs/metrics and GitHub Actions evidence, if deployed.

## Non-goals
No replacement for ERSS 112; no real availability claims; no autonomous dispatch; no AI decisions; no production disaster-response guarantees.

## Source of truth
All members and AI coding assistants must read this document before implementation. If an older README, runbook or chat instruction conflicts, this document and the latest accepted `docs/decisions.md` entry take precedence. Record future changes in `docs/decisions.md`.