# WarmReach

## Current Project Direction — 17 December 2026

Before starting any implementation, read:

1. TEAM_HANDOFF.md
2. PROJECT_DIRECTION.md
3. API_CONTRACT_V2.md
4. IMPLEMENTATION_PLAN_HYBRID.md
5. SECURITY_PRIVACY_THREAT_MODEL.md
6. decisions.md

The current project is a hybrid offline-first volunteer coordination
prototype with networking resilience and cloud security as major
engineering components.

Bedrock AI is optional and deferred until the core system works.

The existing FastAPI implementation must remain functional while
the offline synchronisation workflow is developed.

## Four-person AWS hackathon execution runbook

**Proposed project title:** **WarmReach --- Community-Powered Cold-Wave
Assistance and Resource Coordination**

**Tagline:** Connect people who need help during severe cold conditions
with nearby, verified shelters, relief resources and community
responders.

**Hackathon window:** 17--20 December 2026\
**Team size:** 4 members\
**Primary build approach:** React Progressive Web App + Python
serverless backend on AWS\
**Important:** This is a proposed project plan. The team must agree to
the idea before implementation. Do not begin building the hackathon
project before the official opening time.

------------------------------------------------------------------------

# 0. READ THIS FIRST --- TEAM SETUP GATE

This document is designed to be uploaded into an AI assistant and
followed step by step. The AI assistant helping the team must:

1.  Walk the team through one section at a time. Do not dump every
    command at once.
2.  Ask each member to confirm the relevant checklist item before moving
    forward.
3.  If a member says they have not completed a step, give the full
    procedure in this document and help them complete it.
4.  Distinguish **AWS Builder Center**, **AWS Builder ID**, and an **AWS
    account**. They are related but are not the same thing.
5.  Never assume that student verification, AWS account creation,
    hackathon registration, or promotional-credit activation has
    succeeded. Ask the member to verify the visible status.
6.  Never ask anyone to paste passwords, MFA codes, access keys, secret
    keys, payment-card details, identity documents, or private student
    documents into the AI chat.
7.  Never claim that an AWS Budget is a hard spending cap. Budgets and
    alerts can be delayed and do not automatically stop all charges.
8.  Do not create AWS resources until the team has checked billing,
    credits, budget alerts, region, and the expected cost of the
    service.
9.  Do not invent console buttons, account entitlements, credit
    balances, API results, or service availability. If the AWS console
    differs from this guide, inspect the current screen and use the
    current AWS documentation.
10. Keep the build small enough to finish in four days. Prioritise one
    complete, deployed end-to-end workflow over a large collection of
    unfinished features.

## 0.1 Team-wide preflight checklist

Each of the four members must complete the following independently,
unless an item explicitly says it belongs to the shared project account.

  ---------------------------------------------------------------------------
  Check           Member 1       Member 2       Member 3       Member 4
  --------------- -------------- -------------- -------------- --------------
  WeMakeDevs      \[ \]          \[ \]          \[ \]          \[ \]
  account created                                              
  and signed in                                                

  Registered for  \[ \]          \[ \]          \[ \]          \[ \]
  this hackathon                                               
  individually                                                 

  AWS Builder     \[ \]          \[ \]          \[ \]          \[ \]
  Center account                                               
  / Builder ID                                                 
  works                                                        

  Student status  \[ \]          \[ \]          \[ \]          \[ \]
  shows                                                        
  **Verified** in                                              
  Builder Center                                               

  AWS account     \[ \]          \[ \]          \[ \]          \[ \]
  created and                                                  
  sign-in works                                                
  (if member                                                   
  needs their own                                              
  account)                                                     

  AWS billing     \[ \]          \[ \]          \[ \]          \[ \]
  page opened and                                              
  understood                                                   

  Zero-spend      \[ \]          \[ \]          \[ \]          \[ \]
  budget created                                               
  and email alert                                              
  configured on                                                
  the AWS account                                              
  they will use                                                

  Promotional     \[ \]          \[ \]          \[ \]          \[ \]
  credits checked                                              
  in AWS Billing                                               
  / AWS Settings                                               

  Git installed   \[ \]          \[ \]          \[ \]          \[ \]
  and GitHub                                                   
  access works                                                 

  VS Code and     \[ \]          \[ \]          \[ \]          \[ \]
  required                                                     
  language                                                     
  runtimes                                                     
  installed                                                    

  Docker Desktop  \[ \]          \[ \]          \[ \]          \[ \]
  installed and                                                
  tested                                                       
  (recommended,                                                
  not mandatory)                                               
  ---------------------------------------------------------------------------

**Shared account decision:** Decide which AWS account will own the
hackathon deployment. Prefer one clearly identified account controlled
by the team's designated AWS account owner. Do not share the root
password. Other members should receive only the minimum access needed
through an IAM Identity Center/IAM role arrangement that the account
owner configures. If the team cannot safely configure multi-user access
in time, the account owner can perform deployment actions while other
members work locally and submit code through GitHub. Do not share root
credentials or long-lived access keys in chat.

**One AWS account is enough for the MVP.** All four members do not need
to create separate AWS accounts just to contribute to the same GitHub
repository. Each member should still complete their own Builder
Center/student verification and hackathon registration if required by
the event.

## 0.2 Stop/go gate

Do not start creating application resources until the account owner can
answer all of these:

-   [ ] I can sign in to the **AWS Management Console**.
-   [ ] I know which AWS account and region we are using.
-   [ ] I can see the current credit balance or can confirm that no
    promotional credit is currently visible.
-   [ ] I have created a zero-spend budget and added an email address
    for alerts.
-   [ ] I understand that a budget alert is not a hard spending limit.
-   [ ] I have enabled Free Tier usage alerts where available.
-   [ ] I have checked whether the Bedrock model we intend to use is
    available and callable in our selected region.
-   [ ] I have not created expensive or unnecessary resources while
    testing.

If any of these are unchecked, resolve them before deployment.

------------------------------------------------------------------------

# 1. ACCOUNTS: WHAT EACH WEBSITE IS FOR

These are separate services and must not be confused.

  -----------------------------------------------------------------------
  Service / website       What it is              What we use it for
  ----------------------- ----------------------- -----------------------
  **WeMakeDevs hackathon  Event organiser's       Hackathon registration,
  website**               website                 team formation/check-in
                                                  if required, rules,
                                                  final submission form

  **AWS Builder Center**  AWS developer community Builder profile,
                          and student-rewards     student verification
                          portal                  through SheerID,
                                                  learning/community
                                                  activities and student
                                                  rewards

  **AWS Builder ID**      A sign-in identity used Signing in to Builder
                          for AWS Builder Center  Center; it is not
                          and certain AWS         itself an AWS cloud
                          experiences             account

  **AWS account / AWS     The actual cloud        Amplify, API Gateway,
  Management Console**    account where AWS       Lambda, DynamoDB,
                          resources are created   Bedrock, Cognito, S3,
                          and billed              CloudWatch, IAM and
                                                  billing

  **GitHub**              Code hosting and        Shared source
                          collaboration platform  repository, issues,
                                                  pull requests, commit
                                                  history and README

  **YouTube**             Video hosting platform  Public or unlisted demo
                                                  video (maximum three
                                                  minutes, according to
                                                  event rules)
  -----------------------------------------------------------------------

**Critical distinction:** Being verified as a student in AWS Builder
Center does not automatically create an AWS cloud account, and creating
an AWS cloud account does not automatically verify student status in
Builder Center. Promotional credits shown in Builder Center, an event
announcement, an email, or a rewards page are not proof that the credits
have been applied to the AWS account being used. Verify the balance in
the actual AWS billing view.

------------------------------------------------------------------------

