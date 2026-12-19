import asyncio
from uuid import uuid4
from datetime import datetime, timedelta, timezone
import jwt
import pytest
from fastapi.testclient import TestClient

from backend.app import main

TEST_SECRET = "test-only-signing-key-with-sufficient-length"


@pytest.fixture(autouse=True)
def authentication_settings(monkeypatch):
    monkeypatch.delenv("WARMREACH_TABLE", raising=False)
    monkeypatch.delenv("WARMREACH_DB", raising=False)
    monkeypatch.setenv("AUTH_JWT_SECRET", TEST_SECRET)
    monkeypatch.setenv("AUTH_JWT_ISSUER", "warmreach-tests")
    monkeypatch.setenv("AUTH_JWT_AUDIENCE", "warmreach-api")
    monkeypatch.delenv("AUTH_JWT_JWKS_URL", raising=False)


@pytest.fixture
def auth_headers():
    def make_headers(role="coordinator", **claims):
        now = datetime.now(timezone.utc)
        token_claims = {
            "sub": "test-user",
            "role": role,
            "iss": "warmreach-tests",
            "aud": "warmreach-api",
            "iat": now,
            "exp": now + timedelta(minutes=5),
        }
        token_claims.update(claims)
        token = jwt.encode(token_claims, TEST_SECRET, algorithm="HS256")
        return {"Authorization": f"Bearer {token}"}
    return make_headers


@pytest.fixture(autouse=True)
def isolated_stores(monkeypatch):
    # Use fresh dictionaries so even a failed test cannot leak its records.
    monkeypatch.setattr(main, "requests_store", {})
    monkeypatch.setattr(main, "events_store", {})
    monkeypatch.setattr(main, "fulfillment_store", {})


@pytest.fixture
def client(auth_headers):
    with TestClient(main.app) as session:
        session.headers.update(auth_headers())
        yield session


@pytest.fixture
def event():
    return {
        "event_id": str(uuid4()),
        "event_type": "ASSISTANCE_REQUEST_CREATED",
        "schema_version": 1,
        "client_created_at": "2026-12-17T10:30:00Z",
        "payload": {
            "description": "DEMO DATA: Synthetic blanket request.",
            "need_category": "blanket",
            "items_requested": ["blanket"],
            "location_text": "DEMO_AREA_01",
            "language": "en",
        },
    }


@pytest.fixture
def lambda_loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        yield
    finally:
        loop.close()
        asyncio.set_event_loop(None)
