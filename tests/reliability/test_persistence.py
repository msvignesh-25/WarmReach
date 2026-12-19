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
    volunteer = auth_headers("volunteer", sub="worker-a")
    coordinator = auth_headers("coordinator", sub="coordinator-a")
    first = client.post(SYNC, json=event, headers=volunteer)
    assert first.status_code == 201
    key = first.json()["request_id"]
    _open.cache_clear()
    retry = client.post(SYNC, json=event, headers=volunteer)
    assert retry.status_code == 200
    assert retry.json()["request_id"] == key
    assert client.get(REPORTS, headers=coordinator).json()["count"] == 1

    path = f"{REPORTS}/{key}"
    reviewed = client.patch(path + "/status", json={"expected_version": 1, "status": "REVIEWED"},
                           headers=coordinator)
    assert reviewed.status_code == 200 and reviewed.json()["version"] == 2
    point = client.post("/resource-points", headers=coordinator, json={
        "name": "Synthetic point", "area": "DEMO_AREA_01", "provider": "Demo provider"})
    assert point.status_code == 201
    stock = client.post(f"/resource-points/{point.json()['point_id']}/inventory",
                        headers=coordinator,
                        json={"resource_type": "blanket", "available_quantity": 2,
                              "reason": "Synthetic initial stock"})
    assert stock.status_code == 201
    assignment = client.post(path + "/assignments", headers=coordinator, json={
        "expected_version": 2,
        "volunteer_access_token": volunteer["Authorization"].removeprefix("Bearer "),
        "allocations": [{"resource_id": stock.json()["resource_id"], "quantity": 1}],
    })
    assert assignment.status_code == 201
    task = assignment.json()
    task_path = f"/tasks/{task['task_id']}"
    assert client.post(task_path + "/response", headers=volunteer,
                       json={"expected_version": 1, "action": "accept"}).status_code == 200
    assert client.post(task_path + "/collection", headers=volunteer,
                       json={"expected_version": 2}).status_code == 200
    resource_id = stock.json()["resource_id"]
    assert store().get(f"inventory-audit:{resource_id}:2")["action"] == "STOCK_RESERVED"
    assert store().get(f"inventory-audit:{resource_id}:3")["action"] == "STOCK_COLLECTED"
    delivery = [{"resource_id": stock.json()["resource_id"], "quantity": 1}]
    assert client.post(task_path + "/delivery", headers=volunteer,
                       json={"expected_version": 3, "delivered": delivery,
                             "volunteer_confirmation": True}).status_code == 200
    verified = client.post(task_path + "/verification", headers=coordinator,
                           json={"expected_version": 4, "verified": True})
    assert verified.status_code == 200

    for version, action in [(3, "ASSIGNED"), (4, "DELIVERY_VERIFIED")]:
        audit = store().get(f"audit:{key}:{version}")
        assert audit["action"] == action and audit["actor"] == "coordinator-a"
    close = client.patch(path + "/status", json={"expected_version": 4, "status": "CLOSED"},
                         headers=coordinator)
    assert close.status_code == 200 and close.json()["version"] == 5
    audit = store().get(f"audit:{key}:5")
    assert audit["status"] == "CLOSED" and audit["actor"] == "coordinator-a"
    _open.cache_clear()
    assert client.get(path, headers=coordinator).json()["status"] == "CLOSED"
    event["payload"]["description"] = "DEMO DATA different request"
    assert client.post(SYNC, json=event, headers=volunteer).status_code == 409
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
