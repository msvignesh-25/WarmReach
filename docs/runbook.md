# WarmReach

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

# 5. PROJECT DEFINITION --- WHAT WE ARE BUILDING

## 5.1 Problem

During severe cold conditions, homeless people, elderly people, outdoor
workers, migrants, and other vulnerable groups may need access to
shelter, blankets, warm clothing, food, or assistance. Information about
requests and available resources can be fragmented across volunteers,
shelters, and community organisations.

## 5.2 Proposed solution

WarmReach is a prototype coordination platform that lets a volunteer
submit an assistance request, lets a shelter or authorised operator
publish resource availability, and helps connect a request with a
relevant available resource.

The platform is an **assistive coordination layer**. It does not replace
emergency services, government agencies, medical professionals,
shelters, or established NGOs.

## 5.3 Main workflow

1.  A volunteer opens the mobile-friendly WarmReach web app.
2.  The volunteer submits a report, for example: "A person near the bus
    stand needs a blanket and a place to stay tonight."
3.  The report is sent to the backend.
4.  If the AI feature is enabled, Amazon Bedrock helps extract
    structured fields such as need category, language, summary, and
    missing information.
5.  A human reviews and confirms the extracted information before it
    becomes an actionable request.
6.  The backend checks the available sample/verified resource records.
7.  A relevant shelter or resource is suggested based on need, service
    area, and availability.
8.  An authorised responder accepts the request and updates its status.
9.  The dashboard shows whether the request is pending, assigned,
    assisted, or closed.

## 5.4 Data and safety rules

-   Use synthetic sample shelter/resource data unless a real
    organisation has explicitly authorised use of its data.
-   Label sample records clearly as **DEMO DATA**.
-   Do not invent real-time shelter capacity or claim that a shelter has
    confirmed availability when it has not.
-   Do not publish names, phone numbers, precise locations, photographs,
    or other personal details of vulnerable people.
-   Public views should show aggregated or deliberately coarse
    information.
-   Restrict detailed request information to authorised users.
-   Human review is required before a report is assigned or acted upon.
-   AI must not diagnose hypothermia, determine medical treatment, or
    autonomously make emergency decisions.
-   Provide an emergency disclaimer and direct users to local emergency
    services for immediate danger.
-   Do not claim a real-world partnership unless one exists and
    permission has been granted.

## 5.5 MVP features --- build in this order

**Must work:** 1. Submit an assistance request. 2. Store the request in
DynamoDB. 3. Show a request list/dashboard. 4. Display sample
shelter/resource availability. 5. Match a request to a suitable sample
resource using deterministic backend logic. 6. Update request status. 7.
Deploy the frontend and backend using AWS. 8. Demonstrate the AWS
services actually working in the video.

**AI feature, after the core workflow works:** 9. Use Bedrock to
interpret a short report and return structured JSON. 10. Validate the AI
output and show it to a human for confirmation. 11. If Bedrock access,
model availability, or cost is a problem, use a clearly labelled
rule-based fallback. Do not fake an AI response or claim the fallback is
Bedrock.

**Optional only if time remains:** - PWA installation/offline request
queue. - Multilingual UI. - Cognito login with separate
volunteer/operator roles. - S3 upload for non-sensitive supporting
documents. - Admin-curated cold-wave advisory page with source links.

------------------------------------------------------------------------

# 6. CONFIRMED TECHNICAL STACK

This is the team's proposed stack. Do not add another framework,
database, cloud provider, or orchestration platform without a clear
reason and team agreement.

