# WarmReach Technical Decisions

Record decisions affecting multiple members. Include date, status, reason, affected components and who agreed.

## 2026-12-17 — Initial technology direction

**Status: Proposed; confirm as a team.**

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

## 2026-12-17 — Member 1 and Member 3 coordination

Member 1 owns general backend/AWS integration. Member 3 owns Bedrock prompts, invocation and output validation. They will agree on the AI request/response schema and integrate together. Any redistribution must be mutually agreed and recorded here and in both progress logs.

## Decision template

### YYYY-MM-DD — Decision title

- **Status:** Proposed / Accepted / Rejected / Superseded
- **Decision:**
- **Reason:**
- **Affected files/components:**
- **Agreed by:**
- **Follow-up:**
