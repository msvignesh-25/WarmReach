"""Defensive checks against isolated synthetic records in the local FastAPI app."""
import logging

import pytest

SYNC = "/v1/sync/events"
REPORTS = "/assistance-requests"


@pytest.mark.parametrize("field,value", [
    ("event_id", "invalid"),
    ("event_type", "UNKNOWN"),
    ("schema_version", 2),
    ("client_created_at", "invalid"),
    ("payload.need_category", "unknown"),
    ("payload.description", "short"),
    ("payload.description", "x" * 1001),
    ("payload.items_requested", []),
    ("payload.items_requested", ["blanket"] * 11),
], ids=["uuid", "type", "schema", "timestamp", "category", "short", "long", "empty", "too_many"])
def test_invalid_event_has_no_side_effect(client, event, field, value):
    invalid = {**event, "payload": dict(event["payload"])}
    target = invalid["payload"] if field.startswith("payload.") else invalid
    target[field.split(".")[-1]] = value
    assert client.post(SYNC, json=invalid).status_code == 422
    assert client.get(REPORTS).json()["count"] == 0
    # A rejected submission must not consume a valid event ID.
    assert client.post(SYNC, json=event).status_code == 201


@pytest.mark.parametrize("length,count", [(10, 1), (1000, 10)])
def test_inclusive_payload_limits_survive_sync(client, event, length, count):
    payload = event["payload"]
    payload["description"] = "DEMO DATA:".ljust(length, "x")
    payload["items_requested"] = ["blanket"] * count
    receipt = client.post(SYNC, json=event)
    assert receipt.status_code == 201
    report = client.get(REPORTS + "/" + receipt.json()["request_id"])
    assert report.status_code == 200
    assert report.json()["description"] == payload["description"]
    assert report.json()["items_requested"] == payload["items_requested"]


def test_malformed_json_does_not_create_report(client):
    response = client.post(SYNC, content=b'{"payload":', headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    assert client.get(REPORTS).json()["count"] == 0


def test_demo_text_absent_from_local_logs(client, event, caplog):
    with caplog.at_level(logging.INFO):
        assert client.post(SYNC, json=event).status_code == 201
        assert client.post(SYNC, json=event).status_code == 200
        assert client.post(SYNC, json=dict(event, schema_version=2)).status_code == 422
    assert event["payload"]["description"] not in caplog.text


class MissingAuthentication(AssertionError):
    """Only the observed anonymous success is an expected failure."""


@pytest.mark.parametrize("operation", ["submit", "list", "update"])
@pytest.mark.xfail(strict=True, raises=MissingAuthentication,
                   reason="Local prototype lacks authentication. Revisit with verified identities.")
def test_unauthenticated_access_denied(client, event, operation):
    from backend.app import main

    if operation == "submit":
        response = client.post(SYNC, json=event)
    elif operation == "list":
        response = client.get(REPORTS)
    else:
        # Seed through the local business function, independent of HTTP authentication.
        report = main.create_assistance_request(main.AssistanceRequestCreate(**event["payload"]))
        path = REPORTS + "/" + report["request_id"] + "/status"
        response = client.patch(path, json={"expected_version": 1, "status": "REVIEWED"})
    print(f"anonymous {operation}: expected=401 observed={response.status_code}")
    if response.status_code == (201 if operation == "submit" else 200):
        raise MissingAuthentication(f"Anonymous {operation} returned {response.status_code}")
    assert response.status_code == 401
    if operation == "update":
        assert main.requests_store[report["request_id"]]["status"] == "PENDING_REVIEW"
    elif operation == "submit":
        assert not main.requests_store and not main.events_store