## 6.1 Application stack

  -----------------------------------------------------------------------
  Layer                   Technology              Purpose
  ----------------------- ----------------------- -----------------------
  Frontend                React + Vite +          Responsive web
                          TypeScript              application

  Styling                 Plain CSS or a          Simple, consistent UI
                          lightweight utility CSS 
                          framework               

  PWA                     Web App Manifest +      Installable app and
                          service worker          offline shell/queue
                          (optional, after MVP)   

  Backend                 Python 3.12+ (use a     API handlers and
                          Lambda-supported        matching logic
                          runtime available in    
                          the chosen region)      

  API                     Amazon API Gateway HTTP HTTPS endpoints to the
                          API                     backend

  Compute                 AWS Lambda              Run Python backend
                                                  functions

  Database                Amazon DynamoDB         Store requests,
                                                  resources, shelters,
                                                  and statuses

  AI                      Amazon Bedrock          Optional report
                                                  interpretation and
                                                  structured extraction

  Hosting                 AWS Amplify Hosting     Host the React frontend
                                                  from GitHub

  Authentication          Amazon Cognito          User sign-in and
                          (optional after core    role-aware access
                          workflow)               

  Object storage          Amazon S3 (optional)    Approved non-sensitive
                                                  files or static assets

  Logs                    Amazon CloudWatch       Lambda/API logs and
                                                  troubleshooting

  Access control          AWS IAM                 Least-privilege service
                                                  permissions

  Cost monitoring         AWS Budgets + Billing   Track spend and receive
                          alerts                  warnings
  -----------------------------------------------------------------------

### AWS services we intend to use

**Core deployment services:** - AWS Amplify Hosting - Amazon API
Gateway - AWS Lambda - Amazon DynamoDB - AWS IAM - Amazon CloudWatch

**AI service:** - Amazon Bedrock --- only after model availability,
access, region, and cost have been checked.

**Optional services:** - Amazon Cognito - Amazon S3

Do not use all optional services just to make the architecture look
larger. A smaller working system is better than an unfinished
architecture.

## 6.2 Docker's role

Docker is for **local development consistency and optional local
testing**. The deployed MVP is serverless on AWS. We are not planning to
run an always-on EC2 server or an ECS cluster.

Use Docker only if it helps the team: - Run a local DynamoDB-compatible
test service, if the team already knows how to use it. - Run a local
backend/frontend test environment. - Keep a repeatable development
environment.

Docker is not a requirement for React, Python Lambda, API Gateway,
DynamoDB, or Amplify. Do not lose hackathon time containerising every
component.

## 6.3 Tools and packages to install on each laptop

### Required

-   [ ] Windows 10/11, macOS, or Linux with a supported terminal.
-   [ ] Visual Studio Code.
-   [ ] Git.
-   [ ] GitHub account and access to the team repository.
-   [ ] Node.js LTS (includes npm).
-   [ ] Python 3.12 or a Python version supported by the selected Lambda
    runtime.
-   [ ] A modern browser (Chrome, Edge, or Firefox).
-   [ ] AWS Management Console access for the account owner/deployment
    operator.
-   [ ] Stable internet connection.

### Recommended

-   [ ] Docker Desktop with WSL 2 backend on Windows, or Docker Engine
    on Linux/macOS.
-   [ ] AWS CLI v2.
-   [ ] AWS SAM CLI if the team chooses AWS SAM for deployment.
-   [ ] Postman or Bruno, or use VS Code REST Client, for API testing.
-   [ ] GitHub Desktop (optional; command-line Git is sufficient).

### VS Code extensions (optional)

-   Python
-   Pylance
-   ESLint
-   Prettier
-   AWS Toolkit
-   Docker
-   REST Client

Extensions are helpers, not a substitute for installing the actual
runtimes.

## 6.4 Laptop setup checks

Run these commands in a terminal. If a command is not recognised,
install the relevant tool and reopen the terminal.

``` bash
git --version
node --version
npm --version
python --version
docker --version
aws --version
```

On Windows, Python may be available as:

``` powershell
py --version
```

Check Docker:

``` bash
docker run --rm hello-world
```

If Docker Desktop is not installed or cannot start, continue without it.
Do not block the project on Docker.

Check AWS CLI:

``` bash
aws --version
```

The AWS CLI is not needed for every contributor. The account
owner/deployment operator should install it if using CLI-based
deployment.

**Never run `aws configure` with root-user access keys.** Do not create
root access keys. If the team uses CLI deployment, configure a
short-lived role/SSO profile or a properly scoped IAM identity. Never
commit credentials to GitHub.

## 6.5 Proposed repository structure

Create the repository **after the hackathon officially opens**.

``` text
warmreach/
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── README.md
├── backend/
│   ├── handlers/
│   ├── services/
│   ├── models/
│   ├── requirements.txt
│   └── README.md
├── ai/
│   ├── prompts/
│   ├── schemas/
│   └── README.md
├── infrastructure/
│   ├── template.yaml
│   └── README.md
├── sample-data/
│   └── demo-records.json
├── tests/
│   ├── backend/
│   └── matching/
├── docs/
│   ├── architecture.md
│   ├── api-contract.md
│   ├── privacy-and-safety.md
│   └── demo-script.md
├── .gitignore
├── .env.example
└── README.md
```

