# WarmReach

**Community-powered cold-wave assistance and resource coordination**

WarmReach is a **volunteer-assisted, offline-first cold-wave assistance coordination hackathon prototype**. Volunteers record synthetic assistance reports in the field, retain them locally during connectivity loss, and synchronise them with a cloud backend when connectivity returns. Coordinators review reports and track follow-up.

The engineering focus is secure, reliable offline-to-cloud synchronisation under impaired network conditions, with AWS cloud security and observability.

## Current direction
Read `docs/TEAM_HANDOFF.md` and `docs/PROJECT_DIRECTION.md` before contributing. The victim-facing online form is no longer the primary workflow. Amazon Bedrock is optional and deferred until the core system works.

## Current status — 17 December 2026

The initial repository commit has been pushed. Day 1 work is beginning with environment verification, agreement on the shared API contract, and a local Python request workflow. Planned features must not be described as completed.

## Proposed workflow

1. A field volunteer identifies an assistance need through local outreach.
2. The volunteer records the report using the field application.
3. If internet connectivity is unavailable, the report is stored locally in an offline queue.
4. When connectivity returns, the application synchronises pending reports with the cloud backend.
5. The backend validates events and prevents duplicate submissions using event IDs.
6. An authorised coordinator reviews the report and manages its status.
7. Volunteers record follow-up outcomes, which are synchronised with the backend.

The person receiving assistance does not need to own a smartphone or access the application.
Amazon Bedrock may optionally assist with extracting structured information from reports, subject to human review. It is not part of the core workflow.

## Proposed technical stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, TypeScript |
| Backend | Python on AWS Lambda |
| API | Amazon API Gateway HTTP API |
| Database | Amazon DynamoDB |
| AI | Amazon Bedrock (subject to access, region and cost checks) |
| Hosting | AWS Amplify Hosting |
| Monitoring | Amazon CloudWatch |
| Permissions | AWS IAM |
| Optional | Amazon Cognito, Amazon S3 |
| Local development | Git, Python, Node.js/npm; Docker optional |

Docker is not the planned production hosting layer. The deployed MVP is intended to be serverless on AWS.

## Repository layout

```text
WarmReach/
├── frontend/
├── backend/handlers/
├── backend/services/
├── backend/models/
├── ai/prompts/
├── ai/schemas/
├── infrastructure/
├── sample-data/
├── tests/backend/
├── tests/matching/
└── docs/
    ├── runbook.md
    ├── API_CONTRACT_V2.md
    ├── architecture.md
    ├── privacy-and-safety.md
    ├── decisions.md
    └── progress/
```

## Team Ownership

| Member | Primary Ownership |
|---|---|
| Member 1 | Backend development, AWS integration, cloud deployment and security |
| Member 2 | React frontend, PWA, offline storage and synchronisation interface |
| Member 3 | Network resilience testing, reliability testing and security validation |
| Member 4 | Data modelling, resource matching, QA, documentation and submission |

Bedrock integration is an optional shared task to be considered only after the core application works.
Responsibilities may be redistributed by mutual agreement. Record changes in `docs/decisions.md` and the relevant progress logs.

## Member 1 environment report — 17 December 2026

Reported from Git Bash on Windows:

| Tool | Reported result | Status |
|---|---|---|
| Git | `2.56.1.windows.2` | Available |
| Python | `3.12.10` | Available |
| Docker | `29.10.1`, build `c48360f` | CLI available; daemon test outstanding |
| Node.js | `node: command not found` | Not installed or not on PATH |
| npm | `npm: command not found` | Not installed or not on PATH |
| AWS CLI | `aws: command not found` | Not installed or not on PATH |

This is Member 1's laptop report only. Each member must check their own machine. Member 2 needs Node.js LTS and npm for the frontend. AWS CLI is useful for deployment but is not required for today's local Python backend work.

## Collaboration rules

Before starting a new task:
1. Check `git status`.
2. Switch to `main` and pull the latest changes if the working tree is clean.
3. Read the relevant runbook section and member progress logs.
4. Check `docs/API_CONTRACT_V2.md` and `docs/decisions.md` before changing shared interfaces. The V2 sync contract is proposed and requires team approval before implementation.
5. Work on your own feature branch.

Typical commands from a clean working tree:

```bash
git status
git switch main
git pull --rebase origin main
git switch -c feat/memberN-short-description
```

After completing work, test it, update your own progress file, commit and push, then open a pull request. Do not silently change shared API formats, database fields or another member's implementation.

## Progress logs

Each member maintains `docs/progress/member1.md` through `member4.md`. Record completed work, files changed, verification and actual results, in-progress work, blockers and handoff notes. Code is not “complete” merely because it has been written; record what has actually been tested.

## Safety and privacy

- Use synthetic records unless a real organisation has authorised its data; label samples `DEMO DATA`.
- Do not expose vulnerable people's names, phone numbers, photographs or precise locations.
- Do not claim shelter capacity or availability unless verified.
- Require human review before acting on AI-extracted information.
- AI must not diagnose, decide emergency severity or autonomously dispatch responders.
- Never commit credentials, `.env` files, payment information or private student documents.
- Never put AWS credentials in browser code; use least-privilege IAM.

## Documentation

- [Runbook](docs/runbook.md)
- `docs/PROJECT_DIRECTION.md` — current approved scope and architecture.
- `docs/API_CONTRACT_V2.md` — proposed API/sync contract (team approval required).
- `docs/IMPLEMENTATION_PLAN_HYBRID.md` — phases, ownership and acceptance criteria.
- `docs/SECURITY_PRIVACY_THREAT_MODEL.md` — threats, controls and tests.
- `docs/TEAM_HANDOFF.md` — instructions for teammates and AI coding assistants.
- `docs/decisions-addendum-2026-12-17.md` — record of this scope change.
- [Day 1 environment checkpoint](docs/day1-environment-checkpoint.md)
- [Architecture](docs/architecture.md)
- [Privacy and safety](docs/privacy-and-safety.md)
- [Technical decisions](docs/decisions.md)
- [Member 1 progress](docs/progress/member1.md)
- [Member 2 progress](docs/progress/member2.md)
- [Member 3 progress](docs/progress/member3.md)
- [Member 4 progress](docs/progress/member4.md)