import hashlib
import json
import os
import logging
from threading import RLock
from .storage import StorageConfigurationError, StorageUnavailable, store
from functools import lru_cache
from urllib.parse import urlparse

from datetime import datetime, timezone
from uuid import uuid4, UUID
from typing import Literal

import jwt
from jwt import PyJWKClient
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, model_validator


# --------------------------------------------------
# Application initialization
# --------------------------------------------------

app = FastAPI(
    title="WarmReach API",
    description="Backend API for winter assistance coordination.",
    version="0.1.0"
)

class BodyLimit:
    """Bound the bytes received by FastAPI even for streaming uploads."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in ("POST", "PATCH"):
            return await self.app(scope, receive, send)
        remaining = 64 * 1024

        async def bounded_receive():
            nonlocal remaining
            message = await receive()
            remaining -= len(message.get("body", b""))
            if remaining < 0:
                raise HTTPException(413, "Request exceeds 64 KiB.")
            return message

        await self.app(scope, bounded_receive, send)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Do not reflect submitted report text or credentials in validation responses.
    return JSONResponse(status_code=422, content={"detail": [
        {"loc": error["loc"], "type": error["type"]} for error in exc.errors()
    ]})


app.add_middleware(BodyLimit)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.exception_handler(StorageUnavailable)
async def storage_unavailable(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Storage is temporarily unavailable."},
                        headers={"Retry-After": "1"})


@app.exception_handler(StorageConfigurationError)
async def storage_configuration_error(request, exc):
    return JSONResponse(status_code=500,
                        content={"detail": "Storage configuration requires operator attention."})


# Authentication supports local HS256 tokens and Cognito RS256 tokens.
# Configure only one verifier: a local secret or a Cognito JWKS URL.
bearer_scheme = HTTPBearer(auto_error=False)

# Roles accepted from signed JWT claims. Cognito groups should use these exact
# lowercase names; local issuers may use the `role` claim with the same values.
SUPPORTED_ROLES = frozenset({"volunteer", "coordinator"})


@lru_cache(maxsize=4)
def _jwks_client(url: str) -> PyJWKClient:
    return PyJWKClient(url)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail="Invalid or missing authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def validate_auth_configuration() -> None:
    """Fail startup when the token verifier is missing or ambiguous."""
    issuer = os.getenv("AUTH_JWT_ISSUER")
    audience = os.getenv("AUTH_JWT_AUDIENCE")
    jwks_url = os.getenv("AUTH_JWT_JWKS_URL")
    secret = os.getenv("AUTH_JWT_SECRET")

    if not issuer or not audience:
        raise RuntimeError("AUTH_JWT_ISSUER and AUTH_JWT_AUDIENCE must be configured.")
    if bool(jwks_url) == bool(secret):
        raise RuntimeError("Configure exactly one of AUTH_JWT_JWKS_URL or AUTH_JWT_SECRET.")
    if secret and len(secret) < 32:
        raise RuntimeError("AUTH_JWT_SECRET must contain at least 32 characters.")
    if jwks_url:
        parsed_url = urlparse(jwks_url)
        if parsed_url.scheme != "https" or not parsed_url.netloc:
            raise RuntimeError("AUTH_JWT_JWKS_URL must be an HTTPS URL.")


app.router.add_event_handler("startup", validate_auth_configuration)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized()

    token = credentials.credentials
    issuer = os.getenv("AUTH_JWT_ISSUER")
    audience = os.getenv("AUTH_JWT_AUDIENCE")
    jwks_url = os.getenv("AUTH_JWT_JWKS_URL")
    secret = os.getenv("AUTH_JWT_SECRET")

    try:
        if not issuer or not audience or bool(jwks_url) == bool(secret):
            raise _unauthorized()
        if jwks_url:
            signing_key = _jwks_client(jwks_url).get_signing_key_from_jwt(token).key
            algorithms = ["RS256"]
        elif secret and len(secret) >= 32:
            signing_key = secret
            algorithms = ["HS256"]
        else:
            raise _unauthorized()

        claims = jwt.decode(
            token,
            signing_key,
            algorithms=algorithms,
            issuer=issuer,
            audience=None if jwks_url else audience,
            options={
                "require": ["exp", "sub"],
                "verify_iss": True,
                "verify_aud": not jwks_url,
            },
        )
        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject.strip():
            raise _unauthorized()
        if jwks_url:
            # Cognito access tokens use client_id and token_use=access. An ID
            # token's aud claim must not make it valid for API authorization.
            if claims.get("token_use") != "access" or claims.get("client_id") != audience:
                raise _unauthorized()
    except HTTPException:
        raise
    except Exception as exc:
        # Includes malformed, expired, bad-signature and JWKS lookup failures.
        raise _unauthorized() from exc

    # Select the role source using the verifier that authenticated this token.
    # Never combine a provider's roles with an unrelated signed claim.
    if jwks_url:
        roles = claims.get("cognito:groups", [])
    else:
        roles = [claims.get("role")]
    if not isinstance(roles, list) or not all(isinstance(role, str) for role in roles):
        raise HTTPException(status_code=403, detail="Invalid role claims.")
    return {**claims, "verified_roles": SUPPORTED_ROLES.intersection(roles)}


def require_roles(*allowed_roles: str):
    def dependency(user: dict = Depends(get_current_user)) -> dict:
        if user["verified_roles"].isdisjoint(allowed_roles):
            raise HTTPException(status_code=403, detail="Insufficient permissions.")
        return user

    return dependency


authenticated_user = require_roles("volunteer", "coordinator")
coordinator_user = require_roles("coordinator")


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
    requested_quantities: dict[NeedCategory, int] | None = None
    location_text: str = Field(min_length=2, max_length=120)
    language: str = Field(default="en", min_length=2, max_length=10)

    @model_validator(mode="after")
    def validate_requested_quantities(self):
        if self.requested_quantities is not None:
            if set(self.requested_quantities) != set(self.items_requested):
                raise ValueError("requested_quantities must match items_requested")
            if any(quantity < 1 or quantity > 100000 for quantity in self.requested_quantities.values()):
                raise ValueError("requested quantities must be between 1 and 100000")
        return self


class AssistanceRequest(BaseModel):
    request_id: str
    description: str
    need_category: NeedCategory
    items_requested: list[str]
    requested_quantities: dict[NeedCategory, int] | None = None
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
class ResourcePointCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    area: str = Field(min_length=2, max_length=120)
    provider: str = Field(min_length=2, max_length=100)


class InventoryCreate(BaseModel):
    resource_type: NeedCategory
    available_quantity: int = Field(ge=1, le=100000)
    reason: str = Field(min_length=3, max_length=200)


class InventoryUpdate(BaseModel):
    expected_version: int = Field(ge=1)
    quantity_delta: int = Field(ge=-100000, le=100000)
    reason: str = Field(min_length=3, max_length=200)

    @model_validator(mode="after")
    def reject_zero_adjustment(self):
        if self.quantity_delta == 0:
            raise ValueError("quantity_delta must be non-zero")
        return self


class AllocationItem(BaseModel):
    resource_id: str = Field(min_length=1, max_length=80)
    quantity: int = Field(ge=1, le=100000)


class AssignmentCreate(BaseModel):
    expected_version: int = Field(ge=1)
    volunteer_sub: str | None = Field(default=None, min_length=1, max_length=200)
    volunteer_access_token: str | None = Field(default=None, min_length=20, max_length=8192)
    allocations: list[AllocationItem] = Field(min_length=1, max_length=10)


class AssignmentResponse(BaseModel):
    expected_version: int = Field(ge=1)
    action: Literal["accept", "decline"]


class AssignmentRecovery(BaseModel):
    expected_version: int = Field(ge=1)
    reason: str = Field(min_length=1, max_length=200)

    @model_validator(mode="after")
    def validate_reason(self):
        self.reason = self.reason.strip()
        if not self.reason:
            raise ValueError("A recovery reason is required.")
        return self


class ExpectedVersion(BaseModel):
    expected_version: int = Field(ge=1)


class DeliveryItem(BaseModel):
    resource_id: str = Field(min_length=1, max_length=80)
    quantity: int = Field(ge=1, le=100000)


class DeliveryReport(BaseModel):
    expected_version: int = Field(ge=1)
    delivered: list[DeliveryItem] = Field(min_length=1, max_length=10)
    volunteer_confirmation: Literal[True]


class DeliveryVerification(BaseModel):
    expected_version: int = Field(ge=1)
    verified: bool
    note: str | None = Field(default=None, max_length=500)


class ReconciliationItem(BaseModel):
    resource_id: str = Field(min_length=1, max_length=80)
    returned_quantity: int = Field(ge=0, le=100000)
    lost_quantity: int = Field(ge=0, le=100000)


class TaskReconciliation(BaseModel):
    expected_version: int = Field(ge=1)
    reason: str = Field(min_length=1, max_length=200)
    resources: list[ReconciliationItem] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def validate_reconciliation(self):
        self.reason = self.reason.strip()
        if not self.reason:
            raise ValueError("A reconciliation reason is required.")
        ids = [item.resource_id for item in self.resources]
        if len(ids) != len(set(ids)):
            raise ValueError("Each collected resource must be reconciled once.")
        if any(item.returned_quantity + item.lost_quantity == 0 for item in self.resources):
            raise ValueError("Each resource must have a returned or lost quantity.")
        return self


class RequestCancellation(BaseModel):
    expected_version: int = Field(ge=1)
    reason: str = Field(min_length=3, max_length=200)

# Temporary in-memory storage
# --------------------------------------------------

requests_store: dict[str, dict] = {}
events_store: dict[str, dict] = {}
_memory_lock = RLock()
logger = logging.getLogger("warmreach")
logger.setLevel(logging.INFO)


def read_record(kind, identifier):
    database = store()
    if database:
        return database.get(f"{kind}:{identifier}")
    with _memory_lock:
        return (requests_store if kind == "report" else events_store).get(identifier)


def save_report(report, event_id=None, receipt=None, expected=None, actor=None):
    key = report["request_id"]
    database = store()
    if database:
        records = {f"report:{key}": report}
        if receipt:
            records[f"event:{event_id}"] = receipt
        if expected is not None:
            records[f"audit:{key}:{report['version']}"] = {
                "entity_type": "request", "entity_id": key,
                "version": report["version"], "status": report["status"],
                "action": report["status"],
                "actor": actor["sub"], "at": datetime.now(timezone.utc).isoformat(),
            }
        return database.commit(records, expected)
    with _memory_lock:
        if event_id in events_store or requests_store.get(key, {}).get("version") != expected:
            return False
        audit_key = f"audit:{key}:{report['version']}"
        if expected is not None and audit_key in fulfillment_store:
            return False
        requests_store[key] = report
        if receipt:
            events_store[event_id] = receipt
        if expected is not None:
            fulfillment_store[audit_key] = {
                "entity_type": "request", "entity_id": key,
                "version": report["version"], "status": report["status"],
                "action": report["status"],
                "actor": actor["sub"], "at": datetime.now(timezone.utc).isoformat(),
            }
        return True

# Fulfilment records share the configured store and namespaced primary keys.
fulfillment_store: dict[str, dict] = {}


def read_entity(key: str):
    database = store()
    if database:
        return database.get(key)
    if key.startswith("report:"):
        return requests_store.get(key.removeprefix("report:"))
    if key.startswith("event:"):
        return events_store.get(key.removeprefix("event:"))
    return fulfillment_store.get(key)


def list_entities(prefix: str):
    database = store()
    if database:
        return database.records(prefix)
    if prefix == "report:":
        return list(requests_store.values())
    return [value for key, value in fulfillment_store.items() if key.startswith(prefix)]


def commit_entities(records: dict[str, dict], expected_versions: dict[str, int | None]):
    database = store()
    if database:
        return database.commit(records, expected_versions=expected_versions)
    with _memory_lock:
        for key, expected in expected_versions.items():
            if key.startswith("report:"):
                current = requests_store.get(key.removeprefix("report:"))
            elif key.startswith("event:"):
                current = events_store.get(key.removeprefix("event:"))
            else:
                current = fulfillment_store.get(key)
            if expected is None:
                if current is not None:
                    return False
            elif current is None or current.get("version") != expected:
                return False
        for key, value in records.items():
            if key.startswith("report:"):
                requests_store[key.removeprefix("report:")] = value
            elif key.startswith("event:"):
                events_store[key.removeprefix("event:")] = value
            else:
                fulfillment_store[key] = value
    return True


def fulfillment_audit(version: int, actor: dict, action: str,
                      entity_type: str, entity_id: str):
    return {"entity_type": entity_type, "entity_id": entity_id,
            "version": version, "action": action, "actor": actor["sub"],
            "at": datetime.now(timezone.utc).isoformat()}


def inventory_audit(item: dict, actor: dict, action: str, quantity: int):
    version = item["version"] + 1
    return (f"inventory-audit:{item['resource_id']}:{version}", {
        "resource_id": item["resource_id"], "version": version, "action": action,
        "quantity": quantity, "reason": item.get("audit_reason"), "actor": actor["sub"],
        "at": datetime.now(timezone.utc).isoformat(),
    })


def normalize_requested_quantities(report: dict) -> dict:
    quantities = report.get("requested_quantities")
    if quantities is None:
        # Compatibility for reports created before explicit quantities existed.
        quantities = {category: 1 for category in report["items_requested"]}
    return quantities


def assigned_volunteer_subject(assignment: AssignmentCreate) -> str:
    local_demo = (os.getenv("WARMREACH_LOCAL_DEMO") == "true"
                  and os.getenv("AUTH_JWT_ISSUER") == "warmreach-local"
                  and not os.getenv("AWS_LAMBDA_FUNCTION_NAME"))
    if local_demo:
        if assignment.volunteer_access_token or assignment.volunteer_sub != "demo-volunteer":
            raise HTTPException(403, "Local demo assignments may target only demo-volunteer.")
        return "demo-volunteer"
    if not assignment.volunteer_access_token:
        raise HTTPException(403, "A verified volunteer access token is required for assignment.")
    volunteer = get_current_user(HTTPAuthorizationCredentials(
        scheme="Bearer", credentials=assignment.volunteer_access_token))
    if "volunteer" not in volunteer["verified_roles"]:
        raise HTTPException(403, "Assignment target must have a verified volunteer role.")
    # The subject is taken only from the verified token, never the request body.
    return volunteer["sub"]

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
    "PENDING_REVIEW": ["REVIEWED"],
    "REVIEWED": [],
    "ASSIGNED": [],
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
    request: AssistanceRequestCreate,
    _user: dict = Depends(authenticated_user),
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
    new_request["requested_quantities"] = normalize_requested_quantities(new_request)

    if not save_report(new_request):
        raise HTTPException(409, "Request already exists.")

    return new_request


# --------------------------------------------------
# Retrieve all assistance requests
# --------------------------------------------------

@app.get("/assistance-requests")
def get_all_requests(_user: dict = Depends(coordinator_user)):

    database = store()
    if database:
        items = database.reports()
    else:
        with _memory_lock:
            items = list(requests_store.values())

    return {
        "items": items,
        "count": len(items)
    }


# --------------------------------------------------
# Retrieve a specific request
# --------------------------------------------------

@app.get("/assistance-requests/{request_id}")
def get_request(request_id: str, _user: dict = Depends(coordinator_user)):

    request = read_record("report", request_id)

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
    update: StatusUpdate,
    _user: dict = Depends(coordinator_user),
):

    request = read_record("report", request_id)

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
    # Assignment and assistance transitions are owned by the fulfilment workflow.
    if new_status in ("ASSIGNED", "ASSISTED"):
        raise HTTPException(409, "Use the assignment and delivery workflow for this transition.")
    if new_status == "CLOSED" and (
        current_status != "ASSISTED" or not request.get("delivery_verified")
    ):
        raise HTTPException(409, "Verify delivery before closing this request.")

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
    request = dict(request, status=new_status, version=current_version + 1)
    if not save_report(request, expected=current_version, actor=_user):
        raise HTTPException(409, "Concurrent update. Refresh the report.")
    logger.info("status_changed version=%s status=%s", request["version"], new_status)

    return request

# -------------------------------------------------
# Implement Sync Endpoint
# -------------------------------------------------

@app.post(
    "/v1/sync/events",
    response_model=SyncEventResponse,
    status_code=201
)
def sync_event(
    event: SyncEventCreate,
    response: Response,
    _user: dict = Depends(authenticated_user),
):

    event_id = str(event.event_id)

    payload_hash = calculate_payload_hash(event)

    def duplicate(existing_event):

        # Same event ID, different content
        if existing_event["payload_hash"] != payload_hash:
            logger.warning("sync_conflict")
            raise HTTPException(
                status_code=409,
                detail="Event ID already exists with different content."
            )

        response.status_code = 200
        logger.info("sync_duplicate")

        # Same event ID, same content: acknowledge duplicate
        return {
            "event_id": event_id,
            "request_id": existing_event["request_id"],
            "result": "ALREADY_PROCESSED",
            "duplicate": True,
            "server_received_at": existing_event["server_received_at"],
            "version": existing_event["version"]
        }

    existing = read_record("event", event_id)
    if existing:
        return duplicate(existing)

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
    new_request["requested_quantities"] = normalize_requested_quantities(new_request)

    receipt = {
        "payload_hash": payload_hash,
        "request_id": request_id,
        "server_received_at": server_received_at.isoformat(),
        "version": 1
    }
    if not save_report(new_request, event_id, receipt):
        existing = read_record("event", event_id)
        if existing:
            return duplicate(existing)
        raise HTTPException(503, "Storage busy. Retry with the same event ID.")
    logger.info("sync_accepted")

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



# --------------------------------------------------
# Resource points and inventory
# --------------------------------------------------

@app.post("/resource-points", status_code=201)
def create_resource_point(point: ResourcePointCreate, _user: dict = Depends(coordinator_user)):
    now = datetime.now(timezone.utc).isoformat()
    point_id = str(uuid4())
    record = {"point_id": point_id, **point.model_dump(), "is_demo_data": True,
              "created_at": now, "updated_at": now, "version": 1}
    key = f"point:{point_id}"
    audit_key = f"point-audit:{point_id}:1"
    records = {key: record, audit_key: fulfillment_audit(1, _user, "RESOURCE_POINT_CREATED", "point", point_id)}
    if not commit_entities(records, {key: None, audit_key: None}):
        raise HTTPException(409, "Resource point already exists.")
    return record


@app.get("/resource-points")
def get_resource_points(_user: dict = Depends(coordinator_user)):
    points = list_entities("point:")
    return {"items": points, "count": len(points)}


@app.post("/resource-points/{point_id}/inventory", status_code=201)
def create_inventory(point_id: str, item: InventoryCreate,
                     _user: dict = Depends(coordinator_user)):
    point = read_entity(f"point:{point_id}")
    if point is None:
        raise HTTPException(404, "Resource point not found.")
    now = datetime.now(timezone.utc).isoformat()
    resource_id = str(uuid4())
    record = {"resource_id": resource_id, "point_id": point_id,
              "resource_type": item.resource_type,
              "available_quantity": item.available_quantity, "reserved_quantity": 0,
              "consumed_quantity": 0,
              "location": point["area"], "provider": point["provider"],
              "point_name": point["name"], "last_updated_at": now,
              "version": 1, "is_demo_data": True}
    key = f"inventory:{resource_id}"
    audit_key = f"inventory-audit:{resource_id}:1"
    audit = {"entity_type": "inventory", "entity_id": resource_id,
             "version": 1, "action": "STOCK_ADDED", "quantity": item.available_quantity,
             "reason": item.reason, "actor": _user["sub"], "at": now}
    if not commit_entities({key: record, audit_key: audit}, {key: None, audit_key: None}):
        raise HTTPException(409, "Inventory item already exists.")
    return record


@app.get("/resource-inventory")
def get_inventory(_user: dict = Depends(coordinator_user)):
    items = [dict(item, consumed_quantity=item.get("consumed_quantity", 0))
             for item in list_entities("inventory:")]
    return {"items": items, "count": len(items)}


@app.patch("/resource-inventory/{resource_id}")
def update_inventory(resource_id: str, update: InventoryUpdate,
                     _user: dict = Depends(coordinator_user)):
    key = f"inventory:{resource_id}"
    item = read_entity(key)
    if item is None:
        raise HTTPException(404, "Inventory item not found.")
    if item["version"] != update.expected_version:
        raise HTTPException(409, "Inventory changed; refresh before editing.")
    new_available = item["available_quantity"] + update.quantity_delta
    if new_available < 0:
        raise HTTPException(409, "Adjustment cannot remove more than unreserved available stock.")
    if new_available + item["reserved_quantity"] + item.get("consumed_quantity", 0) > 100000:
        raise HTTPException(422, "Inventory balance exceeds the supported maximum.")
    changed = dict(item, available_quantity=new_available,
                   last_updated_at=datetime.now(timezone.utc).isoformat(),
                   version=item["version"] + 1)
    audit_key, audit = inventory_audit(item, _user,
        "STOCK_ADDED" if update.quantity_delta > 0 else "STOCK_REMOVED", update.quantity_delta)
    audit["reason"] = update.reason
    records = {key: changed, audit_key: audit}
    if not commit_entities(records, {key: update.expected_version, audit_key: None}):
        raise HTTPException(409, "Concurrent inventory update.")
    return changed


# --------------------------------------------------
# Assignment, collection, delivery and verification
# --------------------------------------------------

@app.post("/assistance-requests/{request_id}/assignments", status_code=201)
def assign_request(request_id: str, assignment: AssignmentCreate,
                   actor: dict = Depends(coordinator_user)):
    report_key = f"report:{request_id}"
    report = read_entity(report_key)
    if report is None:
        raise HTTPException(404, "Assistance request not found.")
    if report["version"] != assignment.expected_version:
        raise HTTPException(409, "Request changed; refresh before assigning.")
    if report["status"] != "REVIEWED":
        raise HTTPException(409, "Review the request before assigning resources.")
    volunteer_sub = assigned_volunteer_subject(assignment)
    if report.get("assignment_id"):
        prior = read_entity(f"task:{report['assignment_id']}")
        if prior is None or prior["status"] != "DECLINED":
            raise HTTPException(409, "This request already has an active assignment.")
    ids = [item.resource_id for item in assignment.allocations]
    if len(ids) != len(set(ids)):
        raise HTTPException(422, "Each inventory item may appear only once.")
    inventory = []
    for allocation in assignment.allocations:
        key = f"inventory:{allocation.resource_id}"
        item = read_entity(key)
        if item is None:
            raise HTTPException(404, "Inventory item not found.")
        if item["available_quantity"] < allocation.quantity:
            raise HTTPException(409, "Insufficient available inventory.")
        inventory.append((key, item, allocation.quantity))
    point_ids = {item["point_id"] for _, item, _ in inventory}
    if len(point_ids) != 1:
        raise HTTPException(409, "An assignment must use one collection point.")
    requested = normalize_requested_quantities(report)
    allocated_by_category = {}
    for _, item, quantity in inventory:
        allocated_by_category[item["resource_type"]] = allocated_by_category.get(item["resource_type"], 0) + quantity
    if allocated_by_category != requested:
        raise HTTPException(409, "Allocation must exactly match each requested category quantity; partial fulfilment is unsupported.")

    now = datetime.now(timezone.utc).isoformat()
    task_id = str(uuid4())
    allocated = [{"resource_id": item["resource_id"],
                  "resource_type": item["resource_type"], "quantity": quantity}
                 for _, item, quantity in inventory]
    task = {"task_id": task_id, "request_id": request_id,
            "volunteer_sub": volunteer_sub, "assigned_at": now,
            "status": "OFFERED", "version": 1, "allocations": allocated,
            "collection_point": next(iter(point_ids)), "is_demo_data": True}
    changed_report = dict(report, status="ASSIGNED", assignment_id=task_id,
                          version=report["version"] + 1)
    audit_key = f"audit:{request_id}:{changed_report['version']}"
    records = {report_key: changed_report, f"task:{task_id}": task,
               audit_key: fulfillment_audit(changed_report["version"], actor, "ASSIGNED", "request", request_id)}
    expected = {report_key: assignment.expected_version, f"task:{task_id}": None, audit_key: None}
    for key, item, quantity in inventory:
        records[key] = dict(item, available_quantity=item["available_quantity"] - quantity,
                            reserved_quantity=item["reserved_quantity"] + quantity,
                            last_updated_at=now, version=item["version"] + 1)
        expected[key] = item["version"]
        inventory_audit_key, inventory_event = inventory_audit(item, actor, "STOCK_RESERVED", quantity)
        records[inventory_audit_key] = inventory_event
        expected[inventory_audit_key] = None
    if not commit_entities(records, expected):
        raise HTTPException(409, "Concurrent request or inventory update; refresh and retry.")
    return task


@app.get("/tasks")
def get_tasks(actor: dict = Depends(authenticated_user)):
    tasks = list_entities("task:")
    if "coordinator" not in actor["verified_roles"]:
        tasks = [task for task in tasks if task["volunteer_sub"] == actor["sub"]]
    return {"items": tasks, "count": len(tasks)}


def _load_task(task_id: str):
    key = f"task:{task_id}"
    task = read_entity(key)
    if task is None:
        raise HTTPException(404, "Assignment not found.")
    return key, task


def _require_assignee(task: dict, actor: dict):
    if task["volunteer_sub"] != actor["sub"]:
        raise HTTPException(403, "This assignment belongs to another volunteer.")


def _task_audit(task: dict, version: int, actor: dict, action: str):
    key = f"task-audit:{task['task_id']}:{version}"
    return key, fulfillment_audit(version, actor, action, "task", task["task_id"])


@app.post("/tasks/{task_id}/response")
def respond_to_assignment(task_id: str, update: AssignmentResponse,
                          actor: dict = Depends(require_roles("volunteer"))):
    task_key, task = _load_task(task_id)
    _require_assignee(task, actor)
    if task["version"] != update.expected_version or task["status"] != "OFFERED":
        raise HTTPException(409, "Only a current offered assignment can be answered.")
    action = update.action
    next_status = "ACCEPTED" if action == "accept" else "DECLINED"
    changed_task = dict(task, status=next_status, version=task["version"] + 1,
                        responded_at=datetime.now(timezone.utc).isoformat())
    audit_key, audit = _task_audit(task, changed_task["version"], actor, next_status)
    records = {task_key: changed_task, audit_key: audit}
    expected = {task_key: update.expected_version, audit_key: None}
    if action == "decline":
        report_key = f"report:{task['request_id']}"
        report = read_entity(report_key)
        if report is None or report.get("assignment_id") != task_id or report["status"] != "ASSIGNED":
            raise HTTPException(409, "Request assignment no longer matches this task.")
        changed_report = dict(report, status="REVIEWED", assignment_id=None,
                              version=report["version"] + 1)
        records[report_key] = changed_report
        expected[report_key] = report["version"]
        report_audit = f"audit:{task['request_id']}:{changed_report['version']}"
        records[report_audit] = fulfillment_audit(changed_report["version"], actor, "ASSIGNMENT_DECLINED", "request", task["request_id"])
        expected[report_audit] = None
        now = datetime.now(timezone.utc).isoformat()
        for allocation in task["allocations"]:
            key = f"inventory:{allocation['resource_id']}"
            item = read_entity(key)
            if item is None or item["reserved_quantity"] < allocation["quantity"]:
                raise HTTPException(409, "Reserved inventory no longer matches this assignment.")
            records[key] = dict(item,
                available_quantity=item["available_quantity"] + allocation["quantity"],
                reserved_quantity=item["reserved_quantity"] - allocation["quantity"],
                last_updated_at=now, version=item["version"] + 1)
            expected[key] = item["version"]
            inventory_audit_key, inventory_event = inventory_audit(item, actor, "RESERVATION_RELEASED", allocation["quantity"])
            records[inventory_audit_key] = inventory_event
            expected[inventory_audit_key] = None
    if not commit_entities(records, expected):
        raise HTTPException(409, "Concurrent assignment update; refresh and retry.")
    return changed_task


@app.post("/tasks/{task_id}/recovery")
def recover_assignment(task_id: str, recovery: AssignmentRecovery,
                       actor: dict = Depends(coordinator_user)):
    task_key, task = _load_task(task_id)
    if task["version"] != recovery.expected_version:
        raise HTTPException(409, "Assignment changed; refresh before recovery.")
    if task["status"] not in ("OFFERED", "ACCEPTED"):
        raise HTTPException(409, "Only an uncollected offered or accepted assignment can be recovered.")

    report_key = f"report:{task['request_id']}"
    report = read_entity(report_key)
    if (report is None or report.get("assignment_id") != task_id
            or report["status"] != "ASSIGNED"):
        raise HTTPException(409, "Request assignment no longer matches this task.")

    now = datetime.now(timezone.utc).isoformat()
    changed_task = dict(task, status="RECOVERED", recovery_reason=recovery.reason,
                        recovered_at=now, recovered_by=actor["sub"],
                        version=task["version"] + 1)
    changed_report = dict(report, status="REVIEWED", assignment_id=None,
                          last_recovered_task_id=task_id,
                          version=report["version"] + 1)
    task_audit_key, task_audit = _task_audit(task, changed_task["version"], actor, "RECOVERED")
    report_audit_key = f"audit:{task['request_id']}:{changed_report['version']}"
    records = {
        task_key: changed_task,
        report_key: changed_report,
        task_audit_key: task_audit,
        report_audit_key: fulfillment_audit(
            changed_report["version"], actor, "ASSIGNMENT_RECOVERED", "request", task["request_id"]),
    }
    expected = {
        task_key: recovery.expected_version,
        report_key: report["version"],
        task_audit_key: None,
        report_audit_key: None,
    }
    for allocation in task["allocations"]:
        inventory_key = f"inventory:{allocation['resource_id']}"
        item = read_entity(inventory_key)
        quantity = allocation["quantity"]
        if item is None or item["reserved_quantity"] < quantity:
            raise HTTPException(409, "Reserved inventory no longer matches this assignment.")
        records[inventory_key] = dict(
            item,
            available_quantity=item["available_quantity"] + quantity,
            reserved_quantity=item["reserved_quantity"] - quantity,
            last_updated_at=now,
            version=item["version"] + 1,
        )
        expected[inventory_key] = item["version"]
        inventory_audit_key, inventory_event = inventory_audit(
            item, actor, "RESERVATION_RELEASED", quantity)
        inventory_event["reason"] = recovery.reason
        records[inventory_audit_key] = inventory_event
        expected[inventory_audit_key] = None

    if not commit_entities(records, expected):
        raise HTTPException(409, "Concurrent recovery or collection; refresh and retry.")
    return changed_task


@app.post("/tasks/{task_id}/collection")
def collect_assignment(task_id: str, update: ExpectedVersion,
                       actor: dict = Depends(require_roles("volunteer"))):
    task_key, task = _load_task(task_id)
    _require_assignee(task, actor)
    if task["version"] != update.expected_version or task["status"] != "ACCEPTED":
        raise HTTPException(409, "Accept the current assignment before collection.")
    now = datetime.now(timezone.utc).isoformat()
    changed_task = dict(task, status="COLLECTED", collected_at=now,
                        collected_by=actor["sub"], collected_resources=task["allocations"],
                        version=task["version"] + 1)
    audit_key, audit = _task_audit(task, changed_task["version"], actor, "COLLECTED")
    records = {task_key: changed_task, audit_key: audit}
    expected = {task_key: update.expected_version, audit_key: None}
    for allocation in task["allocations"]:
        key = f"inventory:{allocation['resource_id']}"
        item = read_entity(key)
        if item is None or item["reserved_quantity"] < allocation["quantity"]:
            raise HTTPException(409, "Reserved inventory no longer matches this assignment.")
        records[key] = dict(item, reserved_quantity=item["reserved_quantity"] - allocation["quantity"],
                            consumed_quantity=item.get("consumed_quantity", 0) + allocation["quantity"],
                            last_updated_at=now, version=item["version"] + 1)
        expected[key] = item["version"]
        inventory_audit_key, inventory_event = inventory_audit(item, actor, "STOCK_COLLECTED", allocation["quantity"])
        records[inventory_audit_key] = inventory_event
        expected[inventory_audit_key] = None
    if not commit_entities(records, expected):
        raise HTTPException(409, "Concurrent collection update; refresh and retry.")
    return changed_task


@app.post("/tasks/{task_id}/delivery")
def report_delivery(task_id: str, delivery: DeliveryReport,
                    actor: dict = Depends(require_roles("volunteer"))):
    task_key, task = _load_task(task_id)
    _require_assignee(task, actor)
    if task["version"] != delivery.expected_version or task["status"] not in ("COLLECTED", "DELIVERY_REJECTED"):
        raise HTTPException(409, "Resources must be collected before reporting delivery.")
    delivered = sorted((item.model_dump() for item in delivery.delivered), key=lambda row: row["resource_id"])
    collected = sorted(({"resource_id": item["resource_id"], "quantity": item["quantity"]}
                        for item in task["collected_resources"]), key=lambda row: row["resource_id"])
    if delivered != collected:
        raise HTTPException(409, "Delivery quantities must match the collected allocation.")
    now = datetime.now(timezone.utc).isoformat()
    changed_task = dict(task, status="DELIVERY_REPORTED", delivered_resources=delivered,
                        delivery_at=now, volunteer_confirmation=True,
                        volunteer_confirmed_by=actor["sub"], version=task["version"] + 1)
    audit_key, audit = _task_audit(task, changed_task["version"], actor, "DELIVERY_REPORTED")
    records = {task_key: changed_task, audit_key: audit}
    expected = {task_key: delivery.expected_version, audit_key: None}
    if not commit_entities(records, expected):
        raise HTTPException(409, "Concurrent delivery update; refresh and retry.")
    return changed_task


@app.post("/tasks/{task_id}/verification")
def verify_delivery(task_id: str, verification: DeliveryVerification,
                    actor: dict = Depends(coordinator_user)):
    task_key, task = _load_task(task_id)
    if task["version"] != verification.expected_version or task["status"] != "DELIVERY_REPORTED":
        raise HTTPException(409, "Only a reported delivery can be verified.")
    next_status = "VERIFIED" if verification.verified else "DELIVERY_REJECTED"
    now = datetime.now(timezone.utc).isoformat()
    changed_task = dict(task, status=next_status, verified=verification.verified,
                        verification_note=verification.note, verified_at=now,
                        verified_by=actor["sub"], version=task["version"] + 1)
    audit_key, audit = _task_audit(task, changed_task["version"], actor, next_status)
    records = {task_key: changed_task, audit_key: audit}
    expected = {task_key: verification.expected_version, audit_key: None}
    if verification.verified:
        report_key = f"report:{task['request_id']}"
        report = read_entity(report_key)
        if report is None or report.get("assignment_id") != task_id or report["status"] != "ASSIGNED":
            raise HTTPException(409, "Request assignment no longer matches this task.")
        changed_report = dict(report, status="ASSISTED", delivery_verified=True,
                              version=report["version"] + 1)
        records[report_key] = changed_report
        expected[report_key] = report["version"]
        report_audit = f"audit:{task['request_id']}:{changed_report['version']}"
        records[report_audit] = fulfillment_audit(changed_report["version"], actor, "DELIVERY_VERIFIED", "request", task["request_id"])
        expected[report_audit] = None
    if not commit_entities(records, expected):
        raise HTTPException(409, "Concurrent verification update; refresh and retry.")
    return changed_task


@app.post("/tasks/{task_id}/reconciliation")
def reconcile_collected_resources(task_id: str, reconciliation: TaskReconciliation,
                                   actor: dict = Depends(coordinator_user)):
    task_key, task = _load_task(task_id)
    if task["version"] != reconciliation.expected_version:
        raise HTTPException(409, "Assignment changed; refresh before reconciliation.")
    if task["status"] not in ("COLLECTED", "DELIVERY_REJECTED"):
        raise HTTPException(409, "Only a collected or rejected delivery can be reconciled.")

    collected = task.get("collected_resources") or []
    collected_by_id = {item["resource_id"]: item["quantity"] for item in collected}
    reconciled_by_id = {item.resource_id: item for item in reconciliation.resources}
    if set(collected_by_id) != set(reconciled_by_id):
        raise HTTPException(409, "Reconciliation must account for every collected resource.")
    for resource_id, quantity in collected_by_id.items():
        item = reconciled_by_id[resource_id]
        if item.returned_quantity + item.lost_quantity != quantity:
            raise HTTPException(409, "Returned and lost quantities must equal the collected quantity.")

    report_key = f"report:{task['request_id']}"
    report = read_entity(report_key)
    if (report is None or report.get("assignment_id") != task_id
            or report["status"] != "ASSIGNED"):
        raise HTTPException(409, "Request assignment no longer matches this task.")

    now = datetime.now(timezone.utc).isoformat()
    outcomes = [item.model_dump() for item in reconciliation.resources]
    changed_task = dict(task, status="RECONCILED", reconciliation=outcomes,
                        reconciliation_reason=reconciliation.reason,
                        reconciled_at=now, reconciled_by=actor["sub"],
                        version=task["version"] + 1)
    changed_report = dict(report, status="REVIEWED", assignment_id=None,
                          last_reconciled_task_id=task_id, delivery_verified=False,
                          version=report["version"] + 1)
    task_audit_key, task_audit = _task_audit(task, changed_task["version"], actor, "RECONCILED")
    report_audit_key = f"audit:{task['request_id']}:{changed_report['version']}"
    records = {
        task_key: changed_task,
        report_key: changed_report,
        task_audit_key: task_audit,
        report_audit_key: fulfillment_audit(
            changed_report["version"], actor, "DELIVERY_RECONCILED", "request", task["request_id"]),
    }
    expected = {
        task_key: reconciliation.expected_version,
        report_key: report["version"],
        task_audit_key: None,
        report_audit_key: None,
    }
    for item in reconciliation.resources:
        inventory_key = f"inventory:{item.resource_id}"
        inventory = read_entity(inventory_key)
        if inventory is None or inventory.get("consumed_quantity", 0) < item.returned_quantity:
            raise HTTPException(409, "Consumed inventory no longer matches this collection.")
        records[inventory_key] = dict(
            inventory,
            available_quantity=inventory["available_quantity"] + item.returned_quantity,
            consumed_quantity=inventory.get("consumed_quantity", 0) - item.returned_quantity,
            last_updated_at=now,
            version=inventory["version"] + 1,
        )
        expected[inventory_key] = inventory["version"]
        inventory_audit_key = f"inventory-audit:{item.resource_id}:{inventory['version'] + 1}"
        records[inventory_audit_key] = {
            "entity_type": "inventory", "entity_id": item.resource_id,
            "version": inventory["version"] + 1, "action": "STOCK_RECONCILED",
            "returned_quantity": item.returned_quantity, "lost_quantity": item.lost_quantity,
            "reason": reconciliation.reason, "actor": actor["sub"], "at": now,
        }
        expected[inventory_audit_key] = None

    if not commit_entities(records, expected):
        raise HTTPException(409, "Concurrent reconciliation; refresh and retry.")
    return changed_task


@app.post("/assistance-requests/{request_id}/cancellation")
def cancel_request(request_id: str, cancellation: RequestCancellation,
                   actor: dict = Depends(coordinator_user)):
    key = f"report:{request_id}"
    report = read_entity(key)
    if report is None:
        raise HTTPException(404, "Assistance request not found.")
    if report["version"] != cancellation.expected_version:
        raise HTTPException(409, "Request changed; refresh before cancelling.")
    if report["status"] not in ("PENDING_REVIEW", "REVIEWED"):
        raise HTTPException(409, "Only an unassigned request can be cancelled here.")
    changed = dict(report, status="CLOSED", closure_type="CANCELLED",
                   closure_reason=cancellation.reason, closed_at=datetime.now(timezone.utc).isoformat(),
                   version=report["version"] + 1)
    audit_key = f"audit:{request_id}:{changed['version']}"
    records = {key: changed, audit_key: fulfillment_audit(changed["version"], actor, "CANCELLED", "request", request_id)}
    expected = {key: cancellation.expected_version, audit_key: None}
    if not commit_entities(records, expected):
        raise HTTPException(409, "Concurrent cancellation; refresh and retry.")
    return changed
