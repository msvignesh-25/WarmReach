# WarmReach

**Community-powered cold-wave assistance and resource coordination**

> Connect assistance requests with relevant shelters, relief resources and community responders.

WarmReach is a hackathon prototype exploring how a simple digital coordination layer could help volunteers and community organisations organise assistance during severe cold conditions.

The project is intended to support coordination. It does **not** replace emergency services, government agencies, medical professionals, shelters or established NGOs.

## Project status

**Status:** Hackathon project — development starts during the official event window.

This README will be updated as features are implemented. Planned features must not be described as completed functionality.

## The problem

During severe cold conditions, people experiencing homelessness, older adults, outdoor workers, migrants and other vulnerable groups may need access to temporary shelter, blankets, warm clothing, food or assistance. Information about requests and available resources can be fragmented across volunteers and organisations.

WarmReach explores a way to record assistance requests, display available resources and help authorised responders coordinate follow-up.

## Proposed workflow

1. A volunteer submits an assistance request through the mobile-friendly web application.
2. The backend validates and stores the request.
3. If the AI feature is available, Amazon Bedrock helps interpret the report and extract structured information.
4. A human reviews the extracted information before it is used.
5. The backend suggests a relevant resource using availability and service-area information.
6. An authorised responder updates the request status.
7. The dashboard displays the request lifecycle.

## Intended users

- Community volunteers
- Shelter or relief-resource operators
- Authorised coordinators and administrators

## Planned technical stack

The team will keep the implementation focused and use the following proposed stack. The README must be updated if the implemented stack changes.

| Layer | Proposed technology | Responsibility |
|---|---|---|
| Frontend | React, Vite, TypeScript | Responsive web application |
| Backend | Python on AWS Lambda | Request processing and matching integration |
| API | Amazon API Gateway HTTP API | HTTPS endpoints |
| Database | Amazon DynamoDB | Requests, resources and status records |
| AI | Amazon Bedrock | Optional report interpretation and structured extraction |
| Hosting | AWS Amplify Hosting | Frontend hosting and deployment |
| Monitoring | Amazon CloudWatch | Logs and troubleshooting |
| Permissions | AWS IAM | Least-privilege access |
| Optional authentication | Amazon Cognito | User authentication and role-aware access |
| Optional file storage | Amazon S3 | Approved, non-sensitive files |

Docker may be used for local development or testing. The proposed deployed application is serverless; Docker is not a required production hosting layer.

## Repository layout

```text
WarmReach/
├── frontend/              # React application
├── backend/               # Python backend and Lambda handlers
├── ai/                    # Bedrock prompts and output schemas
├── infrastructure/        # Deployment definitions and infrastructure notes
├── sample-data/           # Synthetic demonstration records only
├── tests/                 # Automated tests
└── docs/                   # Runbook, architecture, API contract and progress
```

See the documentation under [`docs/`](docs/) before changing shared interfaces or architecture.

## Getting started

The exact setup and deployment steps will be added as the implementation is established.

### Prerequisites

- Git
- Node.js LTS and npm
- Python version supported by the selected AWS Lambda runtime
- Visual Studio Code or another code editor
- AWS account access for the deployment operator
- Docker Desktop / Docker Engine (optional)
- AWS CLI v2 and AWS SAM CLI (only if selected for deployment)

### Local development

Setup instructions for the frontend and backend will be added to their respective folders once the team has selected and implemented the project structure.

Do not place AWS credentials in source code, frontend environment variables, or GitHub. Never commit `.env` files or access keys.

## Team responsibilities

| Member | Ownership |
|---|---|
| Member 1 | AWS, backend, deployment and integration |
| Member 2 | Frontend and user experience |
| Member 3 | Bedrock integration and AI output validation |
| Member 4 | Data model, matching, testing, documentation and submission |

Ownership does not mean members work in isolation. Shared interfaces must be agreed and documented.

## Team collaboration workflow

To reduce integration problems and accidental overwrites, every member must follow this workflow.

### Before starting a task

1. Open the local repository.
2. Check that the current branch is correct.
3. Pull the latest shared changes.
4. Read `README.md` and the relevant sections of `docs/runbook.md`.
5. Read the progress files for the members whose work affects your task.
6. Check `docs/decisions.md` and `docs/api-contract.md` for current agreements.
7. If the planned work conflicts with an existing implementation or decision, discuss it with the affected member before changing code.

```bash
git status
git pull --rebase origin main
```

If Git reports local uncommitted changes, do not blindly pull or overwrite files. Inspect the changes and commit, stash or resolve them safely first.

### While working

