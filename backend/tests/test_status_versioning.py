import pytest
from fastapi.testclient import TestClient

from backend.app.main import app, requests_store, events_store


client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_stores():
    requests_store.clear()
    events_store.clear()

    yield

    requests_store.clear()
    events_store.clear()


def create_request():
    response = client.post(
        "/assistance-requests",
        json={
            "description": "Synthetic report: a person needs a warm blanket.",
            "need_category": "blanket",
            "items_requested": ["blanket"],
            "location_text": "DEMO_AREA_01",
            "language": "en"
        }
    )

    assert response.status_code == 201

    return response.json()["request_id"]


def test_successful_status_update_increments_version():

    request_id = create_request()

    response = client.patch(
        f"/assistance-requests/{request_id}/status",
        json={
            "status": "REVIEWED",
            "expected_version": 1
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "REVIEWED"
    assert data["version"] == 2


def test_stale_version_returns_409():

    request_id = create_request()

    first_update = client.patch(
        f"/assistance-requests/{request_id}/status",
        json={
            "status": "REVIEWED",
            "expected_version": 1
        }
    )

    assert first_update.status_code == 200

    stale_update = client.patch(
        f"/assistance-requests/{request_id}/status",
        json={
            "status": "CLOSED",
            "expected_version": 1
        }
    )

    assert stale_update.status_code == 409

    current_request = client.get(
        f"/assistance-requests/{request_id}"
    ).json()

    assert current_request["status"] == "REVIEWED"
    assert current_request["version"] == 2


def test_invalid_transition_returns_409():

    request_id = create_request()

    response = client.patch(
        f"/assistance-requests/{request_id}/status",
        json={
            "status": "ASSISTED",
            "expected_version": 1
        }
    )

    assert response.status_code == 409

    current_request = client.get(
        f"/assistance-requests/{request_id}"
    ).json()

    assert current_request["status"] == "PENDING_REVIEW"
    assert current_request["version"] == 1


def test_same_status_does_not_increment_version():

    request_id = create_request()

    response = client.patch(
        f"/assistance-requests/{request_id}/status",
        json={
            "status": "PENDING_REVIEW",
            "expected_version": 1
        }
    )

    assert response.status_code == 200
    assert response.json()["version"] == 1


def test_missing_expected_version_is_rejected():

    request_id = create_request()

    response = client.patch(
        f"/assistance-requests/{request_id}/status",
        json={
            "status": "REVIEWED"
        }
    )

    assert response.status_code == 422