This is a target structure, not a reason to create empty folders before
the event begins. Use AWS SAM only if the team chooses it and can deploy
with it reliably. If the team uses console setup for the first
deployment, document the actual configuration and do not create a
misleading infrastructure template.

------------------------------------------------------------------------

# 7. TEAM ROLES --- FIXED OWNERSHIP

Use these role names in GitHub issues and the shared team chat. Replace
"Member 1--4" with actual names before work starts.

## Member 1 --- AWS / Backend / Integration Lead

**Owns:** AWS account and deployment coordination, API Gateway, Lambda,
IAM, CloudWatch, backend integration and final cloud deployment.

Primary deliverables: - API contract agreed with all members. - Lambda
backend deployed and reachable through API Gateway. - DynamoDB access
works from Lambda. - Environment variables/configuration are managed
safely. - CloudWatch logs are available. - Frontend is connected to the
deployed API. - Final deployed URL and AWS evidence are ready for the
demo.

## Member 2 --- Frontend / User Experience Lead

**Owns:** React application, responsive layout, volunteer request form,
request dashboard, shelter/resource views, API integration on the client
side.

Primary deliverables: - Mobile-friendly landing/dashboard. - Assistance
request form with validation. - Request list/status view. -
Shelter/resource availability view. - Loading, success, empty, and error
states. - Frontend deployed to Amplify and connected to the backend.

## Member 3 --- AI / Bedrock Lead

**Owns:** Bedrock feasibility check, prompt design, structured
extraction, output validation, human-review interaction, fallback
behaviour.

Primary deliverables: - Selected model and region confirmed. - A small
tested Bedrock invocation. - Strict JSON output schema. - Backend
integration function for report interpretation. - Invalid/unsafe output
handling. - Clear distinction between Bedrock-powered output and
rule-based fallback.

## Member 4 --- Data / Matching / QA / Documentation Lead

**Owns:** DynamoDB data model proposal, synthetic demo records,
deterministic matching logic, test cases, privacy/safety documentation,
demo coordination.

Primary deliverables: - Data model and sample records. - Matching
function with clear rules. - Test cases for matching and request
status. - Synthetic data clearly labelled. - Privacy and limitations
documentation. - README, architecture diagram, demo script, and final
submission checklist.

**Shared rule:** Each person must review the end-to-end application
every day. These are ownership areas, not permission to work in
isolation. Members must communicate blockers immediately.

------------------------------------------------------------------------

# 8. FOUR-DAY EXECUTION PLAN

The hackathon clock starts at the official opening time. The event rules
require the project work to begin during the hackathon window. Planning,
learning, environment setup, and reading documentation beforehand are
different from implementing the project. Follow the official rules and
do not pre-build the project.

## DAY 1 --- THURSDAY, 17 DECEMBER

### Goal: Agree on the interface and get the first complete local workflow working

**Team-wide opening steps** 1. Confirm the hackathon has officially
opened. 2. Re-read the official rules and submission requirements. 3.
Create the GitHub repository now, not before the event opens. 4. Add all
four members as collaborators. 5. Create a project board or GitHub
issues. 6. Agree the MVP and freeze the feature list for Day 1. 7. Agree
the API contract and data shape before separate implementation begins.
8. Add `.gitignore` and `.env.example` immediately. 9. Create the first
real commits. Do not manufacture commit history.

### Member 1 --- AWS / Backend

1.  Create the backend folder and Python virtual environment.
2.  Agree the first API endpoint with Member 2:
    -   `POST /assistance-requests`
    -   `GET /assistance-requests`
    -   `GET /resources`
    -   `PATCH /assistance-requests/{request_id}/status`
3.  Implement a local Python handler/service for creating a request.
4.  Define request validation: required need category, short
    description, status, created time, and a safe location field.
5.  Initially use local mock data or a small in-memory repository if
    DynamoDB is not yet connected.
6.  Return consistent JSON responses and error codes.
7.  Write a short API contract in `docs/api-contract.md`.
8.  Push the backend code and tell Member 2 the exact request/response
    shape.

