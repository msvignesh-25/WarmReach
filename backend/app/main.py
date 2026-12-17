import hashlib
import json

from datetime import datetime, timezone
from uuid import uuid4, UUID
from typing import Literal

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field


# --------------------------------------------------
# Application initialization
# --------------------------------------------------

app = FastAPI(
    title="WarmReach API",
    description="Backend API for winter assistance coordination.",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)


# --------------------------------------------------
# Request and response schemas
# --------------------------------------------------

NeedCategory = Literal[
    "blanket",
    "warm_clothing",
    "food",
    "shelter",
    "other"
]

RequestStatus = Literal[
    "PENDING_REVIEW",
    "REVIEWED",
    "ASSIGNED",
    "ASSISTED",
    "CLOSED"
]


class AssistanceRequestCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    description: str = Field(min_length=10, max_length=1000)
    need_category: NeedCategory
    items_requested: list[str] = Field(min_length=1, max_length=10)
    location_text: str = Field(min_length=2, max_length=120)
    language: str = Field(default="en", min_length=2, max_length=10)


class AssistanceRequest(BaseModel):
    request_id: str
    description: str
    need_category: NeedCategory
    items_requested: list[str]
    location_text: str
    language: str
    status: RequestStatus
    is_demo_data: bool
    created_at: str
    version:int


class StatusUpdate(BaseModel):
    status: RequestStatus
    expected_version: int = Field(ge=1)

class SyncEventCreate(BaseModel):
    event_id: UUID
    event_type: Literal["ASSISTANCE_REQUEST_CREATED"]
    schema_version: Literal[1]
    client_created_at: datetime
    payload: AssistanceRequestCreate

class SyncEventResponse(BaseModel):
    event_id: UUID
    request_id: str
    result: Literal["ACCEPTED", "ALREADY_PROCESSED"]
    duplicate: bool
    server_received_at: datetime
    version: int


# --------------------------------------------------
# Temporary in-memory storage
# --------------------------------------------------

requests_store: dict[str, dict] = {}
events_store: dict[str, dict] = {}

# Synthetic records only. These are not real shelter
# or resource availability claims.

resources_store = [
    {
        "resource_id": "demo-resource-001",
        "resource_type": "blanket",
        "display_name": "Demo blanket stock",
        "service_area": "Demo Bus Stand Area",
        "available_quantity": 10,
        "availability_status": "DEMO_AVAILABLE",
        "is_demo_data": True
    },
    {
        "resource_id": "demo-resource-002",
        "resource_type": "warm_clothing",
        "display_name": "Demo warm clothing stock",
        "service_area": "Demo Central Area",
        "available_quantity": 5,
        "availability_status": "DEMO_AVAILABLE",
        "is_demo_data": True
    }
]

# -------------------------------------------------
# Payload Hashing Function
# -------------------------------------------------

def calculate_payload_hash(event: SyncEventCreate) -> str:
    event_content = {
        "event_type": event.event_type,
        "schema_version": event.schema_version,
        "payload": event.payload.model_dump(mode="json")
    }

    canonical_content = json.dumps(
        event_content,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False
    )

    return hashlib.sha256(
        canonical_content.encode("utf-8")
    ).hexdigest()

# --------------------------------------------------
# Allowed request status transitions
# --------------------------------------------------

allowed_transitions = {
    "PENDING_REVIEW": ["REVIEWED", "CLOSED"],
    "REVIEWED": ["ASSIGNED", "CLOSED"],
    "ASSIGNED": ["ASSISTED", "CLOSED"],
    "ASSISTED": ["CLOSED"],
    "CLOSED": []
}


# --------------------------------------------------
# Health endpoint
# --------------------------------------------------

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "WarmReach API"
    }


# --------------------------------------------------
# Create assistance request
# --------------------------------------------------

@app.post(
    "/assistance-requests",
    response_model=AssistanceRequest,
    status_code=201
)
def create_assistance_request(
    request: AssistanceRequestCreate
):

    request_id = str(uuid4())

    new_request = {
        "request_id": request_id,
        **request.model_dump(),
        "status": "PENDING_REVIEW",
        "is_demo_data": True,
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "version":1
    }

    requests_store[request_id] = new_request

    return new_request


# --------------------------------------------------
# Retrieve all assistance requests
# --------------------------------------------------

@app.get("/assistance-requests")
def get_all_requests():

    items = list(requests_store.values())

    return {
        "items": items,
        "count": len(items)
    }


# --------------------------------------------------
# Retrieve a specific request
# --------------------------------------------------

@app.get("/assistance-requests/{request_id}")
def get_request(request_id: str):

    request = requests_store.get(request_id)

    if request is None:
        raise HTTPException(
            status_code=404,
            detail="Assistance request not found."
        )

    return request


# --------------------------------------------------
# Update request status
# --------------------------------------------------

@app.patch("/assistance-requests/{request_id}/status")
def update_request_status(
    request_id: str,
    update: StatusUpdate
):

    request = requests_store.get(request_id)

    if request is None:
        raise HTTPException(
            status_code=404,
            detail="Assistance request not found."
        )
    current_version = request["version"]

    # Check whether the client is using the latest version
    if update.expected_version != current_version:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Request has been modified by another user.",
                "current_version": current_version,
                "expected_version": update.expected_version
            }
        )

    current_status = request["status"]
    new_status = update.status

    # No state change is required
    if new_status == current_status:
        return request

    # Validate status transition
    if new_status not in allowed_transitions[current_status]:
        raise HTTPException(
            status_code=409,
            detail="Invalid request status transition."
        )

    # Update status and increment version
    request["status"] = new_status
    request["version"] += 1

    return request

# -------------------------------------------------
# Implement Sync Endpoint
# -------------------------------------------------

@app.post(
    "/v1/sync/events",
    response_model=SyncEventResponse,
    status_code=201
)
def sync_event(event: SyncEventCreate, response:Response):

    event_id = str(event.event_id)

    payload_hash = calculate_payload_hash(event)

    # Check whether this event was already processed
    existing_event = events_store.get(event_id)

    if existing_event is not None:

        # Same event ID, different content
        if existing_event["payload_hash"] != payload_hash:
            raise HTTPException(
                status_code=409,
                detail="Event ID already exists with different content."
            )

        response.status_code = 200

        # Same event ID, same content: acknowledge duplicate
        return {
            "event_id": event_id,
            "request_id": existing_event["request_id"],
            "result": "ALREADY_PROCESSED",
            "duplicate": True,
            "server_received_at": existing_event["server_received_at"],
            "version": existing_event["version"]
        }

    # New event: create an assistance request
    request_id = str(uuid4())

    server_received_at = datetime.now(timezone.utc)

    new_request = {
        "request_id": request_id,
        **event.payload.model_dump(),
        "status": "PENDING_REVIEW",
        "is_demo_data": True,
        "created_at": server_received_at.isoformat(),
        "version": 1
    }

    # Store the assistance request
    requests_store[request_id] = new_request

    # Store the processed event
    events_store[event_id] = {
        "payload_hash": payload_hash,
        "request_id": request_id,
        "server_received_at": server_received_at,
        "version": 1
    }

    return {
        "event_id": event_id,
        "request_id": request_id,
        "result": "ACCEPTED",
        "duplicate": False,
        "server_received_at": server_received_at,
        "version": 1
    }


# --------------------------------------------------
# Retrieve available demo resources
# --------------------------------------------------

@app.get("/resources")
def get_resources():

    return {
        "items": resources_store,
        "count": len(resources_store)
    }
