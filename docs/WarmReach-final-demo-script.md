# WarmReach — Final Demo Video Script & Narration

Matches [WarmReach-final-demo.mp4](WarmReach-final-demo.mp4) (`1920×1080`, `30 fps`, **2m 50s** / `169.8s`) and [WarmReach-final-demo.srt](WarmReach-final-demo.srt).

---

## Part 1 — Problem & Motivation (`0:00 – 0:31`)
> During severe cold waves, community volunteers are often the first to identify people who need blankets, warm clothing, food, or shelter. But coordination breaks down fast: volunteers and coordinators work across disconnected tools, inventory counts go stale, and two coordinators can accidentally promise the same stock at the same time — while field connectivity drops right when reports need to be sent. WarmReach is a community-powered coordination prototype built specifically to solve reliable resource allocation and resilient field reporting.

---

## Part 2 — Solution & Architecture (`0:31 – 1:05`)
> WarmReach pairs a volunteer-assisted React progressive web app with a serverless AWS backend in Mumbai. Volunteers capture assistance reports even when offline; the app persists each report locally in IndexedDB with a stable event ID and synchronizes it once connectivity returns. Requests flow through API Gateway to a Python FastAPI backend on AWS Lambda, secured by Amazon Cognito role-based access control. Every inventory reservation, recovery, reconciliation, and status change runs as an atomic conditional transaction in DynamoDB, preventing oversubscription.

---

## Part 3 — Live Application Walkthrough (`1:05 – 2:05`)
> Here is the live WarmReach application running with synthetic demo data. First, the coordinator opens the coordination desk, registers North Community Shelter Point, and adds four blankets — showing four available and zero reserved. Next, the volunteer switches to offline mode, submits a report for two blankets, and reloads the page. The report stays safely queued in IndexedDB as `PENDING_SYNC`. Once connectivity returns, it syncs automatically. Back on the coordination desk, the coordinator reviews the request, reserves two blankets, and assigns the volunteer. Available stock drops immediately to two available and two reserved. The volunteer accepts the assignment, records collection, and reports delivery. The coordinator verifies delivery and closes the request at version five. Finally, for exception handling, the coordinator assigns a second request and uses the inline recovery form to release the uncollected reservation — returning the stock straight back to available and the request back to reviewed.

---

## Part 4 — Technical Validation (`2:05 – 2:39`)
> Behind the interface, WarmReach is backed by automated reliability verification. One hundred and seventeen Python tests, four end-to-end Chrome browser scenarios, and both GitHub Actions CI runs passed cleanly. Against the live AWS deployment in `ap-south-1`, all thirty-one acceptance checks passed — confirming anonymous `401` rejections, volunteer `403` role boundaries, idempotent sync replay, a concurrent allocation race returning one `201` and one `409` with zero oversubscription, recovery, reconciliation, and full versioned audit trails in DynamoDB.

---

## Part 5 — Closing & Team Credits (`2:39 – 2:50`)
> WarmReach brings reliable resource coordination, controlled atomic allocation, full versioned traceability, and resilient offline field reporting to cold-wave community outreach. Thank you for watching.