**Day 1 acceptance test:** A request can be submitted to the local
backend and returned as JSON.

### Member 2 --- Frontend

1.  Create the React + Vite + TypeScript application inside `frontend/`.
2.  Remove unused starter content.
3.  Build a simple responsive layout with:
    -   Header and project name.
    -   Volunteer request form.
    -   Request list/dashboard.
    -   Resource availability section.
4.  Add form validation and clear success/error messages.
5.  Initially connect to Member 1's local/mock API contract.
6.  Do not build complex maps, animations, or elaborate design systems.
7.  Test at desktop and mobile viewport sizes.
8.  Push frontend code and document how to run it.

**Day 1 acceptance test:** A user can fill in the form and see a
successful submission state using the agreed API/mock response.

### Member 3 --- AI / Bedrock

1.  Read the project workflow and agree with Member 4 on the fields the
    AI should extract.
2.  Define a strict structured output schema, for example:
    -   `language`
    -   `summary`
    -   `need_category`
    -   `items_requested`
    -   `location_text`
    -   `missing_information`
    -   `requires_human_review`
3.  Do not make AI choose a real shelter or decide medical/emergency
    severity.
4.  Prepare prompt and validation files under `ai/`.
5.  Check the chosen AWS region's Bedrock model catalogue and pricing.
6.  Confirm that the account has permission to invoke the chosen model.
7.  If safe and cost-approved, perform a minimal test invocation after
    the team has approved it.
8.  If Bedrock is unavailable, implement a clearly labelled
    interface/stub and document the fallback plan. Do not spend all of
    Day 1 fighting model permissions.

**Day 1 acceptance test:** The schema and prompt are agreed; the team
knows whether Bedrock is available in the selected account/region.

### Member 4 --- Data / Matching / QA / Documentation

1.  Agree with Member 1 on the initial request and resource data
    structures.
2.  Create clearly synthetic demo records for:
    -   Shelters
    -   Blankets/warm clothing
    -   Food support
    -   Volunteer availability
3.  Label every sample record `DEMO DATA`.
4.  Define a deterministic matching rule using need category, service
    area, and available capacity.
5.  Write at least five matching test scenarios, including no available
    resource and insufficient capacity.
6.  Write privacy and safety rules in `docs/privacy-and-safety.md`.
7.  Create a simple architecture diagram draft in
    `docs/architecture.md`.
8.  Create GitHub issues for integration blockers and missing work.

**Day 1 acceptance test:** The team has one shared data contract,
synthetic sample records, and a testable matching rule.

### Day 1 team integration checkpoint

At the end of Day 1: - \[ \] All four members' code is in GitHub. - \[
\] Frontend and backend use the same API contract. - \[ \] Local request
submission works. - \[ \] Sample resources are available. - \[ \]
Bedrock availability is known or a fallback is agreed. - \[ \] No
secrets or real vulnerable-person data are committed.

------------------------------------------------------------------------

## DAY 2 --- FRIDAY, 18 DECEMBER

### Goal: Deploy the core application on AWS

### Member 1 --- AWS / Backend

1.  Confirm the AWS account, region, credits, and budget again.
2.  Create the DynamoDB table(s) using the simplest workable design.
3.  Create the Lambda function(s) for request creation, listing,
    resource listing, and status updates.
4.  Configure the Lambda execution role with only the DynamoDB
    permissions required by the application.
5.  Create the API Gateway HTTP API and connect the routes to Lambda.
6.  Configure CORS for the Amplify frontend origin. Do not use
    unrestricted CORS in the final version if a specific frontend origin
    can be configured.
7.  Deploy the backend.
8.  Test each endpoint with Postman/Bruno/curl.
9.  Open CloudWatch Logs and verify that the Lambda invocation is
    visible.
10. Share the API base URL with Member 2 through the team's agreed
    secure channel. API URLs are not secret, but credentials are.

**Day 2 acceptance test:** A deployed API can create and retrieve a
request stored in DynamoDB.

### Member 2 --- Frontend

1.  Replace the local/mock API with the deployed API base URL.
2.  Keep environment-specific URLs in frontend environment
    configuration, not scattered through source files.
3.  Implement:
    -   Submit request
    -   List requests
    -   View available resources
    -   Update/display request status as supported by the API
