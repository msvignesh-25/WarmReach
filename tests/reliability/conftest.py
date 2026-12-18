from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app import main


@pytest.fixture(autouse=True)
def isolated_stores(monkeypatch):
    # Use fresh dictionaries so even a failed test cannot leak its records.
    monkeypatch.setattr(main, "requests_store", {})
    monkeypatch.setattr(main, "events_store", {})


@pytest.fixture
def client():
    with TestClient(main.app) as session:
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
