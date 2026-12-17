# Team Handoff — Read Before Coding

**Effective: 17 December 2026**

All members and AI coding assistants must read:
1. `docs/PROJECT_DIRECTION.md` — authoritative scope and architecture.
2. `docs/API_CONTRACT_V2.md` — proposed sync contract; obtain team approval first.
3. `docs/IMPLEMENTATION_PLAN_HYBRID.md` — implementation order and ownership.
4. `docs/SECURITY_PRIVACY_THREAT_MODEL.md` — security/privacy requirements.
5. `docs/decisions.md` — append decisions and scope changes.
6. `docs/runbook.md` — existing environment/collaboration instructions.

## Critical change
Do not build a victim-facing online request form as the primary workflow. Primary workflow is volunteer-assisted field capture, local offline queue, delayed cloud sync and coordinator review. Notifications are not the central contribution; reliable and secure sync is.

## Current technical status
- Local FastAPI in-memory API was tested through Swagger.
- PATCH with `{"status":"PENDING_REVIEW"}` returns the unchanged record because it is already the current status. Use `{"status":"REVIEWED"}` to test the transition.
- Existing API is a prototype. Keep it working while adding sync.
- Bedrock is optional and deferred.
- Do not claim AWS services are deployed just because they appear in architecture docs.

## Working rules
Pull latest `main`; read decisions; confirm API/schema changes with team; use feature branches; update your own progress log; record actual tests, not planned work.

## AI assistant instruction
Provide the assistant with this handoff and project direction. Ask it to preserve the approved architecture, explain commands with working directory and expected output, avoid inventing completed tests/AWS resources, never commit secrets or real personal data, and ask before changing API contracts.
