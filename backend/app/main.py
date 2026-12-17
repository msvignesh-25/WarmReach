
from datetime import datetime, timezone
from uuid import uuid4
from typing import Literal

from fastapi import FastAPI, HTTPException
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


class StatusUpdate(BaseModel):
    status: RequestStatus


# --------------------------------------------------
# Temporary in-memory storage
# --------------------------------------------------

requests_store: dict[str, dict] = {}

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
        ).isoformat()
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

    current_status = request["status"]
    new_status = update.status

    if new_status == current_status:
        return request

    if new_status not in allowed_transitions[current_status]:
        raise HTTPException(
            status_code=409,
            detail="Invalid request status transition."
        )

    request["status"] = new_status

    return request


# --------------------------------------------------
# Retrieve available demo resources
# --------------------------------------------------

@app.get("/resources")
def get_resources():

    return {
        "items": resources_store,
        "count": len(resources_store)
    }
