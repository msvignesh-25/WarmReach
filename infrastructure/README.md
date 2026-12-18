# Cloud rehearsal

The SAM template is a proposed deployment path. No AWS environment was provisioned.
The local test suite uses Moto DynamoDB, a simulated JWKS lookup and an HTTP
API v2 event through Mangum. These do not validate deployed IAM or billing.

Before deploying, confirm the team account, region, credits, spending controls
and cleanup owner. Review the template and IAM change set. Supply a Cognito
pool in that region with volunteer and coordinator groups, an app client ID
and the exact HTTPS frontend origin without a trailing slash. Do not use the
local launcher or a shared signing secret in Lambda.

From the repo root with SAM CLI and a Linux-compatible Python build environment:

```sh
sam validate --lint --template-file infrastructure/template.yaml
sam build --use-container --template-file infrastructure/template.yaml
sam deploy --guided --confirm-changeset
```

Build for Python 3.12 on Linux to package the cryptography dependency. Stop at
the change set until approved. The template creates an HTTP API, a Lambda
function, an execution role, a DynamoDB table and a seven-day log group.
The function uses the table directly. Gateway throttling is configured.
Check the generated role and permissions, including transaction writes and
CloudWatch delivery, against your team policies.

Use the BaseUrl output as VITE_API_BASE before running npm run build in
frontend. Serve dist at the root of the approved HTTPS origin. Enter a short-lived
test access token in the sign-in field. Switching views does not change verified
roles in this mode. Keep tokens out of screenshots, storage and logs.

Verify health, anonymous denial, a volunteer sync, replay, coordinator review,
stale update rejection, audit persistence and CloudWatch receipt counts. Verify
that a browser refresh offline retains only the synthetic data expected. Review
actual costs. Export approved evidence and remove the disposable stack after
team sign-off. Table deletion removes its test records. The pool and frontend
are managed separately.