4.  Add loading indicators and user-friendly errors for API failures.
5.  Ensure no AWS secret keys or privileged credentials are included in
    browser code.
6.  Deploy the frontend using Amplify Hosting, connecting the GitHub
    repository/branch.
7.  Verify the Amplify URL from a separate browser session.
8.  Test the application on a phone-sized viewport and a desktop
    browser.

**Day 2 acceptance test:** The public Amplify URL can submit a request
that is stored by the deployed AWS backend.

### Member 3 --- AI / Bedrock

1.  Confirm Bedrock region and model access again.
2.  Confirm the model's input/output limits and current pricing.
3.  Implement a small backend-side Bedrock invocation function. Do not
    call Bedrock directly from the public browser.
4.  Send only the minimum report text needed for extraction.
5.  Ask for structured output matching the agreed schema.
6.  Parse the response and validate every field.
7.  Reject malformed JSON, unexpected categories, missing fields, and
    overlong outputs.
8.  Ensure the result is marked `requires_human_review: true`.
9.  Add timeouts and graceful error handling.
10. If the model cannot be used, return a clear "AI interpretation
    unavailable" response and use the deterministic fallback.

**Day 2 acceptance test:** A backend-side test can call Bedrock and
return validated structured output, or the documented fallback is
functioning.

### Member 4 --- Data / Matching / QA / Documentation

1.  Finalise the DynamoDB data model with Member 1.
2.  Prepare seed data in a repeatable JSON format.
3.  Implement the deterministic matching function and tests.
4.  Ensure matching does not treat unavailable capacity as available.
5.  Test:
    -   Matching resource exists.
    -   No resource matches.
    -   Capacity is zero.
    -   Request category is missing.
    -   Duplicate request is submitted.
    -   Request is already closed.
6.  Review the public interface for accidental personal-data exposure.
7.  Update the architecture diagram to show the real AWS services
    actually deployed.
8.  Document how sample data is generated and why it is synthetic.

**Day 2 acceptance test:** Matching tests pass and the deployed system's
data model matches the documentation.

### Day 2 team integration checkpoint

-   [ ] Amplify frontend is deployed.
-   [ ] API Gateway routes reach Lambda.
-   [ ] Lambda reads/writes DynamoDB.
-   [ ] CloudWatch shows actual invocations.
-   [ ] Frontend can submit and retrieve real demo requests through AWS.
-   [ ] No secrets are in GitHub or frontend bundles.
-   [ ] Current spend/credits have been checked.

------------------------------------------------------------------------

## DAY 3 --- SATURDAY, 19 DECEMBER

### Goal: Complete the end-to-end workflow and add the AI-assisted feature

### Member 1 --- AWS / Backend

1.  Review all backend endpoints and standardise error responses.
2.  Add request status transitions and validation.
3.  Add request identifiers and timestamps.
4.  Add idempotency/duplicate-submission protection where feasible.
5.  Tighten IAM policies and API permissions.
6.  Restrict CORS to the deployed frontend origin.
7.  Review CloudWatch logs for errors and remove unnecessary sensitive
    data from logs.
8.  Help Member 3 integrate Bedrock with the request workflow.
9.  Test the complete deployed path from frontend to API Gateway,
    Lambda, DynamoDB, and back.
10. Write down the actual AWS resources and their purpose for the demo.

**Day 3 acceptance test:** The deployed system supports request
submission, retrieval, matching response, and status update.

### Member 2 --- Frontend

1.  Complete the request dashboard and resource list.
2.  Add a human-review step showing the extracted report fields before
    submission/assignment.
3.  Show matching suggestions with an explicit "suggested" label.
4.  Show request states clearly: Pending, Reviewed, Assigned, Assisted,
    Closed.
5.  Add useful empty/loading/error states.
6.  Add a clear note that demo records are synthetic and availability is
    not a real-time guarantee.
7.  If time allows, add basic offline shell caching or a locally queued
    draft. Do not risk the working online flow for an unfinished offline
    feature.
8.  Test on a real mobile browser if available.
9.  Fix layout and accessibility issues: labels, contrast, keyboard
    navigation, and readable text.

**Day 3 acceptance test:** A user can understand the request lifecycle
without needing a developer to explain the screen.

### Member 3 --- AI / Bedrock

