# WarmReach API Contract

**Status: DRAFT — all four members must agree before implementation.**

This document is the shared source of truth for frontend/backend interfaces. Discuss changes with affected members and record material decisions in `docs/decisions.md`.

## Base URL

Proposed local URL:

```text
http://127.0.0.1:8000
```

Record the deployed API URL here after AWS deployment.

## Routes

| Method | Route | Purpose |
|---|---|---|
| POST | `/assistance-requests` | Create a request |
| GET | `/assistance-requests` | List requests |
| GET | `/assistance-requests/{request_id}` | Retrieve one request |
| PATCH | `/assistance-requests/{request_id}/status` | Update status |
| GET | `/resources` | List resources |
| POST | `/interpret-report` | Optional Bedrock interpretation; add only after schema agreement |

## Create request

`POST /assistance-requests`

Example request:

```json
{
  "description": "A person near the bus stand needs a warm blanket.",
  "need_category": "blanket",
  "items_requested": ["blanket"],
  "location_text": "Demo Bus Stand Area",
  "language": "en"
}
```

Backend generates the ID, timestamp, initial status and demo flag.

Proposed `201 Created` response:

```json
{
  "request_id": "generated-id",
  "description": "A person near the bus stand needs a warm blanket.",
  "need_category": "blanket",
  "items_requested": ["blanket"],
  "location_text": "Demo Bus Stand Area",
  "language": "en",
  "status": "PENDING_REVIEW",
  "is_demo_data": true,
  "created_at": "ISO-8601 timestamp"
}
```

## List requests

`GET /assistance-requests`

Proposed response:

```json
{
  "items": [],
  "count": 0
}
```

## Get one request

`GET /assistance-requests/{request_id}`

Return the request or a consistent `404 Not Found` error.

## Update request status

`PATCH /assistance-requests/{request_id}/status`

Example:

```json
{
  "status": "ASSIGNED"
}
```

Proposed statuses:

- `PENDING_REVIEW`
- `REVIEWED`
- `ASSIGNED`
- `ASSISTED`
- `CLOSED`

Backend validates transitions. Do not let an unauthenticated public user make trusted status changes in a production deployment.

## List resources

`GET /resources`

Proposed response:

```json
{
  "items": [
    {
      "resource_id": "demo-resource-001",
      "resource_type": "blanket",
      "display_name": "Demo blanket stock",
      "service_area": "Demo Bus Stand Area",
      "available_quantity": 10,
      "availability_status": "DEMO_AVAILABLE",
      "is_demo_data": true
    }
  ],
  "count": 1
}
```

Label every synthetic record `DEMO DATA`. Never present demo availability as real.

## Common error format

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "A short, user-safe explanation."
  }
}
```

Use suitable HTTP status codes such as `400`, `404`, `409` and `500`. Do not expose stack traces or secrets.

## AI boundary

Member 1 and Member 3 must agree on the input/output schema before adding `/interpret-report`. Bedrock must be called server-side, not directly from browser code. Validate output and require human review. AI must not invent shelter availability, a responder or a precise location.

## Privacy

Use synthetic data. Do not expose names, phone numbers, photos or precise locations of vulnerable people. Collect only what is necessary.
