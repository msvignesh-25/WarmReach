import pytest
from fastapi.testclient import TestClient

from backend.app.main import app, requests_store, events_store


client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_stores():
    """Start each test with empty in-memory storage."""
    requests_store.clear()
    events_store.clear()

    yield

    requests_store.clear()
    events_store.clear()


def sample_event():
    return {
        "event_id": "9e49d78d-2f6a-4df4-9e50-6e4b4efbd12a",
        "event_type": "ASSISTANCE_REQUEST_CREATED",
        "schema_version": 1,
        "client_created_at": "2026-12-17T10:30:00Z",
        "payload": {
            "description": "Synthetic demo report: a person needs a warm blanket.",
            "need_category": "blanket",
            "items_requested": ["blanket"],
            "location_text": "DEMO_AREA_01",
            "language": "en"
        }
    }


def test_new_event_returns_201():
    response = client.post(
        "/v1/sync/events",
        json=sample_event()
    )

    assert response.status_code == 201

    data = response.json()

    assert data["result"] == "ACCEPTED"
    assert data["duplicate"] is False
    assert data["version"] == 1
    assert data["request_id"]

    assert len(requests_store) == 1
    assert len(events_store) == 1


def test_identical_retry_returns_200_without_duplicate():
    event = sample_event()

    first_response = client.post(
        "/v1/sync/events",
        json=event
    )

    second_response = client.post(
        "/v1/sync/events",
        json=event
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 200

    first_data = first_response.json()
    second_data = second_response.json()

    assert second_data["duplicate"] is True
    assert second_data["result"] == "ALREADY_PROCESSED"

    assert second_data["request_id"] == first_data["request_id"]
    assert second_data["server_received_at"] == first_data["server_received_at"]

    assert len(requests_store) == 1
    assert len(events_store) == 1


def test_same_event_id_with_different_payload_returns_409():
    event = sample_event()

    first_response = client.post(
        "/v1/sync/events",
        json=event
    )

    event["payload"]["description"] = (
        "Synthetic demo report: a person needs food."
    )

    second_response = client.post(
        "/v1/sync/events",
        json=event
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    assert len(requests_store) == 1
    assert len(events_store) == 1


def test_synced_request_is_retrievable():
    response = client.post(
        "/v1/sync/events",
        json=sample_event()
    )

    request_id = response.json()["request_id"]

    get_response = client.get("/assistance-requests")

    assert get_response.status_code == 200
    assert get_response.json()["count"] == 1
    assert get_response.json()["items"][0]["request_id"] == request_id
