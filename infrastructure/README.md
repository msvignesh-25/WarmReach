# WarmReach AWS release

## Status and scope

The checks on main build a Linux x86-64 Python 3.12 ZIP, lint the SAM template
and invoke the unpacked Lambda with synthetic HTTP API v2 events in a clean
Linux process. A supplied deployment report records a live demo stack in `ap-south-1`; detailed outcomes and repeatable checks are in the [deployment and verification guide](../docs/AWS_DEPLOYMENT_AND_VERIFICATION.md). This is not a production-readiness claim.

The stack provisions an HTTP API, Lambda, a DynamoDB table, an admin-only
Cognito user pool with volunteer and coordinator groups, a public app client,
a function execution role and a seven-day CloudWatch log group. UI assets and
API routes share the HTTPS gateway. The original backend paths remain available
alongside /api. The local demo session issuer is excluded. Browser tokens stay
in memory and must be supplied by an authorised test user.

## Preflight

Use the approved team account and region. Review credits, current costs,
budget notifications, IAM permissions and cleanup ownership before execution.
A budget alert does not cap spending. Check the region and account against the
team record. Never commit a profile, JWT, access key or credential export.
This template creates a new user pool. Do not update an existing stack with
different identity or storage resources without reviewing the change set.

## Build and review

From the repo root with Node 24, Python 3.12 and AWS SAM CLI installed, leave
VITE_API_BASE unset. The built PWA will call the same-origin /api routes.

```sh
cd frontend
npm ci
npm run build
cd ..
python infrastructure/package_release.py
sam validate --lint --template-file infrastructure/template.yaml
sam deploy --template-file infrastructure/template.yaml --stack-name warmreach-demo --region REGION --resolve-s3 --capabilities CAPABILITY_IAM --confirm-changeset
```

Replace REGION with the confirmed region. Artifact staging can create a
SAM-managed bucket and incur costs. Review additions, role policies,
public endpoints and any replacement or deletion before executing. The
BaseUrl output serves the PWA. Do not expose backend.demo on the internet.

## Live acceptance

See [AWS deployment and verification](../docs/AWS_DEPLOYMENT_AND_VERIFICATION.md) for reported live results, user setup, API/RBAC checks, DynamoDB verification, and remaining limitations.

Provision two synthetic test users in the stack's Cognito pool with separate
group memberships. Obtain short-lived access tokens via the pool's SRP client
using approved sign-in tooling. Do not use ID tokens or paste tokens into chat.
Run this from a private interactive terminal with the same AWS profile.

```sh
python -m pip install -r tests/reliability/requirements.txt
python infrastructure/verify_cloud.py --stack warmreach-demo --region REGION
```

The verifier checks the gateway endpoint against the stack, reads the two
tokens without echoing them, and creates one synthetic report. It checks
anonymous rejection, replay, volunteer restrictions, coordinator review and
stale writes. It then reads the version 2 audit item and looks for activity
in CloudWatch during the test window. Log markers are window-wide, so use an
isolated stack. The script leaves the synthetic record for review. It does
not publish credentials, change account settings or remove cloud resources.

For browser acceptance, open BaseUrl, sign in as volunteer, create a pending
report offline and reload. Reconnect and sign in again if needed, then confirm
the report syncs. Use a separate coordinator profile to review it. Capture only
redacted evidence. Verify current charges and remove the disposable stack and
staged artifacts after team sign-off. Deleting the stack can delete test data
and identities. Check retained service resources separately.
