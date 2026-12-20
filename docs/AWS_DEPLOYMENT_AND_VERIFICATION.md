# WarmReach AWS Deployment and Verification

This guide documents the reported WarmReach demo deployment in AWS Mumbai (`ap-south-1`) and provides repeatable setup, deployment, Cognito, API, and persistence checks. Use synthetic records only; this deployment is not production-ready.

## Deployment status

The deployment results supplied for this guide report CloudFormation stack `warmreach-demo` in `ap-south-1` updated to **`UPDATE_COMPLETE`** (with Lambda updated in place and Cognito User Pool + DynamoDB table retained), API base URL `https://1p0jmopdw3.execute-api.ap-south-1.amazonaws.com`, HTTP 200 for the frontend root and `/api/health`, and HTTP 401 for unauthenticated protected routes. Reported output identifiers are User Pool `ap-south-1_11aQpK4we`, app client `7ijfh60a8421r14riefsv2jb01`, and table `warmreach-demo-Records-1QANCO652B2J6`. Use current CloudFormation outputs as the source of truth. These results were supplied for handover; the repository contains no live AWS transcript proving current stack state.

Reported checks: volunteer and coordinator SRP authentication succeeded; volunteer create returned 201; volunteer list returned 403; coordinator list/get returned 200; status update returned 200. Request `387bf494-08c3-4223-840b-83d8bae14cb4` was reported as `PENDING_REVIEW` version/revision 1, then `REVIEWED` version/revision 2 after a consistent DynamoDB read. This is historical evidence, not a reusable fixture.

`GET /api/resources` serves static synthetic demo records from `backend/app/main.py`, not DynamoDB records or verified real-world availability. Browser-based Cognito login/token lifecycle, deployed offline persistence and sync recovery, live invalid/expired JWT checks, broader CORS/security checks, operational CloudWatch review, and production hardening remain unverified. The Node tests call the API directly and do not test browser authentication.

## Architecture and access

[`infrastructure/template.yaml`](../infrastructure/template.yaml) routes `/` and `/{proxy+}` through API Gateway to Lambda. [`backend/lambda_handler.py`](../backend/lambda_handler.py) serves the built PWA from that same origin and strips `/api` before forwarding API paths to FastAPI. Leave `VITE_API_BASE` unset for deployed same-origin requests. Lambda uses Python 3.12 and `lambda_handler.handler`.

The template configures Cognito issuer, JWKS URL, app client ID, and DynamoDB table. Note: `infrastructure/template.yaml` sets `FRONTEND_ORIGIN: ''` and does **not** define HTTP API `CorsConfiguration` (the PWA is served same-origin from Lambda/API Gateway, so cross-origin CORS is not required in the default deployment; `backend/app/main.py` falls back to `http://localhost:5173` only if `FRONTEND_ORIGIN` is unset). Backend validation checks JWT signature, exact issuer, expiration, subject, `token_use=access`, and Cognito `client_id`; role authorization reads verified `cognito:groups`. Roles are `volunteer` and `coordinator`; client headers or request fields cannot grant roles. ID tokens are rejected for API access.

| Endpoint | Access |
|---|---|
| `GET /health` | Public |
| `GET /resources` | Public; static synthetic data |
| `POST /assistance-requests` | Volunteer, Coordinator |
| `POST /v1/sync/events` | Volunteer, Coordinator |
| `GET /assistance-requests` | Coordinator |
| `GET /assistance-requests/{request_id}` | Coordinator |
| `PATCH /assistance-requests/{request_id}/status` | Coordinator |

Missing or invalid credentials return 401; valid credentials without permission return 403. Status changes use `expected_version`; stale versions return 409. Successful changes increment API `version` and DynamoDB `revision` together. DynamoDB report, receipt and audit writes use transactions; `/resources` is not backed by DynamoDB.

## Prerequisites and account safety