1.  Integrate Bedrock extraction with the backend request-creation
    workflow.
2.  Keep the AI output separate from the original user-submitted report.
3.  Validate output against the JSON schema.
4.  Add a human confirmation step before the structured result is used.
5.  Test at least:
    -   English report.
    -   Another language the team can reliably evaluate.
    -   Incomplete report.
    -   Ambiguous report.
    -   Irrelevant/non-assistance text.
    -   Malformed or unexpected model output.
6.  Ensure the model does not invent a shelter, capacity, location, or
    confirmed responder.
7.  Add a fallback for Bedrock errors, rate limits, or unavailable
    models.
8.  Record the exact model identifier and region in the project
    documentation if appropriate.
9.  Keep prompts and output schemas in GitHub; never commit credentials
    or private user data.
10. Prepare a short explanation of what Bedrock does and what remains
    human-controlled.

**Day 3 acceptance test:** A report can be interpreted by Bedrock,
validated, shown for human confirmation, and passed into the existing
workflow. If not, the fallback is clearly labelled and works.

### Member 4 --- Data / Matching / QA / Documentation

1.  Run the full test suite against the integrated backend.
2.  Verify matching results against expected outcomes.
3.  Test role/permission boundaries if Cognito is implemented.
4.  Test malformed inputs, very long text, empty values, duplicate
    submissions, and unavailable resources.
5.  Review privacy and safety wording with all team members.
6.  Create a concise README with:
    -   Problem
    -   Solution
    -   Target users
    -   Workflow
    -   Architecture
    -   AWS services and what each one does
    -   AI use and safeguards
    -   Local setup
    -   Deployment overview
    -   Demo-data disclaimer
    -   Limitations
    -   Team contributions
    -   Credits/licences
7.  Prepare the demo script and shot list.
8.  Capture screenshots of the deployed app and AWS console evidence,
    avoiding account IDs, personal details, credentials, or
    billing-sensitive information.

**Day 3 acceptance test:** The README and test evidence accurately
describe the working application, not planned features.

### Day 3 team integration checkpoint

-   [ ] One full workflow works from the public frontend.
-   [ ] Bedrock is genuinely invoked if the team claims an AI feature.
-   [ ] AI output is validated and human-reviewed.
-   [ ] Deterministic matching works.
-   [ ] Privacy and synthetic-data disclaimers are visible.
-   [ ] README reflects implemented features only.
-   [ ] No critical bugs remain unresolved.

------------------------------------------------------------------------

## DAY 4 --- SUNDAY, 20 DECEMBER

### Goal: Stabilise, record the demo, and submit before the deadline

**Do not add major new features on Day 4.** Prioritise reliability and a
clear demonstration.

### Member 1 --- AWS / Backend

1.  Freeze backend features.
2.  Run the deployed API smoke tests.
3.  Check Lambda errors, API Gateway responses, DynamoDB records, and
    CloudWatch logs.
4.  Verify the public frontend can reach the API.
5.  Check IAM permissions and ensure no temporary broad permissions
    remain.
6.  Confirm there are no unused high-cost resources.
7.  Review Billing, credits, budget status, and Free Tier usage.
8.  Write the final AWS architecture/service list.
9.  Be ready to show a real Lambda invocation and DynamoDB record in the
    demo, without exposing sensitive account information.

**Day 4 acceptance test:** Deployed AWS backend is stable and the team
can show actual AWS execution.

### Member 2 --- Frontend

1.  Freeze the frontend feature set.
2.  Test every visible button and form.
3.  Test the demo workflow from a fresh browser session.
4.  Fix broken links, overflow, spelling, and layout issues.
5.  Ensure loading, error, and empty states do not look broken.
6.  Verify the Amplify deployment is the latest intended commit.
7.  Prepare the browser tabs and exact sequence for the demo recording.
8.  Do not add untested features immediately before recording.

**Day 4 acceptance test:** The public application is easy to understand
and the full user journey can be recorded without manual code changes.

### Member 3 --- AI / Bedrock

1.  Freeze prompts and model settings.
2.  Run the exact report that will be used in the demo.
3.  Confirm Bedrock is invoked successfully in the deployed environment.
4.  Confirm the returned structure is valid and the human-review step is
    visible.