- Work mainly within your assigned ownership area.
- Do not silently change shared API formats, database fields, environment variable names or deployment configuration.
- Discuss cross-member changes before implementing them.
- Keep changes small and commit related work together.
- Never commit credentials, private student documents or real vulnerable-person data.

### After completing a task

1. Test the change.
2. Update your own file under `docs/progress/`.
3. Record what changed, the files affected, how it was tested, the commit identifier if available, and any remaining blockers.
4. Update shared architecture/API/decision documents if the implementation genuinely changed.
5. Commit and push your changes.
6. Tell the team what is ready and what other members need to know.

Example commit messages:

```bash
feat: add assistance request form
feat: implement request creation lambda
feat: add Bedrock report extraction
test: add resource matching scenarios
docs: record backend integration progress
fix: validate request status transitions
```

### Progress-log format

Each member should append dated entries to their own progress file. Be factual: distinguish completed, in-progress and blocked work.

```markdown
## YYYY-MM-DD — Member N

### Completed
- What was implemented.
- Files or components changed.

### Verification
- Commands/tests performed.
- Actual result.

### In progress
- Work not yet complete.

### Blockers / decisions needed
- What is blocked.
- Who needs to coordinate.

### Handoff to the team
- What other members can now use.
- Any API, schema or configuration changes.
```

Do not write that a feature is complete merely because code was written. Record it as complete only after it has been tested to the extent stated.

## Development and data safety

- Use synthetic demonstration records unless a real organisation has explicitly authorised its data.
- Clearly label sample records as `DEMO DATA`.
- Do not expose names, phone numbers, photographs or precise locations of vulnerable people.
- Do not claim that a shelter has confirmed availability unless that information has actually been verified.
- Human review must precede action on AI-extracted information.
- AI must not diagnose medical conditions, decide emergency severity or autonomously dispatch responders.
- Do not claim real-world partnerships or operational impact without evidence.
- Keep S3 buckets private unless there is a documented reason otherwise.
- Apply least-privilege IAM permissions.
- Do not put AWS credentials in browser code.

## Environment variables and secrets

Use `.env.example` to document required variable names with placeholder values only.

Never commit:
- `.env` files containing real values
- AWS access keys or secret keys
- Passwords or MFA recovery codes
- Payment information
- Private student verification documents
- Personal information about vulnerable people

If a secret is accidentally pushed, revoke or rotate it immediately. Removing it in a later commit does not make the exposed secret safe.

## Testing

Tests will cover the implemented behaviour, including:

- Request validation and storage
- Resource availability and matching
- Missing or invalid fields
- No matching resource
- Zero available capacity
- Duplicate submissions
- Request status transitions
- Bedrock output validation and fallback behaviour, if implemented
- Access control, if authentication is implemented

Test instructions and current coverage will be recorded under `tests/` and in the relevant progress logs.

## AWS deployment

The team intends to demonstrate actual AWS usage, not just list AWS services in the architecture.

The final documentation will identify:
- AWS services actually deployed
- What each service does
- The deployed frontend/API entry points, where safe to share
- How the application was tested
- Any cost, availability or implementation limitations

Do not publish account IDs, credentials, private console details or billing-sensitive information.

## Current limitations

This is a time-limited hackathon prototype. Unless subsequently implemented and verified, do not assume it provides:

- Live shelter capacity or real-time resource availability
- Verified emergency dispatch
- Medical assessment or diagnosis
- Guaranteed response from a volunteer or organisation
- Production-grade identity verification
- A live weather or government-alert feed

The application must clearly distinguish demonstration data from verified operational information.

## Team documentation

- [Execution runbook](docs/runbook.md)
- [Architecture](docs/architecture.md)
- [API contract](docs/api-contract.md)
- [Privacy and safety](docs/privacy-and-safety.md)
- [Technical decisions](docs/decisions.md)
- [Member 1 progress](docs/progress/member1.md)
- [Member 2 progress](docs/progress/member2.md)
- [Member 3 progress](docs/progress/member3.md)
- [Member 4 progress](docs/progress/member4.md)

Some of these documents may initially contain templates or placeholders. Update them as work is completed.

## Credits

Add credits for all third-party libraries, frameworks, models, datasets, APIs, assets and AI coding tools used by the team. Follow their licences and the hackathon rules.

## Team

| Role | Member |
|---|---|
| Member 1 — AWS / Backend / Integration | To be added |
| Member 2 — Frontend / UX | To be added |
| Member 3 — Bedrock / AI | To be added |
| Member 4 — Data / Matching / QA / Submission | To be added |

---

**WarmReach — a prototype for coordinating winter assistance through community resources.**