Install AWS CLI v2, AWS SAM CLI, Python 3.12, Node.js/npm (current repo setup uses Node.js 24), and Git. Use an approved IAM deployment identity, not root credentials. The supplied deployment report says an IAM user/group with custom `WarmReach-SAM-Deployment` policy was used; that policy is not included in this repository, so inspect it in IAM before reuse.

The SAM function has no explicit `Role`, so SAM generates the Lambda execution role with declared table-scoped DynamoDB permissions and logging access. The deployer separately needs CloudFormation/SAM, S3 artifact access, service deployment permissions, and scoped IAM role create/update/pass permissions. Constrain `iam:PassRole` to the generated role and `lambda.amazonaws.com`. The execution role is for the running Lambda; it is not the deployer identity.

```powershell
$env:AWS_PROFILE = '<approved-profile-name>'
$Region = 'ap-south-1'
$StackName = 'warmreach-demo'
aws sts get-caller-identity
aws configure get region --profile $env:AWS_PROFILE
# For an IAM Identity Center profile:
aws sso login --profile $env:AWS_PROFILE
```

Review account, region, free-tier eligibility, resources, budgets and billing first. Budget alerts notify but do not cap costs. Never place AWS credentials in source, command literals, chat or logs.

## Build and deploy

Run at repository root. The build steps do not create AWS resources:

```powershell
Push-Location frontend
npm ci
npm run build
Pop-Location
python infrastructure\package_release.py
sam validate --lint --template-file infrastructure\template.yaml
sam build --template-file infrastructure\template.yaml
```

`npm ci` installs locked packages; `npm run build` type-checks/builds the PWA. The release script packages PWA assets and Linux-compatible CPython 3.12 x86-64 dependencies in `build/warmreach.zip`. SAM validation/lint checks the template; `sam build` prepares `.aws-sam/build/template.yaml`.

### Deployment procedure reported as completed

```powershell
sam validate --lint --template-file infrastructure\template.yaml
python infrastructure\package_release.py
sam build --template-file infrastructure\template.yaml
sam package `
  --template-file .aws-sam/build/template.yaml `
  --resolve-s3 `
  --region ap-south-1 `
  --output-template-file packaged-template.yaml
```

The supplied report says a CloudFormation change set was created, reviewed, and executed. A change set previews planned resource changes; review additions, replacements, IAM changes and deletions before execution. The historical ARN is deployment-specific and omitted. The report says this stack waiter completed:

```powershell
aws cloudformation wait stack-create-complete `
  --stack-name warmreach-demo `
  --region ap-south-1
```

The waiter verifies CloudFormation creation completion, not application behavior.

### Reusable deployment

For a fresh checkout where this stack does not already exist, after building and reviewing account/region:

```powershell
sam deploy `
  --template-file .aws-sam/build/template.yaml `
  --stack-name $StackName `
  --region $Region `
  --resolve-s3 `
  --capabilities CAPABILITY_IAM `
  --confirm-changeset
```

SAM uploads artifacts to S3. `--resolve-s3` creates or uses a SAM-managed artifact bucket and may require bucket creation and object permissions. A pre-created approved bucket can be specified with `--s3-bucket <bucket-name>` instead, with access scoped to that bucket. The reported `warmreach-demo` stack exists; running this command now would update it, not create a new stack. Review the change set before confirming.

Retrieve actual output values:

```powershell
aws cloudformation describe-stacks `
  --stack-name $StackName `
  --region $Region `
  --query 'Stacks[0].{Status:StackStatus,Outputs:Outputs}'