5.  Prepare a backup demo report and a clearly labelled fallback in case
    model invocation fails during recording.
6.  Ensure the team does not claim AI capabilities that are not visible
    in the submitted demo.
7.  Provide a concise explanation of model use, validation, and
    limitations for the README/video.

**Day 4 acceptance test:** The AI demonstration is reproducible, or the
team has a transparent fallback and does not misrepresent it.

### Member 4 --- QA / Documentation / Submission Lead

1.  Run the final acceptance checklist with all members.
2.  Confirm the GitHub repository is public if the event requires a
    public repository.
3.  Confirm README links and setup steps work.
4.  Confirm the repository contains no `.env`, credentials, API keys,
    private documents, or real vulnerable-person records.
5.  Confirm each external library, model, dataset, API, and AI coding
    tool is credited as required.
6.  Check that Git commit history reflects genuine work during the
    event.
7.  Coordinate the three-minute demo recording.
8.  Upload the video to YouTube as public or unlisted, according to
    event rules.
9.  Open the video link in a signed-out/private browser to verify that
    judges can view it.
10. Complete the hackathon submission form once for the team.
11. Verify the form's confirmation page/email and save the confirmation.
12. Do not wait until the final minute. Submit with a time buffer.

**Day 4 acceptance test:** Public repository, working demo video,
accurate write-up, and submission confirmation are all available.

### Day 4 final team checklist

-   [ ] Public GitHub repository is accessible.
-   [ ] README is complete and truthful.
-   [ ] Demo video is no longer than the event's maximum duration.
-   [ ] Video is accessible to viewers who are not signed into the
    team's account.
-   [ ] Video shows the actual application workflow.
-   [ ] Video shows AWS services genuinely being used.
-   [ ] AI is shown only if it actually works.
-   [ ] Limitations and synthetic-data status are stated.
-   [ ] All four members' contributions are documented.
-   [ ] No secrets or sensitive records are exposed.
-   [ ] Hackathon submission form has been submitted.
-   [ ] Submission confirmation has been saved.
-   [ ] AWS resources and costs have been reviewed.

------------------------------------------------------------------------

# 9. API CONTRACT --- START SIMPLE AND KEEP IT CONSISTENT

The team must agree the contract before separate components are built.
The exact schema may be refined, but all four members must update the
same document when it changes.

## 9.1 Example assistance request

``` json
{
  "request_id": "demo-req-001",
  "description": "A person near the bus stand needs a warm blanket.",
  "need_category": "blanket",
  "items_requested": ["blanket"],
  "location_text": "Demo Bus Stand Area",
  "language": "en",
  "status": "PENDING_REVIEW",
  "is_demo_data": true,
  "created_at": "2026-12-17T10:00:00Z"
}
```

This is an example only. Use generated demo IDs and synthetic locations.
Do not place a real person's name, phone number, or precise location in
the public demo.

## 9.2 Example resource record

``` json
{
  "resource_id": "demo-resource-001",
  "resource_type": "blanket",
  "display_name": "Demo blanket stock",
  "service_area": "Demo Bus Stand Area",
  "available_quantity": 10,
  "availability_status": "DEMO_AVAILABLE",
  "is_demo_data": true
}
```

## 9.3 Suggested routes

  --------------------------------------------------------------------------------------------
  Method                  Route                                        Purpose
  ----------------------- -------------------------------------------- -----------------------
  POST                    `/assistance-requests`                       Create a request

  GET                     `/assistance-requests`                       List requests

  GET                     `/assistance-requests/{request_id}`          Get one request

  PATCH                   `/assistance-requests/{request_id}/status`   Update request status

  GET                     `/resources`                                 List available
                                                                       resources

  POST                    `/interpret-report`                          Optional Bedrock
                                                                       interpretation endpoint
  --------------------------------------------------------------------------------------------

Do not expose an unauthenticated public endpoint that lets anyone update
a request to "assisted" or change shelter capacity. Add
authentication/authorisation before treating those actions as trusted.

------------------------------------------------------------------------

# 10. SECURITY, PRIVACY, AND COST RULES

## 10.1 Secrets and GitHub

Never commit: - AWS root password or MFA recovery codes. - AWS access
key IDs or secret access keys. - `.env` files containing credentials. -
Bedrock/API credentials. - Payment details. - Private student
verification documents. - Personal information about vulnerable
people. - Private shelter records without permission.

