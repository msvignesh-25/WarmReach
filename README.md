# WarmReach

**Community-powered cold-wave assistance and resource coordination**

WarmReach is a hackathon prototype for coordinating assistance requests with relevant shelters, relief resources and community responders during severe cold conditions. It is an assistive coordination layer, not a replacement for emergency services, government agencies, medical professionals, shelters or NGOs.

## Current status — 17 December 2026

The initial repository commit has been pushed. Day 1 work is beginning with environment verification, agreement on the shared API contract, and a local Python request workflow. Planned features must not be described as completed.

## Proposed workflow

1. A volunteer submits an assistance request.
2. The backend validates and stores it.
3. If enabled, Amazon Bedrock extracts structured information from the report.
4. A human reviews extracted information.
5. The backend suggests a resource using need category, service area and availability.
6. An authorised responder updates request status.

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
    ├── api-contract.md
    ├── architecture.md
    ├── privacy-and-safety.md
    ├── decisions.md
    └── progress/
```

## Team ownership

| Member | Ownership |
|---|---|
| Member 1 | AWS, backend, deployment and integration |
| Member 2 | Frontend and user experience |
| Member 3 | Bedrock integration, prompts and AI output validation |
| Member 4 | Data model, matching, testing, documentation and submission |

Member 1 and Member 3 will coordinate closely on backend-to-Bedrock integration. Any redistribution must be agreed and recorded in `docs/decisions.md` and the relevant progress logs.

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
4. Check `docs/api-contract.md` and `docs/decisions.md` before changing shared interfaces.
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
- [Day 1 environment checkpoint](docs/day1-environment-checkpoint.md)
- [API contract](docs/api-contract.md)
- [Architecture](docs/architecture.md)
- [Privacy and safety](docs/privacy-and-safety.md)
- [Technical decisions](docs/decisions.md)
- [Member 1 progress](docs/progress/member1.md)
- [Member 2 progress](docs/progress/member2.md)
- [Member 3 progress](docs/progress/member3.md)
- [Member 4 progress](docs/progress/member4.md)
