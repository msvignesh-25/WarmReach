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
    ("payload.requested_quantities", {"food": 2}),
    ("payload.requested_quantities", {"blanket": 0}),
], ids=["uuid", "type", "schema", "timestamp", "category", "short", "long", "empty", "too_many", "quantity_category_mismatch", "zero_quantity"])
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


@pytest.mark.parametrize("streaming", [False, True])
def test_total_body_limit(client, streaming):
    data = b" " * (64 * 1024) + b"{}"
    body = iter([data[:4096], data[4096:]]) if streaming else data
    result = client.post(SYNC, content=body, headers={"Content-Type": "application/json"})
    assert result.status_code == 413
    assert client.get(REPORTS).json()["count"] == 0


def test_validation_response_omits_report_text(client, event):
    event["payload"]["description"] = "synthetic-private-marker" * 60
    response = client.post(SYNC, json=event)
    assert response.status_code == 422
    assert "synthetic-private-marker" not in response.text


def test_demo_text_absent_from_local_logs(client, event, caplog):
    with caplog.at_level(logging.INFO):
        assert client.post(SYNC, json=event).status_code == 201
        assert client.post(SYNC, json=event).status_code == 200
        assert client.post(SYNC, json=dict(event, schema_version=2)).status_code == 422
    assert event["payload"]["description"] not in caplog.text


@pytest.mark.parametrize("operation", ["submit", "list", "update"])
def test_unauthenticated_access_denied(client, event, operation):
    from backend.app import main

    del client.headers["Authorization"]
    if operation == "submit":
        response = client.post(SYNC, json=event)
    elif operation == "list":
        response = client.get(REPORTS)
    else:
        # Seed through the local business function, independent of HTTP authentication.
        report = main.create_assistance_request(main.AssistanceRequestCreate(**event["payload"]))
        path = REPORTS + "/" + report["request_id"] + "/status"
        response = client.patch(
            path,
            json={"expected_version": 1, "status": "REVIEWED"},
        )
    print(f"anonymous {operation}: expected=401 observed={response.status_code}")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    if operation == "update":
        assert main.requests_store[report["request_id"]]["status"] == "PENDING_REVIEW"
    elif operation == "submit":
        assert not main.requests_store and not main.events_store


def test_volunteer_can_submit_but_cannot_list_or_update(client, event, auth_headers):
    volunteer = auth_headers("volunteer")
    submitted = client.post(SYNC, json=event, headers=volunteer)
    assert submitted.status_code == 201

    assert client.get(REPORTS, headers=volunteer).status_code == 403
    request_id = submitted.json()["request_id"]
    update = client.patch(
        f"{REPORTS}/{request_id}/status",
        json={"expected_version": 1, "status": "REVIEWED", "role": "coordinator"},
        headers=volunteer,
    )
    assert update.status_code == 403
    record = client.get(f"{REPORTS}/{request_id}", headers=auth_headers("coordinator")).json()
    assert (record["status"], record["version"]) == ("PENDING_REVIEW", 1)
    print("volunteer submit=201 list=403 update=403 preserved=PENDING_REVIEW/v1")


def test_coordinator_can_list_and_update(client, event, auth_headers):
    created = client.post(SYNC, json=event, headers=auth_headers("volunteer"))
    assert created.status_code == 201
    request_id = created.json()["request_id"]

    listed = client.get(REPORTS, headers=auth_headers("coordinator"))
    assert listed.status_code == 200
    assert listed.json()["count"] == 1

    updated = client.patch(
        f"{REPORTS}/{request_id}/status",
        json={"expected_version": 1, "status": "REVIEWED"},
        headers=auth_headers("coordinator"),
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "REVIEWED"
    assert updated.json()["version"] == 2
    print("coordinator list=200 update=200 saved=REVIEWED/v2")


@pytest.mark.parametrize("claims", [
    {"exp": 1},
    {"sub": "test-user", "role": "coordinator", "iss": "wrong", "aud": "warmreach-api"},
])
def test_expired_or_wrong_issuer_token_is_rejected(client, auth_headers, claims):
    response = client.get(REPORTS, headers=auth_headers(**claims))
    assert response.status_code == 401


def test_invalid_signature_is_rejected(client):
    response = client.get(REPORTS, headers={"Authorization": "Bearer invalid.token.value"})
    assert response.status_code == 401