Use `.env.example` with placeholder values only. Add `.env` to
`.gitignore`. If a secret is accidentally pushed, revoke/rotate it
immediately; deleting it in a later commit does not make the leaked
secret safe.

## 10.2 AWS permissions

-   Do not use the root user for application development.
-   Do not attach `AdministratorAccess` to application Lambda roles.
-   Give Lambda only the specific DynamoDB actions and table resources
    it needs.
-   Keep Bedrock invocation permissions limited to the intended model
    where feasible.
-   Keep S3 buckets private unless there is a documented reason
    otherwise.
-   Do not put AWS credentials in React/browser code.
-   Review IAM changes before deployment.

## 10.3 Cost controls

-   Check the budget and credits before creating resources.
-   Avoid NAT Gateways, load balancers, always-on EC2 instances, and
    large provisioned databases for this MVP unless absolutely
    necessary.
-   Prefer serverless services and small demo workloads.
-   Bedrock model calls can incur charges; test with short inputs and
    limited calls.
-   Do not assume all services or model calls are covered by promotional
    credits.
-   Delete unused resources after the hackathon if the team does not
    intend to keep the demo online.
-   Check the account's actual billing view rather than relying on
    estimates alone.

## 10.4 Responsible AI

-   Bedrock extracts and summarises information; it does not decide who
    deserves help.
-   Do not use AI to diagnose medical conditions.
-   Do not let AI autonomously dispatch responders or confirm shelter
    capacity.
-   Display extracted fields for human confirmation.
-   Validate model output before storing or using it.
-   Do not send unnecessary personal data to the model.
-   Keep a deterministic fallback and label it honestly.

------------------------------------------------------------------------

# 11. THREE-MINUTE DEMO VIDEO PLAN

The event judges evaluate the submitted material. Do not rely on
features that are not shown in the video.

  -----------------------------------------------------------------------
  Time                    What to show            Who can narrate
  ----------------------- ----------------------- -----------------------
  0:00--0:20              The cold-wave           Member 4
                          assistance coordination 
                          problem and intended    
                          users                   

  0:20--0:50              Volunteer submits a     Member 2
                          synthetic assistance    
                          report                  

  0:50--1:15              Bedrock interprets the  Member 3
                          report; show structured 
                          output and human review 
                          (only if working)       

  1:15--1:50              Resource matching and   Member 4
                          available demo          
                          resources               

  1:50--2:15              Request status changes  Member 2
                          through the workflow    

  2:15--2:40              Show actual AWS         Member 1
                          services: Amplify, API  
                          Gateway, Lambda,        
                          DynamoDB, CloudWatch,   
                          and Bedrock if used     

  2:40--3:00              Impact, limitations,    Member 4
                          synthetic data, and     
                          future work             
  -----------------------------------------------------------------------

### Recording rules

-   Use a clean browser profile with no personal tabs or notifications.
-   Use synthetic records only.
-   Show the deployed application, not only slides or screenshots.
-   Show AWS working, not just AWS logos or an architecture diagram.
-   Do not expose AWS account IDs, email addresses, credentials, billing
    details, or private console information.
-   Keep the video within the event's stated limit.
-   Upload to YouTube as public or unlisted, then test in a signed-out
    browser.
-   Do not claim live partnerships, real-time capacity, or production
    emergency response unless those are genuinely implemented and
    verified.

------------------------------------------------------------------------

# 12. WHAT NOT TO BUILD IN FOUR DAYS

Do not spend time on these unless the complete MVP is already stable:

-   A native Android/iOS application.
-   A complex GIS platform or live map with unverified location data.
-   Real-time IMD/weather integration unless an appropriate reliable
    source is confirmed and integrated.
-   A production emergency dispatch system.
-   Medical diagnosis or hypothermia prediction.
-   Blockchain, microservices, Kubernetes, or a complex event-driven
    architecture.
-   An always-on EC2 deployment just to say the project uses cloud
    computing.
-   Multiple AI agents.
-   A large admin analytics suite.
-   Real user registration and sensitive data collection before
    privacy/access controls exist.

The project should demonstrate one useful, coherent workflow. Do not add
technology merely to increase the number of tools in the architecture.

------------------------------------------------------------------------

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
