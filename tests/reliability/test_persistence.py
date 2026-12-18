from concurrent.futures import ThreadPoolExecutor

import pytest

from backend.app.storage import SQLite, _open, store

SYNC = "/v1/sync/events"
REPORTS = "/assistance-requests"


@pytest.fixture(params=["sqlite", "dynamodb"])
def durable(request, monkeypatch, tmp_path):
    monkeypatch.delenv("WARMREACH_TABLE", raising=False)
    monkeypatch.delenv("WARMREACH_DB", raising=False)
    _open.cache_clear()
    if request.param == "sqlite":
        monkeypatch.setenv("WARMREACH_DB", str(tmp_path / "demo.db"))
        yield
    else:
        import boto3
        from moto import mock_aws
        monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
        monkeypatch.setenv("WARMREACH_TABLE", "warmreach-test")
        with mock_aws():
            boto3.client("dynamodb").create_table(
                TableName="warmreach-test", BillingMode="PAY_PER_REQUEST",
                KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}],
                AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}])
            yield
    _open.cache_clear()


def test_receipt_replay_lifecycle_and_audit(durable, client, event, auth_headers):
    first = client.post(SYNC, json=event, headers=auth_headers("volunteer"))
    assert first.status_code == 201
    key = first.json()["request_id"]
    _open.cache_clear()
    retry = client.post(SYNC, json=event)
    assert retry.status_code == 200
    assert retry.json()["request_id"] == key
    assert client.get(REPORTS).json()["count"] == 1
    path = f"{REPORTS}/{key}"
    for version, state in enumerate(["REVIEWED", "ASSIGNED", "ASSISTED", "CLOSED"], 1):
        body = {"expected_version": version, "status": state}
        assert client.patch(path + "/status", json=body).status_code == 200
        assert client.patch(path + "/status", json=body).status_code == 409
        audit = store().get(f"audit:{key}:{version + 1}")
        assert audit["status"] == state and audit["actor"] == "test-user"
    _open.cache_clear()
    assert client.get(path).json()["version"] == 5
    assert client.get(path).json()["status"] == "CLOSED"
    event["payload"]["description"] = "DEMO DATA different request"
    assert client.post(SYNC, json=event).status_code == 409
    assert len(store().reports()) == 1


def test_competing_writes_preserve_one_effect(tmp_path):
    db = SQLite(str(tmp_path / "race.db"))

    def ingest(i):
        return db.commit({f"report:{i}": {"version": 1}, "event:one": {"version": 1, "id": i}})

    with ThreadPoolExecutor(max_workers=6) as pool:
        assert sum(pool.map(ingest, range(12))) == 1
        assert len(db.reports()) == 1
        key = "report:" + str(db.get("event:one")["id"])
        def update(i):
            return db.commit({key: {"version": 2, "writer": i}}, expected=1)
        assert sum(pool.map(update, range(12))) == 1
        assert db.get(key)["version"] == 2


def test_fixtures_and_public_stock(client, event):
    stock = client.get("/resources").json()["items"]
    assert stock and all(row["is_demo_data"] and row["available_quantity"] >= 0 for row in stock)
    assert len({r["resource_id"] for r in stock}) == len(stock)
    event.pop("event_id")
    assert client.post(SYNC, json=event).status_code == 422
    assert client.get(REPORTS).json()["count"] == 0