# 2. BUILDER CENTER STUDENT VERIFICATION --- EACH MEMBER

Each team member must check their own Builder Center status.

## 2.1 Open the correct website

1.  Open [AWS Builder Center](https://builder.aws.com/).
2.  Select **Sign in**.
3.  Sign in using an existing AWS Builder ID, or create one if you do
    not have one.
4.  A personal email address is sensible for the Builder ID so that you
    retain access after graduation. If the verification process asks for
    a university email, provide the university email for that
    verification step.
5.  Do not create multiple Builder IDs unless AWS support specifically
    tells you to.

## 2.2 Verify student status

1.  Open your Builder Center profile.
2.  Look for **Edit profile**, **Student details**, or the **Student
    verification** link. The wording or placement may change.
3.  Select **Start verification** / **Verify student status**.
4.  The process is handled through **SheerID**, AWS's
    student-verification partner.
5.  Select the correct country and institution.
6.  Enter your legal name and enrolment details exactly as they appear
    in your official university records.
7.  Use your current student email if requested or available.
8.  If automatic verification does not work, upload only the documents
    requested by SheerID. Possible proof may include a current student
    ID, enrolment letter, current class schedule, or other accepted
    proof of current enrolment.
9.  Submit the verification.
10. Return to Builder Center and check the Student details area for an
    explicit **Verified** status.

Do not upload identity or university documents to the team GitHub
repository or paste them into an AI chat.

## 2.3 Complete the Builder Center profile

If required for the student welcome reward:

1.  Add a profile photo.
2.  Complete the About section.
3.  Save the profile.
4.  Check the Rewards area for any reward that is actually available to
    your account.

Student verification and completion of the profile may unlock Builder
Center rewards. Reward availability and redemption conditions can
change. Do not assume a reward is cash or that it is automatically an
AWS cloud credit.

## 2.4 If verification is pending or rejected

-   If SheerID requests additional proof, submit a clear and current
    document through the official SheerID flow.
-   AWS's Builder Center FAQ says many verifications finish in minutes,
    while cases requiring documents can take longer (often 24--48
    hours).
-   If the institution is not listed, the document is unclear, or the
    enrolment details do not match, follow the SheerID support path.
-   A pending verification is not the same as a verified status. Record
    it as **Pending**, not **Complete**.

**Member confirmation:** Each person should tell the team only one of:
`Verified`, `Pending`, or `Not started`. Do not share private documents
or verification reference numbers in the group chat.

------------------------------------------------------------------------

# 3. CREATE AN AWS CLOUD ACCOUNT --- ACCOUNT OWNER

This section is for the member who will own the AWS deployment account.
Other members do not need separate cloud accounts for the project.

## 3.1 Before signing up

Have the following ready:

-   A working email address that the account owner controls long term.
-   A strong, unique password.
-   A phone number for verification.
-   Accurate billing/contact details.
-   A valid payment method if AWS requires one for the selected sign-up
    route.
-   Access to the email and phone during account creation.

AWS may ask for a payment card to verify the account. A payment method
being on file does not mean the account is free of charge. Promotional
credits and Free Tier offers have eligibility, service, region,
duration, and other terms.

## 3.2 Create the account

1.  Go to the official [AWS account sign-up
    page](https://aws.amazon.com/).
2.  Choose the option to create an AWS account. Use the current AWS
    sign-up flow shown on screen.
3.  Enter the root-user email address and choose an AWS account name.
4.  Verify the email address.
5.  Set a strong password.
6.  Enter contact information accurately.
7.  Complete phone verification if prompted.
8.  Add a payment method if required by the current sign-up flow.
9.  Select the **Basic Support** option unless there is a specific
    reason to choose a paid support plan.
10. Complete the sign-up flow and wait for AWS account activation.
11. Open the [AWS Management Console](https://console.aws.amazon.com/).
12. Sign in as the **root user** using the root email address. The root
    user is the account owner identity, not an IAM user.
13. Confirm that the console opens and that the account ID/account menu
    corresponds to the intended account.

The sign-up screens and available account plans can change. Read the
current screen carefully. Do not select a paid support plan or optional
paid service without understanding the cost.

## 3.3 Secure the root account immediately

1.  Open the account/security settings.
2.  Enable multi-factor authentication (MFA) for the root user.
3.  Prefer a passkey or authenticator-based MFA method supported by AWS.
4.  Store recovery information securely offline.
5.  Do not create root access keys.
6.  Do not use the root user for normal development or deployment.
7.  Do not share the root password or MFA code with teammates.

For a short hackathon, the account owner may need to configure a
least-privilege IAM identity or IAM Identity Center access for
teammates. If this is not familiar, do not improvise broad permissions.
The owner can deploy while the others collaborate through GitHub.

------------------------------------------------------------------------

# 4. AWS BILLING SAFETY --- ZERO-SPEND BUDGET AND CREDIT CHECK

**Do this before creating any application resources.** Perform the
procedure in the AWS account that will actually host WarmReach.

## 4.1 Understand what "zero-spend budget" means

AWS provides a **Zero spend budget** template for monitoring Free Tier
usage. It is a warning/monitoring mechanism. It is **not** a hard
account spending cap, and it does not guarantee that AWS will stop a
resource when the budget is exceeded. Billing data and notifications can
be delayed. Charges may occur before an alert arrives.

Do not interpret "zero spend budget created" as "it is impossible to be
charged."

## 4.2 Create the Zero spend budget

1.  Sign in to the [AWS Management
    Console](https://console.aws.amazon.com/) using the account that
    will host the project.
2.  Open [AWS Billing and Cost
    Management](https://console.aws.amazon.com/cost-management/).
3.  In the left navigation, open **Budgets**.
4.  Select **Create budget**.
5.  If AWS shows a template-based or simplified creation flow, choose
    the template named **Zero spend budget**.
6.  If the page offers different budget templates, read the description
    and select the one specifically labelled **Zero spend budget**. Do
    not substitute a monthly budget with an arbitrary amount.
7.  Enter the required email address for notifications. Use an email
    inbox that the account owner checks during the hackathon.
8.  Review the configuration and create the budget.
9.  Return to the Budgets page.
10. Confirm that the new zero-spend budget appears in the list and that
    it is active.
11. Open it and confirm the notification recipient/threshold shown by
    the console.

If the current console does not show a Zero spend budget template, do
not guess at the fields. Open the official AWS guide linked below and
follow its current zero-spend-budget instructions. The console changes
over time.

## 4.3 Enable AWS Free Tier usage alerts

1.  In Billing and Cost Management, open **Billing preferences**.
2.  Find **Alert preferences**.
3.  Choose **Edit**.
4.  Enable **Receive AWS Free Tier usage alerts** if the option is
    available.
5.  Add an additional email address for alerts if appropriate.
6.  Save/update the preferences.
7.  Return to the page and verify that the option remains enabled.

AWS documents Free Tier alerts at an 85% usage threshold for applicable
Free Tier limits. The zero-spend budget provides additional monitoring;
it does not replace checking actual usage.

## 4.4 Check whether hackathon / promotional credits are actually visible

Do not assume the event's advertised credits have been applied. Check
the account itself.

1.  Open [AWS Billing and Cost
    Management](https://console.aws.amazon.com/cost-management/).
2.  Look for **Credits** in the navigation.
3.  Open **Credits**.
4.  Inspect the credit entries and record:
    -   Credit description/name
    -   Original amount, if shown
    -   Amount remaining
    -   Status (active, pending, expired, or other status shown)
    -   Expiration date
    -   Applicable services or restrictions, if shown
5.  If the account uses the newer AWS Settings billing experience, open
    [AWS Settings](https://settings.aws.com/), select **Billing**, and
    inspect the available credits/current charges area.
6.  If the event issued a separate promotional code, use only the
    official redemption instructions supplied by the event/AWS. Do not
    paste the code into an unofficial website.
7.  If no credit is visible, record **No credit visible yet**. Do not
    assume it will appear later or create resources on the assumption
    that it has arrived.
8.  If the credit is pending or missing, contact the event organisers
    using their official support channel and include only the account
    details they request. Never share passwords, access keys, or MFA
    codes.

**Record the actual result in the team notes:**

-   AWS account owner: \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
-   AWS account alias/name (not password):
    \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
-   Selected region: \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
-   Credit visible? `Yes / No / Pending`
-   Amount remaining shown: \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
-   Credit expiry/restrictions: \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
-   Zero-spend budget visible? `Yes / No`
-   Free Tier usage alerts enabled? `Yes / No`

## 4.5 Check current costs during the hackathon

At the start and end of each working day:

1.  Open Billing and Cost Management.
2.  Review current charges and credits.
3.  Review the zero-spend budget status.
4.  Review Free Tier usage.
5.  Review any service-specific costs, especially Bedrock, NAT Gateway,
    load balancers, databases, storage, and data transfer.
6.  Delete resources that are no longer needed.
7.  Do not leave test resources running overnight unless the team has
    checked their cost.

**Important:** Some services are billed by usage, some by provisioned
capacity or time, and some have separate charges for logs, data
transfer, requests, or storage. "We only used it for a few minutes" does
not prove the cost is zero.

------------------------------------------------------------------------

# 5. PROJECT DEFINITION — WHAT WE ARE BUILDING

## 5.1 Problem

During severe cold conditions, people experiencing homelessness, elderly people, outdoor workers, migrants and other vulnerable groups may need access to blankets, warm clothing, food, shelter or other assistance.

However, identifying and coordinating these needs can be difficult when:

- People requiring assistance may not have smartphones, internet access or the ability to use an online application.
- Field volunteers may operate in areas with intermittent or unavailable connectivity.
- Reports collected during outreach may remain disconnected from the central coordination system.
- Repeated submissions and delayed synchronisation can result in duplicate records or inconsistent updates.
- Coordinators need reliable information about reported needs and available resources.

## 5.2 Proposed solution

WarmReach is an **offline-first, volunteer-assisted assistance coordination platform**.

Field volunteers identify assistance needs through local outreach and record reports using the WarmReach application. The application must work even when the volunteer's device temporarily loses internet connectivity.

Reports are stored locally and synchronised with the backend when connectivity becomes available.

The backend validates incoming events, prevents duplicate processing and provides authorised coordinators with a centralised view of assistance reports.

The person receiving assistance does not need a smartphone, internet connection or WarmReach account.

WarmReach is a prototype coordination platform. It does not replace emergency services, government agencies, medical professionals, shelters or established NGOs.

## 5.3 Main workflow

1. A field volunteer identifies an assistance need through local outreach.
2. The volunteer opens the WarmReach field application.
3. The volunteer records the assistance report using the available fields.
4. The application generates a unique event ID and stores the report locally.
5. If internet connectivity is unavailable, the report remains in the local pending-sync queue.
6. When connectivity returns, the volunteer can initiate synchronisation.
7. The application sends pending events to the backend.
8. The backend validates each event and checks its event ID to prevent duplicate processing.
9. The backend acknowledges successfully processed events.
10. The application updates the local sync state.
11. An authorised coordinator reviews the report and manages its status.
12. Volunteers can record follow-up outcomes, which can also be synchronised later if connectivity is unavailable.

## 5.4 Data and safety rules

- Use synthetic assistance reports and fictional coarse locations for the demonstration.
- Label all simulated resource and availability records as **DEMO DATA**.
- Do not invent real-time shelter capacity or claim that a resource is genuinely available.
- Do not collect unnecessary personal information about vulnerable people.
- Do not expose names, phone numbers, photographs or precise locations in public views.
- Restrict detailed report information to authorised users.
- Validate all incoming events on the backend. Client-side validation alone is insufficient.
- Human review is required before a report is assigned or acted upon.
- Do not use AI to diagnose medical conditions or autonomously make emergency decisions.
- Do not claim real-world partnerships unless they exist and permission has been granted.
- Do not present WarmReach as an emergency-response service.

## 5.5 MVP features — implementation priority

**Core features:**

1. Volunteer-assisted report creation.
2. Local persistence of reports.
3. Pending-sync queue with visible sync states.
4. Manual synchronisation when connectivity returns.
5. Backend event validation.
6. Idempotent event processing using unique event IDs.
7. Duplicate-event detection.
8. Request listing and status management.
9. Authentication and server-side role-based authorisation.
10. Basic auditability and operational logging.

Authentication and endpoint role checks are implemented in the local FastAPI prototype. Live Cognito, frontend login/token lifecycle, deployed CORS, and production rollout remain pending.

**Important reliability features:**

- Retry handling for failed synchronisation.
- Reuse of the original event ID during retries.
- Handling of delayed and repeated event delivery.
- Version checking for stale updates.
- Clear distinction between pending, synchronised and failed events.
- Tests under simulated connectivity interruptions.

**Optional features, only after the core workflow works:**

- Amazon Bedrock-assisted extraction of structured fields from synthetic reports.
- Multilingual interface.
- Advanced resource matching.
- Additional analytics.
- Background synchronisation where browser support permits it.

Do not make optional features part of the critical path.

---

# 6. TECHNICAL STACK AND ARCHITECTURE

## 6.1 Application stack

The following is the proposed technology stack. Individual AWS services and implementation choices must be confirmed by the team before deployment.

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React + Vite + TypeScript | Volunteer and coordinator interfaces |
| PWA | Web App Manifest + Service Worker | Installable application and offline app shell |
| Local storage | IndexedDB | Persist reports and pending events locally |
| Sync mechanism | Browser-based API requests | Send queued events when connectivity returns |
| Backend prototype | Python + FastAPI | Existing local API implementation |
| Cloud backend | Python on AWS Lambda | Server-side event processing |
| API | Amazon API Gateway HTTP API | HTTPS access to backend |
| Database | Amazon DynamoDB | Persistent reports, event records and related data |
| Authentication | Local HS256 or Cognito-compatible RS256/JWKS verification in the API | Verify signed bearer JWTs; live Cognito integration is pending |
| Authorisation | Backend `volunteer` / `coordinator` checks + planned IAM | Restrict privileged API actions |
| AI | Amazon Bedrock (optional) | Structured field suggestions from synthetic reports |
| Frontend hosting | AWS Amplify Hosting (proposed) | Host the React application |
| Monitoring | Amazon CloudWatch | Backend logs and operational monitoring |
| Permissions | AWS IAM | Least-privilege AWS access |

## 6.2 Offline-first frontend

The frontend must support report creation without an active internet connection.

The intended behaviour is:

1. The application shell is cached for offline access.
2. A volunteer creates a report.
3. The application generates a unique event ID.
4. The report is saved in IndexedDB.
5. The report is marked `PENDING_SYNC`.
6. When connectivity returns, the application attempts synchronisation.
7. Successful acknowledgement changes the state to `SYNCED`.
8. Failed attempts remain queued and can be retried.

Use clear UI states:

- `PENDING_SYNC`
- `SYNCING`
- `SYNCED`
- `SYNC_FAILED`

Do not rely exclusively on browser background-sync functionality. Provide a visible manual **Sync Now** action because browser support and execution conditions vary.

The application must not delete a locally queued event merely because a network request was attempted. Remove or mark it synchronised only after receiving a valid backend acknowledgement.

## 6.3 Backend synchronisation

The backend must validate incoming events independently of the frontend.

The proposed event-processing behaviour is:

1. Receive the event.
2. Validate the event ID, event type, schema version and payload.
3. Calculate or verify a payload fingerprint.
4. Check whether the event ID has already been processed.
5. If the event is new, process and persist it.
6. If the same event ID and same payload are received again, return a duplicate acknowledgement without creating another record.
7. If the same event ID is reused with a different payload, reject it with a conflict response.
8. Return an acknowledgement that allows the frontend to update its local queue.

Retries must reuse the original event ID. Generating a new ID for every retry would defeat duplicate protection.

## 6.4 Event versioning and conflicts

Concurrent or delayed updates may arrive after another user has already modified a report.

Use version checking for updates:

- Each report has a server-side version.
- An update includes the version the client expects.
- The backend compares the expected version with the current version.
- A stale update is rejected with a conflict response.
- The client refreshes the record and allows the user to resolve the conflict.

Do not silently overwrite newer server-side information with stale offline data.

## 6.5 Proposed AWS architecture

The proposed deployment flow is:

1. React PWA hosted through AWS Amplify Hosting.
2. HTTPS requests reach Amazon API Gateway.
3. API Gateway invokes AWS Lambda.
4. Lambda validates events and performs business logic.
5. Lambda accesses DynamoDB using a least-privilege execution role.
6. CloudWatch records relevant application and operational logs.

The API already supports Cognito-compatible RS256 JWT verification through the configured HTTPS JWKS endpoint. Live user-pool integration and real AWS JWKS validation remain pending. The production target is Cognito; local development/tests use a separately configured HS256 secret.

Bedrock remains optional. Do not introduce it into the critical report synchronisation path.

## 6.6 Docker's role

Docker is optional for local development and testing.

It may be used for:

- Running local backend services.
- Providing repeatable test environments.
- Testing network impairment scenarios.
- Running supporting local infrastructure where needed.

Do not spend hackathon time containerising every component.

The deployed architecture should remain small and affordable. Avoid unnecessary EC2 instances, NAT Gateways, load balancers and complex orchestration.

## 6.7 Cost and deployment controls

Before creating AWS resources:

- Verify the AWS account and chosen region.
- Check promotional credits in the actual AWS billing interface.
- Verify the zero-spend budget and alerts.
- Understand that budgets are monitoring tools, not hard spending limits.
- Check the pricing of each proposed AWS service.
- Deploy only the resources required for the MVP.
- Review actual usage and delete unused resources.

Use GitHub Actions with AWS OIDC for automated deployment if time permits. Avoid storing long-lived AWS access keys in GitHub repository secrets.

---

# 7. TEAM ROLES — FIXED OWNERSHIP

The four members have separate ownership areas, but all members must coordinate on shared interfaces and integration.

## Member 1 — Backend / AWS / Integration Lead

**Owns:**

- Existing FastAPI backend.
- Backend event-processing implementation.
- API integration.
- AWS deployment.
- IAM permissions and cloud security.
- CloudWatch monitoring.
- Backend integration with the frontend.

**Primary deliverables:**

- Working backend endpoints.
- Agreed event-processing implementation.
- Event ID validation and idempotency.
- Duplicate-event handling.
- Version/conflict validation.
- Authentication and server-side authorisation are implemented locally; live Cognito, frontend token lifecycle, and deployed CORS verification remain pending.
- AWS deployment and operational logs.
- Backend integration tests.
- Final cloud deployment verification.

## Member 2 — Frontend / PWA / Offline Experience Lead

**Owns:**

- React + Vite + TypeScript frontend.
- Volunteer-facing interface.
- Coordinator-facing interface.
- PWA configuration.
- IndexedDB local persistence.
- Offline queue and synchronisation UI.
- Frontend/backend integration.

**Primary deliverables:**

- Responsive volunteer interface.
- Assistance report creation form.
- Local report persistence.
- Pending-sync queue.
- Manual Sync Now functionality.
- Retry and error handling.
- Visible synchronisation states.
- Coordinator dashboard and report status view.
- End-to-end frontend integration.

## Member 3 — Network Resilience / Reliability / Security Testing Lead

**Owns:**

- Network impairment testing.
- Intermittent connectivity experiments.
- Synchronisation reliability validation.
- Duplicate and delayed event testing.
- Retry and recovery testing.
- Security validation.
- Evidence collection for reliability tests.

**Primary deliverables:**

- Defined network test scenarios.
- Tests for connectivity loss and recovery.
- Tests for repeated event delivery.
- Tests for delayed synchronisation.
- Tests for failed requests and retry behaviour.
- Validation of duplicate-event protection.
- Tests for stale updates and conflicts.
- Role-boundary and unauthorised-action testing.
- Reliability measurements and test evidence.

## Member 4 — Data Modelling / Matching / QA / Documentation Lead

**Owns:**

- Data model coordination.
- Synthetic assistance and resource records.
- Data consistency.
- Functional and integration testing.
- Documentation.
- Demo planning.
- Final submission coordination.

**Primary deliverables:**

- Agreed data structures.
- Synthetic demonstration records.
- Clear resource data labelling.
- Test cases for report lifecycle and data consistency.
- Validation of request status transitions.
- Integration test coordination.
- README and architecture documentation.
- Security and privacy documentation coordination.
- Demo script and submission checklist.

**Shared rule:** Every member must understand the complete application workflow. Ownership does not mean working independently without integration. Shared API changes must be agreed upon before implementation.

---

# 8. FOUR-DAY EXECUTION PLAN

The hackathon runs from 17–20 December 2026. The team should prioritise one complete, demonstrable offline-to-online workflow rather than a large number of unfinished features.

The exact order can be adjusted based on actual progress, but shared interfaces must be agreed upon before separate components are integrated.

## DAY 1 — THURSDAY, 17 DECEMBER

### Goal: Establish the shared architecture and make local report capture work

### Team-wide opening steps

1. Confirm that the hackathon has officially opened.
2. Recheck the official rules and submission requirements.
3. Confirm all four members have repository access.
4. Confirm the current branch and Git workflow.
5. Review `PROJECT_DIRECTION.md`.
6. Review `API_CONTRACT_V2.md`.
7. Review `IMPLEMENTATION_PLAN_HYBRID.md`.
8. Agree on the initial event schema and shared interfaces.
9. Confirm which member owns each implementation task.
10. Create or update GitHub issues for the tasks.

Do not implement the V2 sync contract until the team has agreed on its interface.

### Member 1 — Backend / AWS

1. Verify that the existing FastAPI application runs locally.
2. Verify the existing endpoints:
   - `GET /health`
   - `POST /assistance-requests`
   - `GET /assistance-requests`
   - `GET /assistance-requests/{request_id}`
   - `PATCH /assistance-requests/{request_id}/status`
   - `GET /resources`
3. Confirm the current request and resource data structures.
4. Review the proposed V2 sync event contract with Members 2 and 4.
5. Identify the validation requirements for event IDs, event types and payloads.
6. Design the backend event-processing flow.
7. Keep existing API endpoints functional.
8. Document any backend dependencies or integration blockers.
9. Do not begin AWS deployment before the architecture and billing checks are complete.

**Day 1 acceptance test:** The existing FastAPI prototype runs locally and its current endpoints remain functional. The team has agreed on the proposed event structure or recorded unresolved questions.

### Member 2 — Frontend / PWA

1. Initialise the React + Vite + TypeScript application inside `frontend/`.
2. Create a responsive volunteer-facing interface.
3. Implement the assistance report form.
4. Define the report fields with the backend team.
5. Configure the PWA manifest and service worker for app-shell caching.
6. Implement IndexedDB persistence for newly created reports.
7. Generate a unique event ID for each newly created report.
8. Display locally stored reports.
9. Show a visible pending-sync state.
10. Ensure report creation works when internet connectivity is unavailable.

**Day 1 acceptance test:** A volunteer can create a synthetic report while offline and see it retained locally with a `PENDING_SYNC` state.

### Member 3 — Network Resilience / Reliability / Security Testing

1. Review the complete offline-to-online workflow.
2. Identify the network failure conditions that need to be tested.
3. Define test scenarios for:
   - Complete connectivity loss.
   - Intermittent connectivity.
   - Connection recovery.
   - Delayed event delivery.
   - Repeated event delivery.
   - Failed synchronisation.
4. Identify how the team will simulate network interruptions.
5. Review the proposed event ID and idempotency requirements.
6. Identify possible replay and duplicate-submission problems.
7. Review the proposed authentication and authorisation requirements.
8. Prepare a test-case document or GitHub issue list.
9. Coordinate with Members 1 and 2 to ensure test scenarios reflect the actual design.

**Day 1 acceptance test:** The team has an agreed set of network resilience and security test scenarios, with a repeatable way to execute them.

### Member 4 — Data Modelling / QA / Documentation

1. Coordinate with Member 1 to finalise the initial report data structure.
2. Coordinate with Member 2 to ensure the frontend fields match the data structure.
3. Review `API_CONTRACT_V2.md`.
4. Prepare synthetic assistance reports.
5. Prepare synthetic resource records.
6. Label all sample records as `DEMO DATA`.
7. Define the report lifecycle and permitted status transitions.
8. Identify validation requirements for missing and malformed fields.
9. Prepare test cases for report creation and data consistency.
10. Update the README and project documentation to reflect actual progress.

**Day 1 acceptance test:** The team has agreed data structures, synthetic records and an initial set of functional test cases.

### Day 1 team integration checkpoint

- [ ] Existing FastAPI prototype runs locally.
- [ ] Frontend can create reports.
- [ ] Reports persist locally.
- [ ] Offline report creation has been demonstrated.
- [ ] Every new report has a stable event ID.
- [ ] The proposed sync event structure has been reviewed.
- [ ] Network test scenarios are documented.
- [ ] Synthetic data is labelled.
- [ ] No credentials or real vulnerable-person information are committed.

---

## DAY 2 — FRIDAY, 18 DECEMBER

### Goal: Implement the synchronisation mechanism and duplicate protection

### Member 1 — Backend / AWS

1. Implement the proposed sync endpoint after team approval of the contract.
2. Add server-side event validation.
3. Validate event IDs, event types, schema versions and payloads.
4. Implement idempotent event processing.
5. Ensure repeated delivery of the same event does not create duplicate records.
6. Return a duplicate acknowledgement for an already processed event with the same payload.
7. Reject reuse of an event ID with a different payload.
8. Use appropriate success and conflict responses.
9. Add backend tests for first-time and repeated event delivery.
10. Retain existing FastAPI endpoints and verify that they still work.

**Day 2 acceptance test:** The backend accepts a valid event, recognises repeated delivery of the same event and rejects conflicting reuse of its event ID.

### Member 2 — Frontend / PWA

1. Complete IndexedDB persistence.
2. Implement retrieval of pending events.
3. Add a visible Sync Now action.
4. Implement sending queued events to the backend.
5. Reuse the original event ID during retries.
6. Update local state only after a valid server acknowledgement.
7. Display `SYNCING`, `SYNCED` and `SYNC_FAILED` states.
8. Retain events after failed network requests.
9. Add retry handling.
10. Display useful error messages when synchronisation fails.
11. Test the complete offline capture and online synchronisation sequence.

**Day 2 acceptance test:** A locally stored report can be synchronised with the backend, and the frontend accurately reflects its acknowledgement or failure state.

### Member 3 — Network Resilience / Reliability / Security Testing

1. Test report creation with connectivity disabled.
2. Test synchronisation after connectivity is restored.
3. Test interrupted synchronisation.
4. Test repeated delivery using the same event ID.
5. Verify that duplicate delivery does not create additional records.
6. Test conflicting payloads using an existing event ID.
7. Test delayed delivery of queued events.
8. Verify that failed events remain available for retry.
9. Record test results and observed failures.
10. Report backend or frontend defects to the responsible member.

**Day 2 acceptance test:** The application has been tested under connectivity loss, recovery, failed synchronisation and repeated event delivery.

### Member 4 — Data Modelling / QA / Documentation

1. Validate the event structure against the approved contract.
2. Test valid and invalid event payloads.
3. Test missing event IDs and unsupported event types.
4. Test malformed data and unexpected values.
5. Verify that duplicate events do not create duplicate logical reports.
6. Verify the report status lifecycle.
7. Prepare test data for stale updates and version conflicts.
8. Review backend responses for consistency.
9. Update API documentation if the team has approved any schema changes.
10. Record the actual implementation status in the progress logs.

**Day 2 acceptance test:** Event validation, duplicate handling and data consistency tests have been executed and documented.

### Day 2 team integration checkpoint

- [ ] Approved sync endpoint is implemented.
- [ ] Frontend sends pending events.
- [ ] Backend validates incoming events.
- [ ] Event IDs remain stable during retries.
- [ ] Duplicate delivery is handled correctly.
- [ ] Conflicting payload reuse is rejected.
- [ ] Failed synchronisation does not delete local events.
- [ ] Existing FastAPI endpoints remain functional.
- [ ] Tests and results are recorded.

---

## DAY 3 — SATURDAY, 19 DECEMBER

### Goal: Complete the end-to-end workflow, integrate cloud services and validate security

### Member 1 — Backend / AWS

1. Review the complete backend event-processing implementation.
2. Add or refine report versioning.
3. Implement expected-version checks for status updates where agreed.
4. Return a conflict response for stale updates.
5. Authentication is implemented locally; configure and verify live Cognito access tokens before deployment.
6. Backend role checks are implemented locally; verify frontend sign-in/token lifecycle and deployed authorization end to end.
7. Prepare the AWS deployment architecture.
8. Configure API Gateway and Lambda if the team is ready for cloud deployment.
9. Verify the configured DynamoDB persistence mode and its live AWS behavior.
10. Configure least-privilege IAM permissions.
11. Enable CloudWatch logging.
12. Test backend integration with the deployed or local frontend.
13. Avoid logging sensitive report content unnecessarily.

**Day 3 acceptance test:** The integrated backend supports event ingestion, duplicate protection, status validation and appropriate access controls. The team has a verified deployment path or a working local fallback.

### Member 2 — Frontend / PWA

1. Complete the volunteer report-creation interface.
2. Complete the pending-sync queue.
3. Integrate the frontend with the backend sync endpoint.
4. Display the current connection and synchronisation state.
5. Implement manual retry.
6. Handle duplicate acknowledgements correctly.
7. Add the coordinator-facing report list.
8. Add status display and update functionality according to the approved permissions.
9. Show useful empty, loading, success and error states.
10. Verify that the application remains usable after connectivity is interrupted.
11. Test the application at desktop and mobile viewport sizes.
12. Ensure no privileged AWS credentials are included in browser code.

**Day 3 acceptance test:** A volunteer can create a report offline, synchronise it later and view its updated state through the integrated application.

### Member 3 — Network Resilience / Reliability / Security Testing

1. Perform repeated connectivity interruption tests.
2. Test delayed event delivery.
3. Test failed requests followed by successful retries.
4. Verify that repeated events are not processed more than once.
5. Test stale updates and conflict handling.
6. Test unauthorised attempts to access coordinator-only operations.
7. Test malformed event payloads.
8. Verify that the backend, rather than only the frontend, enforces access restrictions.
9. Record synchronisation success and failure results.
10. Measure useful reliability indicators, such as:
    - Events successfully synchronised.
    - Duplicate events safely handled.
    - Failed attempts recovered after retry.
    - Time taken for queued events to synchronise after connectivity returns.
11. Prepare screenshots or logs showing actual test evidence.
12. Report unresolved reliability or security issues.

**Day 3 acceptance test:** The team has repeatable evidence that the application handles connectivity interruption, retry, duplicate delivery and unauthorised operations correctly.

### Member 4 — Data Modelling / QA / Documentation

1. Run the functional test suite against the integrated application.
2. Verify report creation and retrieval.
3. Verify status transitions.
4. Test stale-update scenarios.
5. Test duplicate logical records.
6. Verify that synthetic resource data is clearly labelled.
7. Check that public views do not expose sensitive information.
8. Verify that the documented API matches the actual implementation.
9. Update the architecture documentation to show only services actually deployed or tested.
10. Prepare the README sections covering:
    - Problem.
    - Solution.
    - Target users.
    - Offline-first workflow.
    - Architecture.
    - Networking resilience.
    - Security controls.
    - AWS services.
    - Local setup.
    - Testing instructions.
    - Limitations.
11. Prepare the demo script.
12. Coordinate the final acceptance checklist with all members.

**Day 3 acceptance test:** Functional and integration testing has been completed, and the documentation accurately describes the working implementation.

### Day 3 team integration checkpoint

- [ ] Offline report creation works.
- [ ] Local persistence works.
- [ ] Synchronisation works after connectivity returns.
- [ ] Duplicate events do not create duplicate reports.
- [ ] Failed synchronisation can be retried.
- [ ] Stale updates are handled appropriately.
- [ ] Coordinator-only actions are protected.
- [ ] Backend integration works.
- [ ] CloudWatch logs are available if cloud deployment is completed.
- [ ] Reliability and security test evidence is recorded.
- [ ] README reflects implemented features only.

---

## DAY 4 — SUNDAY, 20 DECEMBER

### Goal: Stabilise the application, prepare the demonstration and submit

Do not introduce major new features on Day 4. Prioritise reliability, testing, documentation and a clear demonstration.

### Member 1 — Backend / AWS

1. Freeze backend feature development.
2. Run final backend smoke tests.
3. Verify event ingestion and duplicate handling.
4. Verify report retrieval and status updates.
5. Verify authentication and server-side authorisation.
6. Review IAM permissions.
7. Verify CloudWatch logs and investigate critical errors.
8. Check DynamoDB records for consistency.
9. Verify that the deployed frontend can reach the backend.
10. Review AWS resource usage and current billing.
11. Delete unused resources where appropriate.
12. Prepare the backend and AWS portion of the demonstration.

**Day 4 acceptance test:** The backend is stable, and the team can demonstrate actual backend processing and cloud services where deployed.

### Member 2 — Frontend / PWA

1. Freeze frontend feature development.
2. Test report creation from a fresh browser session.
3. Test report creation while offline.
4. Test the pending-sync queue.
5. Test synchronisation after reconnection.
6. Test retry and error states.
7. Verify that successful synchronisation updates the UI correctly.
8. Verify that the coordinator interface displays the correct report state.
9. Fix broken buttons, layout issues and error messages.
10. Verify mobile and desktop usability.
11. Prepare the exact frontend sequence for the demo recording.

**Day 4 acceptance test:** The frontend can demonstrate the complete offline-to-online workflow without manual code changes or unreliable workarounds.

### Member 3 — Network Resilience / Reliability / Security Testing

1. Freeze the test scenarios.
2. Run the final connectivity-loss and recovery tests.
3. Run duplicate-event tests.
4. Run failed-sync and retry tests.
5. Verify stale-update conflict handling.
6. Verify role-based access restrictions.
7. Confirm that no unauthorised operation succeeds.
8. Record the final test results.
9. Prepare concise reliability measurements.
10. Capture screenshots or logs that demonstrate the tests.
11. Identify any limitations that must be disclosed in the final presentation.

**Day 4 acceptance test:** The team has final reliability and security test evidence and can explain the limitations honestly.

### Member 4 — QA / Documentation / Submission Lead

1. Run the final application acceptance checklist.
2. Verify that the README contains accurate setup instructions.
3. Verify all documentation links.
4. Check that no `.env` files, AWS credentials or private records are committed.
5. Verify that demo data is labelled.
6. Confirm that every member's contributions are documented.
7. Prepare the final demo script.
8. Coordinate the three-minute demonstration recording.
9. Verify that the video is accessible to judges.
10. Check the final GitHub repository visibility requirements.
11. Complete the hackathon submission form.
12. Verify the submission confirmation.
13. Ensure the team submits before the deadline.

**Day 4 acceptance test:** The repository, documentation, demonstration and submission are complete and accurate.

### Day 4 final team checklist

- [ ] Volunteer report creation works.
- [ ] Offline persistence works.
- [ ] Pending-sync queue is visible.
- [ ] Synchronisation works after connectivity returns.
- [ ] Duplicate-event protection works.
- [ ] Failed synchronisation and retry are demonstrated.
- [ ] Access restrictions are tested.
- [ ] Reliability test results are available.
- [ ] AWS services are demonstrated only if genuinely deployed.
- [ ] README and documentation are accurate.
- [ ] Synthetic data is clearly labelled.
- [ ] All four members' contributions are documented.
- [ ] No secrets or sensitive records are exposed.
- [ ] Demo video is accessible.
- [ ] Hackathon submission is complete.
- [ ] AWS resources and costs have been reviewed.

---

# 9. API CONTRACT AND DATA EXCHANGE

The API contract must be agreed upon before separate frontend and backend components are integrated.

The authoritative proposed synchronisation contract is:

`docs/API_CONTRACT_V2.md`

The existing prototype and the proposed V2 contract must be treated as separate implementation stages.

## 9.1 Existing FastAPI prototype

The current FastAPI prototype provides:

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/assistance-requests` | Create an assistance request |
| GET | `/assistance-requests` | List requests |
| GET | `/assistance-requests/{request_id}` | Retrieve one request |
| PATCH | `/assistance-requests/{request_id}/status` | Update request status |
| GET | `/resources` | List resource records |

Storage is selected with `WARMREACH_DB` (SQLite) or `WARMREACH_TABLE` (DynamoDB); configure only one. The loopback demo defaults to SQLite. If neither is set, the API uses volatile in-memory stores and data is lost on process restart. DynamoDB behavior has been simulated locally; live AWS behavior remains unverified.

These endpoints must remain functional while the new synchronisation workflow is developed.

Do not describe the prototype as a deployed or production-ready backend.

## 9.2 Proposed V2 synchronisation endpoint

The proposed endpoint is:

`POST /v1/sync/events`

The event should contain:

- `event_id`: Unique client-generated event identifier.
- `event_type`: Type of event being submitted.
- `schema_version`: Event schema version.
- `client_timestamp`: Time recorded by the client.
- `payload`: Event-specific data.

An illustrative request:

```json
{
  "event_id": "demo-event-001",
  "event_type": "ASSISTANCE_REQUEST_CREATED",
  "schema_version": 1,
  "client_timestamp": "2026-12-17T10:00:00Z",
  "payload": {
    "description": "A person needs a warm blanket.",
    "need_category": "blanket",
    "location_text": "Demo Bus Stand Area",
    "is_demo_data": true
  }
}
```

This example is illustrative. The exact schema and field requirements must follow the approved `API_CONTRACT_V2.md`.

## 9.3 Idempotency behaviour

The proposed backend behaviour is:

| Situation | Expected behaviour |
|---|---|
| New event ID and valid payload | Process the event |
| Same event ID and same payload | Acknowledge duplicate without creating another record |
| Same event ID and different payload | Reject with a conflict response |
| Invalid event | Reject with a validation error |
| Temporary server/network failure | Client retains event for retry |

A retry must reuse the original event ID.

Do not generate a new event ID for every retry.

## 9.4 Version and conflict handling

For updates to existing reports:

- Maintain a server-side version number.
- Include the expected version in an update.
- Reject stale updates when the expected version does not match.
- Return a clear conflict response.
- Allow the client to refresh the latest report before attempting another update.

The exact versioning fields and response format must be defined in the approved V2 contract.

## 9.5 Authentication and authorisation

The backend must not trust client-side role information.

- Request creation and sync require an authenticated volunteer or coordinator.
- Coordinator operations must require coordinator permissions.
- Privileged status changes must be checked by the backend.
- The frontend may hide unavailable actions, but this is not a substitute for server-side authorisation.

Do not expose unauthenticated public endpoints that allow arbitrary status changes.

The current API uses signed bearer JWTs. Local mode verifies HS256 with `AUTH_JWT_SECRET`; Cognito-compatible mode verifies RS256 with `AUTH_JWT_JWKS_URL`. Both require the configured issuer and audience; Cognito mode also requires `token_use=access` and a matching app `client_id`. Startup requires issuer/audience, exactly one verifier, and valid verifier-specific settings. Missing or invalid credentials return `401`; authenticated users without the required role receive `403`.

The only supported roles are `volunteer` and `coordinator`. Local tokens use the signed `role` claim; Cognito tokens use the signed `cognito:groups` list. Caller-supplied role headers or body fields are ignored. See `README.md` for the endpoint access matrix and local configuration example.

## 9.6 API implementation rule

Before implementing or changing a shared endpoint:

1. Discuss the change with the affected team members.
2. Update `API_CONTRACT_V2.md`.
3. Confirm the request and response structure.
4. Implement the change.
5. Update frontend and backend integration tests.
6. Record the decision in `docs/decisions.md` if it affects the architecture.

The proposed V2 contract requires team approval before implementation.

---

# 10. SECURITY, PRIVACY AND COST RULES

## 10.1 Secrets and GitHub

Never commit:

- AWS root passwords or MFA recovery codes.
- AWS access key IDs or secret access keys.
- `.env` files containing credentials.
- Bedrock or API credentials.
- Payment details.
- Private student verification documents.
- Personal information about vulnerable people.
- Private shelter records without permission.

Use `.env.example` with placeholder values only.

Keep `.env` in `.gitignore`.

If a secret is accidentally pushed, revoke or rotate it immediately. Removing it in a later commit does not make the exposed secret safe.

## 10.2 Backend security

- Validate every incoming event on the backend.
- Do not trust client-provided role information.
- Enforce authorisation on privileged operations.
- Verify JWT signature, configured issuer and audience, expiry, and subject; reject Cognito ID tokens and client ID mismatches.
- Keep local HS256 secrets in environment configuration; production should use Cognito configuration, not a development secret.
- Validate event IDs and payload structure.
- Prevent duplicate event processing.
- Reject conflicting reuse of event IDs.
- Apply version checks to updates where implemented.
- Use appropriate error responses.
- Avoid exposing internal errors or sensitive information to clients.

## 10.3 Offline storage security

- Store only the information required for the prototype.
- Avoid collecting sensitive personal information.
- Do not treat data stored in IndexedDB as trusted.
- Revalidate all events when they reach the backend.
- Do not assume that a locally stored event has been successfully processed by the server.
- Do not silently discard queued events.
- Make synchronisation state visible to the user.

## 10.4 Network and replay protection

- Repeated delivery must not create duplicate logical reports.
- Reuse event IDs during retries.
- Validate event payloads on every request.
- Reject an event ID reused with a different payload.
- Check versions when processing updates.
- Log relevant event-processing outcomes.
- Avoid logging sensitive report content unnecessarily.

## 10.5 AWS permissions

- Do not use the root user for normal application development.
- Do not attach `AdministratorAccess` to application Lambda roles.
- Give Lambda only the permissions required by the application.
- Restrict access to the relevant DynamoDB tables.
- Keep S3 buckets private unless there is a documented reason otherwise.
- Do not put AWS credentials in React/browser code.
- Review IAM changes before deployment.
- Use GitHub Actions OIDC instead of long-lived AWS keys if CI/CD is implemented.

## 10.6 Cost controls

- Check credits and budgets before creating AWS resources.
- Avoid NAT Gateways, load balancers, always-on EC2 instances and large provisioned databases unless absolutely necessary.
- Prefer small serverless workloads.
- Check the costs of API Gateway, Lambda, DynamoDB, Amplify, CloudWatch and optional services.
- Bedrock model calls can incur charges. Test with short inputs and limited calls if the optional feature is approved.
- Do not assume all services are covered by promotional credits.
- Delete unused resources after the hackathon if they are no longer needed.
- Review the actual AWS billing interface rather than relying only on estimates.

## 10.7 Responsible AI

If Bedrock is implemented:

- Use synthetic volunteer reports for demonstration.
- Use AI only for optional structured-field or category suggestions.
- Validate the returned output.
- Require human review.
- Do not allow AI to decide urgency, medical severity, dispatch, allocation or resource availability.
- Do not send unnecessary personal information to the model.
- Clearly distinguish actual model output from deterministic fallback behaviour.
- Never claim an AI feature is implemented unless the model has genuinely been invoked and tested.

---

# 11. THREE-MINUTE DEMONSTRATION VIDEO PLAN

The demonstration should show the actual offline-first workflow and the engineering contribution behind it.

Do not rely on features that are not implemented and tested.

| Time | What to demonstrate | Suggested narrator |
|---|---|---|
| 0:00–0:20 | Problem: assistance coordination when field connectivity is unreliable | Member 4 |
| 0:20–0:45 | Volunteer creates a synthetic report while offline | Member 2 |
| 0:45–1:05 | Report appears in local pending-sync queue | Member 2 |
| 1:05–1:30 | Connectivity returns; report synchronises with backend | Member 1 |
| 1:30–1:50 | Repeated event delivery is handled without duplicate creation | Member 1 |
| 1:50–2:10 | Demonstrate failed sync and successful retry, or stale-update handling | Member 3 |
| 2:10–2:30 | Demonstrate volunteer/coordinator permissions | Member 3 |
| 2:30–2:45 | Show actual AWS services and relevant CloudWatch evidence, if deployed | Member 1 |
| 2:45–3:00 | Impact, limitations, synthetic data and future work | Member 4 |

## 11.1 Recording rules

- Use a clean browser profile.
- Use synthetic records only.
- Show the actual application.
- Demonstrate the offline state rather than only describing it.
- Show the pending-sync queue.
- Show successful synchronisation after connectivity returns.
- Show duplicate-event protection if implemented.
- Show actual AWS services, not only logos or architecture diagrams.
- Do not expose AWS account IDs, credentials, email addresses or billing-sensitive information.
- Keep the video within the event's stated duration.
- Test the video link in a signed-out browser.
- Do not claim production emergency response, live resource availability or real-world partnerships.

## 11.2 Suggested technical evidence

Where available, capture:

- Offline report creation.
- IndexedDB/local pending queue.
- Successful sync acknowledgement.
- Duplicate-event response.
- Conflict response for reused event ID or stale version.
- Network interruption and recovery test.
- Coordinator-only access restriction.
- Backend logs.
- Actual AWS service invocation evidence.

Do not fabricate test results or screenshots.

---

# 12. WHAT NOT TO BUILD IN FOUR DAYS

The priority is a small, reliable, demonstrable offline-first application.

Do not spend time on the following unless the core workflow is complete and stable:

- A native Android or iOS application.
- Complex GIS or live mapping.
- Real-time weather integration without a reliable verified source.
- A production emergency dispatch system.
- Medical diagnosis or hypothermia prediction.
- Blockchain.
- Kubernetes or unnecessary container orchestration.
- Microservices that do not solve a real requirement.
- An always-on EC2 deployment merely to increase the number of AWS services.
- Multiple AI agents.
- Mandatory Bedrock integration.
- Automatic emergency prioritisation or resource allocation.
- Unverified real-time shelter capacity.
- Complex analytics dashboards.
- Unnecessary collection of personal information.
- Background synchronisation that cannot be reliably demonstrated across the target browsers.

Do not add technology simply to make the architecture appear more complex.

**The project's priority is to demonstrate a working volunteer-assisted offline workflow, reliable store-and-forward synchronisation, duplicate protection, appropriate access controls and meaningful network resilience testing.**

A complete and honestly demonstrated prototype is stronger than an ambitious collection of unfinished features.

# 13. OFFICIAL LINKS AND REFERENCE DOCUMENTATION

Use official sources when console screens or policies change.

## Hackathon

-   [Winter Hacks event page](https://www.wemakedevs.org/aws/winter)
-   [Official Winter Hacks
    rules](https://www.wemakedevs.org/aws/winter/rules)
-   [WeMakeDevs
    announcement](https://www.wemakedevs.org/blogs/announcing-winter-hacks)

## AWS Builder Center

-   [AWS Builder Center](https://builder.aws.com/)
-   [AWS Builder Center Student
    Rewards](https://builder.aws.com/student-rewards)
-   [AWS Builder Center FAQ --- student
    verification](https://builder.aws.com/faq)

## AWS account and billing

-   [AWS account sign-up](https://aws.amazon.com/)
-   [AWS Management Console](https://console.aws.amazon.com/)
-   [Billing and Cost
    Management](https://console.aws.amazon.com/cost-management/)
-   [AWS Settings](https://settings.aws.com/)
-   [AWS documentation: create a cost
    budget](https://docs.aws.amazon.com/cost-management/latest/userguide/create-cost-budget.html)
-   [AWS documentation: track Free Tier
    usage](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/tracking-free-tier-usage.html)
-   [AWS documentation: Billing preferences and Free Tier
    alerts](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/billing-pref.html)
-   [AWS documentation: view credit
    balance](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/credits-view-balance.html)
-   [AWS documentation: budget alert limitations and cost
    monitoring](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html)

## AWS services

-   [AWS Amplify documentation](https://docs.aws.amazon.com/amplify/)
-   [Amazon API Gateway
    documentation](https://docs.aws.amazon.com/apigateway/)
-   [AWS Lambda documentation](https://docs.aws.amazon.com/lambda/)
-   [Amazon DynamoDB
    documentation](https://docs.aws.amazon.com/dynamodb/)
-   [Amazon Bedrock documentation](https://docs.aws.amazon.com/bedrock/)
-   [Amazon Bedrock model
    access](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html)
-   [Amazon Cognito documentation](https://docs.aws.amazon.com/cognito/)
-   [Amazon S3 documentation](https://docs.aws.amazon.com/s3/)
-   [Amazon CloudWatch
    documentation](https://docs.aws.amazon.com/cloudwatch/)
-   [AWS IAM documentation](https://docs.aws.amazon.com/iam/)

------------------------------------------------------------------------

# 14. PROMPT TO GIVE AN AI ASSISTANT WHEN THIS FILE IS UPLOADED

Copy and paste this prompt with the file:

> We are a four-member student team participating in the 17--20 December
> 2026 AWS hackathon. Read the entire WarmReach runbook before guiding
> us.
>
> Act as our technical project lead and instructor. We are not asking
> for a high-level summary. Walk us through the runbook in its intended
> order, one practical stage at a time.
>
> **First, perform the account and readiness checks.** Ask each of the
> four members whether they have: 1. Registered for the hackathon on
> WeMakeDevs. 2. Created/signed in to AWS Builder Center. 3. Completed
> SheerID student verification and can see `Verified`. 4. Created or
> obtained access to the actual AWS cloud account. 5. Opened AWS Billing
> and checked whether promotional credits are actually visible. 6.
> Created the AWS Zero spend budget and enabled Free Tier usage alerts.
> 7. Installed the laptop tools listed in the runbook.
>
> **If any member has not completed a step, do not skip it.** Explain
> the complete current procedure, including which website to open, what
> the service is for, what visible status to look for, and how to
> confirm success. In particular, clearly distinguish WeMakeDevs, AWS
> Builder Center, AWS Builder ID, AWS account, and AWS Management
> Console. Never assume that Builder Center verification creates an AWS
> account or that an advertised credit has been applied.
>
> Explain carefully that an AWS zero-spend budget is an alert/monitoring
> tool, not a guaranteed spending cap. Direct us to the current official
> AWS documentation if the console differs from the runbook. Never
> invent a menu or button.
>
> After readiness is confirmed, guide us through the four-day plan. Keep
> the four ownership areas separate: - Member 1: AWS, backend,
> deployment and integration. - Member 2: React frontend and user
> experience. - Member 3: Bedrock and AI interpretation. - Member 4:
> data, matching, testing, documentation and submission.
>
> Give commands and code only for the stage we are currently doing.
> Explain where each command should be run, which folder it belongs in,
> what success output looks like, and how to troubleshoot common errors.
> Do not assume we know AWS deployment already.
>
> Keep the agreed stack unless there is a real technical blocker. Do not
> introduce extra cloud services or frameworks without explaining why
> they are necessary. Do not let us spend hours on optional features
> before the core workflow is deployed.
>
> Do not ask us to paste passwords, MFA codes, AWS secret keys, payment
> details, student documents, or real vulnerable-person information.
> Never place credentials in GitHub or frontend code.
>
> Respect the hackathon start time and rules. Do not direct us to
> implement the project before the official opening. Keep the project
> honest: sample data must be labelled as demo data, Bedrock must only
> be claimed if it is actually invoked, and no real shelter availability
> or partnership may be invented.
>
> At the end of each stage, give us a short checklist and ask us to
> report the actual result before proceeding. If one member is blocked,
> help that member without making the other three wait unnecessarily.

------------------------------------------------------------------------

# 15. FINAL TEAM AGREEMENT

Before the hackathon starts, fill in these ownership details:

  -----------------------------------------------------------------------------------------------------------------
  Role              Member name                            GitHub username                        Main
                                                                                                  responsibility
  ----------------- -------------------------------------- -------------------------------------- -----------------
  Member 1          \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_   \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_   AWS / Backend /
                                                                                                  Integration

  Member 2          \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_   \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_   Frontend / UX

  Member 3          \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_   \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_   Bedrock / AI

  Member 4          \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_   \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_   Data / Matching /
                                                                                                  QA / Submission
  -----------------------------------------------------------------------------------------------------------------

**AWS account owner:** \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\
**Chosen AWS region:** \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\
**GitHub repository URL (create after opening):**
\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\
**Amplify deployment URL (after deployment):**
\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\
**API base URL (after deployment):**
\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\
**YouTube demo URL (after recording):**
\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\
**Submission confirmation recorded by:**
\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

**The team's priority:** Build a small, safe, deployed, demonstrable
system that genuinely helps coordinate winter assistance. A complete and
truthful prototype is stronger than an ambitious collection of
unfinished features.
