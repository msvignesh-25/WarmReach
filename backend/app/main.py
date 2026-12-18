import hashlib
import json
import os
import logging
from threading import RLock
from .storage import store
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
from pydantic import BaseModel, ConfigDict, Field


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
                "version": report["version"], "status": report["status"],
                "actor": actor["sub"], "at": datetime.now(timezone.utc).isoformat(),
            }
        return database.commit(records, expected)
    with _memory_lock:
        if event_id in events_store or requests_store.get(key, {}).get("version") != expected:
            return False
        requests_store[key] = report
        if receipt:
            events_store[event_id] = receipt
        return True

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