```

Expected outputs: `BaseUrl`, `UserPoolId`, `AppClientId`, `TableName`, `LogGroup`. The template creates an admin-only pool but does not create users.

## Cognito synthetic users

The template requires passwords at least 16 characters with upper/lowercase, number and symbol. MFA is off; the app client has no generated secret and allows SRP and refresh-token auth. These are demo settings, not production recommendations.

If users do not already exist, create them and assign separate groups. Skip create commands for existing users and verify group membership instead.

```powershell
$UserPoolId = aws cloudformation describe-stacks --stack-name $StackName --region $Region --query "Stacks[0].Outputs[?OutputKey=='UserPoolId'].OutputValue | [0]" --output text
aws cognito-idp admin-create-user --user-pool-id $UserPoolId --username warmreach-volunteer-demo --message-action SUPPRESS --region $Region
aws cognito-idp admin-create-user --user-pool-id $UserPoolId --username warmreach-coordinator-demo --message-action SUPPRESS --region $Region
aws cognito-idp admin-add-user-to-group --user-pool-id $UserPoolId --username warmreach-volunteer-demo --group-name volunteer --region $Region
aws cognito-idp admin-add-user-to-group --user-pool-id $UserPoolId --username warmreach-coordinator-demo --group-name coordinator --region $Region
```

Set permanent passwords in a private interactive PowerShell session. This avoids literal password history, but the CLI receives the expanded value as a process argument; do not enable shell transcripts/tracing or use a shared machine.

```powershell
$secure = Read-Host 'Volunteer permanent password' -AsSecureString
$env:WR_VOLUNTEER_PASSWORD = [System.Net.NetworkCredential]::new('', $secure).Password
aws cognito-idp admin-set-user-password --user-pool-id $UserPoolId --username warmreach-volunteer-demo --password $env:WR_VOLUNTEER_PASSWORD --permanent --region $Region
Remove-Variable secure
$secure = Read-Host 'Coordinator permanent password' -AsSecureString
$env:WR_COORDINATOR_PASSWORD = [System.Net.NetworkCredential]::new('', $secure).Password
aws cognito-idp admin-set-user-password --user-pool-id $UserPoolId --username warmreach-coordinator-demo --password $env:WR_COORDINATOR_PASSWORD --permanent --region $Region
Remove-Variable secure
```

The test client reads those environment variables for SRP. Never save passwords in source, chat, or command literals.

## API and Cognito smoke tests

```powershell
$BaseUrl = aws cloudformation describe-stacks --stack-name $StackName --region $Region --query "Stacks[0].Outputs[?OutputKey=='BaseUrl'].OutputValue | [0]" --output text
Invoke-WebRequest -Uri $BaseUrl -Method Get
Invoke-RestMethod -Uri "$BaseUrl/api/health" -Method Get
Invoke-RestMethod -Uri "$BaseUrl/api/resources" -Method Get
```

Expected: frontend HTML 200; health JSON `healthy` / `WarmReach API`; resources returns synthetic records with `is_demo_data: true`. Anonymous protected listing returns 401.

Actual SRP script: [`tools/cognito-smoke-test/smoke-test.mjs`](../tools/cognito-smoke-test/smoke-test.mjs). Dependency is `amazon-cognito-identity-js` in the adjacent `package.json`:

```powershell
Push-Location tools\cognito-smoke-test
npm ci
node .\smoke-test.mjs
Pop-Location
```

Do not use `npm test`; the package test script is a placeholder that exits unsuccessfully. The script authenticates both hardcoded synthetic usernames, keeps access tokens in memory, tests volunteer create (201), volunteer list denial (403), coordinator list (200) and retrieval (200). Verify its hardcoded pool/client/API values against current stack outputs after redeployment. It does not print tokens. `status-test.mjs` uses one hardcoded historical request and assumes version 1/PENDING_REVIEW; it is no longer repeatable after that record advances. Do not reset/overwrite it just to rerun the test.

## Cloud sync, status and persistence verification

[`infrastructure/verify_cloud.py`](../infrastructure/verify_cloud.py) creates a fresh sync event and checks anonymous access, volunteer restrictions, idempotent retry, coordinator update/version conflicts, DynamoDB audit persistence, and CloudWatch markers. It prompts for access tokens without echoing them but does not perform SRP login; obtain short-lived Cognito **access tokens** through an approved private SRP client. Never save tokens in command history/files/logs.

```powershell
python -m venv .venv-cloud-check
.\.venv-cloud-check\Scripts\Activate.ps1
python -m pip install -r tests\reliability\requirements.txt
python infrastructure\verify_cloud.py --stack $StackName --region $Region
```

Expected: anonymous list/sync 401; volunteer list/status 403; new event 201; identical retry 200; coordinator read/update 200; stale update 409. The verifier reads the audit row consistently and checks `sync_accepted`, `sync_duplicate`, `status_changed` logs. It leaves synthetic data in DynamoDB. Run on an isolated stack because unrelated traffic can affect the log-marker window.

For independent record inspection, use a JSON key file rather than inline JSON in PowerShell:

```powershell
$TableName = aws cloudformation describe-stacks --stack-name $StackName --region $Region --query "Stacks[0].Outputs[?OutputKey=='TableName'].OutputValue | [0]" --output text
$RequestId = '<request-id-from-this-test>'
$keyPath = Join-Path $env:TEMP 'ddb-key.json'
Set-Content -LiteralPath $keyPath -Value (@{pk = @{S = "report:$RequestId"}} | ConvertTo-Json -Depth 4) -NoNewline
aws dynamodb get-item --table-name $TableName --key "file://$keyPath" --consistent-read --region $Region
Remove-Item -LiteralPath $keyPath
```

`Item.body.S` contains the report JSON; `Item.revision.N` is the stored DynamoDB revision. A new report is expected at PENDING_REVIEW/version 1/revision 1; after successful review it should be REVIEWED/version 2/revision 2. Use the fresh request ID, not the historical ID above.

## Remaining live acceptance tests (current release)

Earlier authenticated Cognito and offline-sync checks ran against the previous deployment. The newly deployed recovery and reconciliation workflows still require live AWS acceptance testing against `warmreach-demo`:

1. Verify volunteer and coordinator authentication against the current deployment.
2. Verify role-based access restrictions (`401` anonymous, `403` volunteer on coordinator routes).
3. Test concurrent allocation against the live backend and verify inventory cannot be oversubscribed.
4. Test `POST /tasks/{task_id}/recovery` and verify reserved inventory is released to `available_quantity`.
5. Test `POST /tasks/{task_id}/reconciliation` with returned and lost quantities.
6. Verify invalid and stale (`expected_version`) operations return `409` without corrupting records.
7. Verify audit records and DynamoDB consistency.
8. Re-test offline synchronization against the current deployed release.

## Limitations, costs, and cleanup

The browser's Cognito login/token lifecycle and role workflows have not been tested end-to-end. Deployed offline browser persistence/sync restoration, live expired/invalid token rejection, broad CORS/security, CloudWatch operational monitoring, and production hardening remain pending. The resource endpoint is static demo data. These checks do not constitute a security audit or production readiness.

Possible charges include API Gateway, Lambda, DynamoDB on-demand requests/storage, Cognito, CloudWatch Logs and S3 artifacts. Exact cost depends on account, region and use. The log group retention is seven days. In `infrastructure/template.yaml`, both the Cognito User Pool (`Pool`) and DynamoDB table (`Records`) now declare `DeletionPolicy: Retain` and `UpdateReplacePolicy: Retain`; the CloudWatch log group (`AuditLogs`) does **not** have a retain policy. Stack deletion will therefore retain test records and user identities while removing the API/Lambda/log group. Inspect the managed artifact bucket separately; do not delete shared artifacts/buckets without checking ownership and retention. This guide intentionally does not automate stack deletion.

After testing, clear local credentials and temporary files:

```powershell
Remove-Item Env:WR_VOLUNTEER_PASSWORD -ErrorAction SilentlyContinue
Remove-Item Env:WR_COORDINATOR_PASSWORD -ErrorAction SilentlyContinue
Remove-Item Env:AWS_PROFILE -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $keyPath -ErrorAction SilentlyContinue
Deactivate
```

Remove `.venv-cloud-check` when no longer needed, clear copied tokens from clipboard/history, and close the private terminal. Never commit `.env`, credentials, password files, tokens, or AWS credential files.
