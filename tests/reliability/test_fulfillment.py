from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.app import main
from backend.app.storage import (
    Dynamo, StorageConfigurationError, StorageUnavailable, _open, _translate_aws_error, store,
)


@pytest.fixture(params=["sqlite", "dynamodb"])
def fulfillment_store(request, monkeypatch, tmp_path):
    monkeypatch.delenv("WARMREACH_TABLE", raising=False)
    monkeypatch.delenv("WARMREACH_DB", raising=False)
    _open.cache_clear()
    if request.param == "sqlite":
        monkeypatch.setenv("WARMREACH_DB", str(tmp_path / "fulfillment.sqlite3"))
        yield
    else:
        import boto3
        from moto import mock_aws
        monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
        monkeypatch.setenv("WARMREACH_TABLE", "warmreach-fulfillment-test")
        with mock_aws():
            boto3.client("dynamodb").create_table(
                TableName="warmreach-fulfillment-test", BillingMode="PAY_PER_REQUEST",
                KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}],
                AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}],
            )
            yield
    _open.cache_clear()


def make_request(client, auth_headers, event):
    result = client.post("/v1/sync/events", json=event,
                         headers=auth_headers("volunteer", sub="reporter"))
    assert result.status_code == 201
    request_id = result.json()["request_id"]
    reviewed = client.patch(
        f"/assistance-requests/{request_id}/status",
        json={"status": "REVIEWED", "expected_version": 1},
        headers=auth_headers("coordinator"),
    )
    assert reviewed.status_code == 200
    return request_id


def setup_stock(client, auth_headers, quantity=3):
    point = client.post("/resource-points", json={
        "name": "Synthetic north point", "area": "DEMO_AREA_01", "provider": "Demo partner",
    }, headers=auth_headers("coordinator"))
    assert point.status_code == 201
    point_audit = main.read_entity(f"point-audit:{point.json()['point_id']}:1")
    assert (point_audit["entity_type"], point_audit["entity_id"], point_audit["actor"]) == (
        "point", point.json()["point_id"], "test-user")
    stock = client.post(f"/resource-points/{point.json()['point_id']}/inventory", json={
        "resource_type": "blanket", "available_quantity": quantity, "reason": "Synthetic initial stock",
    }, headers=auth_headers("coordinator"))
    assert stock.status_code == 201
    inventory_audit = main.read_entity(f"inventory-audit:{stock.json()['resource_id']}:1")
    assert inventory_audit["action"] == "STOCK_ADDED" and inventory_audit["quantity"] == quantity
    return stock.json()


def assigned_identity(auth_headers, sub="worker-a"):
    token = auth_headers("volunteer", sub=sub)["Authorization"].removeprefix("Bearer ")
    return {"volunteer_access_token": token}


def create_assignment(client, event, auth_headers, quantity=3):
    stock = setup_stock(client, auth_headers, quantity=quantity)
    event["payload"]["requested_quantities"] = {"blanket": quantity}
    request_id = make_request(client, auth_headers, event)
    response = client.post(f"/assistance-requests/{request_id}/assignments",
                           headers=auth_headers("coordinator"), json={
        "expected_version": 2, **assigned_identity(auth_headers),
        "allocations": [{"resource_id": stock["resource_id"], "quantity": quantity}],
    })
    assert response.status_code == 201
    return request_id, stock["resource_id"], response.json()


def test_complete_fulfilment_lifecycle_and_access(fulfillment_store, client, event, auth_headers):
    coordinator = auth_headers("coordinator", sub="coordinator-a")
    volunteer = auth_headers("volunteer", sub="worker-a")
    stock = setup_stock(client, auth_headers)

    assert client.get("/resource-inventory", headers=auth_headers("volunteer")).status_code == 403
    assert client.post("/resource-points", json={"name": "No", "area": "Area", "provider": "X"},
                       headers=volunteer).status_code == 403
    event["payload"]["requested_quantities"] = {"blanket": 2}
    request_id = make_request(client, auth_headers, event)
    path = f"/assistance-requests/{request_id}"

    # Legacy status updates cannot skip reservation/assignment workflow.
    assert client.patch(path + "/status", json={"status": "ASSIGNED", "expected_version": 2},
                        headers=coordinator).status_code == 409
    assert main.read_entity(f"inventory:{stock['resource_id']}")["available_quantity"] == 3
    partial = client.post(path + "/assignments", headers=coordinator, json={
        "expected_version": 2, **assigned_identity(auth_headers),
        "allocations": [{"resource_id": stock["resource_id"], "quantity": 1}],
    })
    assert partial.status_code == 409
    assert main.read_entity(f"inventory:{stock['resource_id']}")["available_quantity"] == 3

    assigned = client.post(path + "/assignments", headers=coordinator, json={
        "expected_version": 2, **assigned_identity(auth_headers), "volunteer_sub": "forged-subject",
        "allocations": [{"resource_id": stock["resource_id"], "quantity": 2}],
    })
    assert assigned.status_code == 201
    task = assigned.json()
    assert task["volunteer_sub"] == "worker-a"
    current = main.read_entity(f"inventory:{stock['resource_id']}")
    assert (current["available_quantity"], current["reserved_quantity"]) == (1, 2)
    assert main.read_entity(f"report:{request_id}")["requested_quantities"] == {"blanket": 2}
    assert client.post(f"/assistance-requests/{request_id}/cancellation", headers=coordinator,
                       json={"expected_version": 3, "reason": "Cannot cancel active allocation"}).status_code == 409
    assert client.get("/tasks", headers=volunteer).json()["count"] == 1
    assert client.get("/tasks", headers=auth_headers("volunteer", sub="worker-b")).json()["count"] == 0
    assert client.get("/tasks", headers=coordinator).json()["count"] == 1
    assert client.post(f"/tasks/{task['task_id']}/response", headers=auth_headers("volunteer", sub="worker-b"),
                       json={"expected_version": 1, "action": "accept"}).status_code == 403
    assert client.post(f"/tasks/{task['task_id']}/verification", headers=volunteer,
                       json={"expected_version": 4, "verified": True}).status_code == 403

    response = client.post(f"/tasks/{task['task_id']}/response", headers=volunteer,
                           json={"expected_version": 1, "action": "accept"})
    assert response.status_code == 200 and response.json()["status"] == "ACCEPTED"
    assert client.post(f"/tasks/{task['task_id']}/response", headers=volunteer,
                       json={"expected_version": 1, "action": "accept"}).status_code == 409
    response = client.post(f"/tasks/{task['task_id']}/collection", headers=volunteer,
                           json={"expected_version": 2})
    assert response.status_code == 200 and response.json()["status"] == "COLLECTED"
    assert main.read_entity(f"inventory:{stock['resource_id']}")["reserved_quantity"] == 0
    assert client.patch(path + "/status", headers=coordinator,
                        json={"status": "CLOSED", "expected_version": 3}).status_code == 409

    delivery = [{"resource_id": stock["resource_id"], "quantity": 2}]
    assert client.post(f"/tasks/{task['task_id']}/delivery", headers=volunteer,
                       json={"expected_version": 3, "delivered": [
                           {"resource_id": stock["resource_id"], "quantity": 1}],
                             "volunteer_confirmation": True}).status_code == 409
    response = client.post(f"/tasks/{task['task_id']}/delivery", headers=volunteer,
                           json={"expected_version": 3, "delivered": delivery,
                                 "volunteer_confirmation": True})
    assert response.status_code == 200 and response.json()["status"] == "DELIVERY_REPORTED"
    rejected = client.post(f"/tasks/{task['task_id']}/verification", headers=coordinator,
                           json={"expected_version": 4, "verified": False, "note": "Check again"})
    assert rejected.status_code == 200 and rejected.json()["status"] == "DELIVERY_REJECTED"
    assert main.read_entity(f"report:{request_id}")["status"] == "ASSIGNED"
    assert client.post(f"/tasks/{task['task_id']}/delivery", headers=volunteer,
                       json={"expected_version": 5, "delivered": delivery,
                             "volunteer_confirmation": True}).status_code == 200
    assert main.read_entity(f"inventory:{stock['resource_id']}")["consumed_quantity"] == 2
    verified = client.post(f"/tasks/{task['task_id']}/verification", headers=coordinator,
                           json={"expected_version": 6, "verified": True})
    assert verified.status_code == 200 and verified.json()["status"] == "VERIFIED"
    current = main.read_entity(f"report:{request_id}")
    assert (current["status"], current["version"], current["delivery_verified"]) == ("ASSISTED", 4, True)
    assert main.read_entity(f"inventory:{stock['resource_id']}")["consumed_quantity"] == 2
    assert main.read_entity(f"task-audit:{task['task_id']}:5")["action"] == "DELIVERY_REJECTED"
    assert main.read_entity(f"task-audit:{task['task_id']}:6")["action"] == "DELIVERY_REPORTED"
    assert main.read_entity(f"task-audit:{task['task_id']}:7")["action"] == "VERIFIED"
    closed = client.patch(path + "/status", headers=coordinator,
                          json={"status": "CLOSED", "expected_version": 4})
    assert closed.status_code == 200
    assert (closed.json()["status"], closed.json()["version"]) == ("CLOSED", 5)


def test_inventory_bounds_and_explicit_cancellation(fulfillment_store, client, event, auth_headers):
    stock = setup_stock(client, auth_headers, quantity=1)
    path = f"/resource-inventory/{stock['resource_id']}"
    assert client.patch(path, headers=auth_headers("coordinator"),
                        json={"expected_version": 1, "quantity_delta": -2,
                              "reason": "Synthetic correction"}).status_code == 409
    assert client.patch(path, headers=auth_headers("coordinator"),
                        json={"expected_version": 1, "quantity_delta": 0,
                              "reason": "Synthetic correction"}).status_code == 422
    request_id = make_request(client, auth_headers, event)
    too_much = client.post(f"/assistance-requests/{request_id}/assignments",
                           headers=auth_headers("coordinator"), json={
        "expected_version": 2, **assigned_identity(auth_headers),
        "allocations": [{"resource_id": stock["resource_id"], "quantity": 2}],
    })
    assert too_much.status_code == 409
    assert main.read_entity(f"inventory:{stock['resource_id']}")["available_quantity"] == 1
    assert client.patch(f"/assistance-requests/{request_id}/status",
                        headers=auth_headers("coordinator"),
                        json={"status": "CLOSED", "expected_version": 2}).status_code == 409
    cancelled = client.post(f"/assistance-requests/{request_id}/cancellation",
                            headers=auth_headers("coordinator"),
                            json={"expected_version": 2, "reason": "Synthetic cancellation"})
    assert cancelled.status_code == 200
    assert cancelled.json()["closure_type"] == "CANCELLED"


def test_stock_adjustments_have_auditable_add_remove_semantics(fulfillment_store, client, auth_headers):
    stock = setup_stock(client, auth_headers, quantity=3)
    path = f"/resource-inventory/{stock['resource_id']}"
    added = client.patch(path, headers=auth_headers("coordinator"), json={
        "expected_version": 1, "quantity_delta": 2, "reason": "Synthetic receipt",
    })
    assert added.status_code == 200 and added.json()["available_quantity"] == 5
    audit = main.read_entity(f"inventory-audit:{stock['resource_id']}:2")
    assert (audit["action"], audit["quantity"], audit["actor"]) == ("STOCK_ADDED", 2, "test-user")
    removed = client.patch(path, headers=auth_headers("coordinator"), json={
        "expected_version": 2, "quantity_delta": -1, "reason": "Synthetic count correction",
    })
    assert removed.status_code == 200 and removed.json()["available_quantity"] == 4
    assert main.read_entity(f"inventory-audit:{stock['resource_id']}:3")["action"] == "STOCK_REMOVED"


def test_dynamodb_adapter_rejects_transactions_over_service_limit():
    adapter = object.__new__(Dynamo)
    adapter.table = "mock-table"
    oversized = {f"record:{index}": {"version": 1} for index in range(101)}
    with pytest.raises(ValueError, match="1 to 100 records"):
        adapter.commit(oversized)


@pytest.mark.parametrize("code,expected", [
    ("ThrottlingException", StorageUnavailable),
    ("AccessDeniedException", StorageConfigurationError),
])
def test_known_dynamodb_errors_are_classified_without_leaking_details(code, expected):
    from botocore.exceptions import ClientError

    error = ClientError({"Error": {"Code": code, "Message": "sensitive provider detail"}},
                        "TransactWriteItems")
    with pytest.raises(expected):
        _translate_aws_error(error, "transact_write_items")


def test_unrecognized_dynamodb_error_is_not_misclassified_as_transient():
    from botocore.exceptions import ClientError

    error = ClientError({"Error": {"Code": "UnexpectedProviderFailure",
                                    "Message": "provider detail"}}, "GetItem")
    with pytest.raises(ClientError) as raised:
        _translate_aws_error(error, "get_item")
    assert raised.value is error


@pytest.mark.parametrize("failure,status,detail", [
    (StorageUnavailable("private AWS detail"), 503, "Storage is temporarily unavailable."),
    (StorageConfigurationError("private AWS detail"), 500,
     "Storage configuration requires operator attention."),
])
def test_storage_failures_use_sanitized_http_responses(
    client, auth_headers, monkeypatch, failure, status, detail
):
    def fail(_prefix):
        raise failure

    monkeypatch.setattr(main, "list_entities", fail)
    response = client.get("/tasks", headers=auth_headers("coordinator"))
    assert response.status_code == status
    assert response.json() == {"detail": detail}
    assert "private AWS detail" not in response.text
    if status == 503:
        assert response.headers["Retry-After"] == "1"


def test_local_demo_assignment_is_limited_to_fixed_synthetic_identity(monkeypatch):
    monkeypatch.setenv("WARMREACH_LOCAL_DEMO", "true")
    monkeypatch.setenv("AUTH_JWT_ISSUER", "warmreach-local")
    monkeypatch.delenv("AWS_LAMBDA_FUNCTION_NAME", raising=False)
    valid = main.AssignmentCreate(expected_version=1, volunteer_sub="demo-volunteer",
                                  allocations=[{"resource_id": "demo", "quantity": 1}])
    assert main.assigned_volunteer_subject(valid) == "demo-volunteer"
    forged = main.AssignmentCreate(expected_version=1, volunteer_sub="forged-subject",
                                   allocations=[{"resource_id": "demo", "quantity": 1}])
    with pytest.raises(HTTPException) as error:
        main.assigned_volunteer_subject(forged)
    assert getattr(error.value, "status_code", None) == 403


def test_competing_allocations_cannot_oversubscribe(fulfillment_store, client, auth_headers, event):
    stock = setup_stock(client, auth_headers, quantity=1)
    event_two = {**event, "event_id": "4d7fd6c4-a273-4c01-9433-00c6bd55e920"}
    request_ids = [make_request(client, auth_headers, ev) for ev in (event, event_two)]

    def allocate(request_id):
        return client.post(f"/assistance-requests/{request_id}/assignments",
                           headers=auth_headers("coordinator"), json={
            "expected_version": 2, **assigned_identity(auth_headers),
            "allocations": [{"resource_id": stock["resource_id"], "quantity": 1}],
        }).status_code

    with ThreadPoolExecutor(max_workers=2) as workers:
        statuses = list(workers.map(allocate, request_ids))
    assert sorted(statuses) == [201, 409]
    current = main.read_entity(f"inventory:{stock['resource_id']}")
    assert current["available_quantity"] >= 0
    assert current["reserved_quantity"] == 1
    assert current["available_quantity"] + current["reserved_quantity"] == 1


def test_assignment_rejects_arbitrary_subject_without_verified_volunteer_token(client, event, auth_headers):
    stock = setup_stock(client, auth_headers)
    request_id = make_request(client, auth_headers, event)
    response = client.post(f"/assistance-requests/{request_id}/assignments",
                           headers=auth_headers("coordinator"), json={
        "expected_version": 2, "volunteer_sub": "invented-subject",
        "allocations": [{"resource_id": stock["resource_id"], "quantity": 1}],
    })
    assert response.status_code == 403


def test_wrong_role_token_rejected_and_inventory_adjustment_preserves_reservations(fulfillment_store, client, event, auth_headers):
    stock = setup_stock(client, auth_headers, quantity=3)
    request_id = make_request(client, auth_headers, event)
    assignment_path = f"/assistance-requests/{request_id}/assignments"
    coordinator_token = auth_headers("coordinator", sub="coordinator-target")["Authorization"].removeprefix("Bearer ")
    rejected = client.post(assignment_path, headers=auth_headers("coordinator"), json={
        "expected_version": 2, "volunteer_access_token": coordinator_token,
        "allocations": [{"resource_id": stock["resource_id"], "quantity": 1}],
    })
    assert rejected.status_code == 403

    assigned = client.post(assignment_path, headers=auth_headers("coordinator"), json={
        "expected_version": 2, **assigned_identity(auth_headers),
        "allocations": [{"resource_id": stock["resource_id"], "quantity": 1}],
    })
    assert assigned.status_code == 201
    item_path = f"/resource-inventory/{stock['resource_id']}"
    cannot_remove_reserved = client.patch(item_path, headers=auth_headers("coordinator"), json={
        "expected_version": 2, "quantity_delta": -3, "reason": "Synthetic stock count correction",
    })
    assert cannot_remove_reserved.status_code == 409
    item = main.read_entity(f"inventory:{stock['resource_id']}")
    assert (item["available_quantity"], item["reserved_quantity"]) == (2, 1)

    declined = client.post(f"/tasks/{assigned.json()['task_id']}/response",
                           headers=auth_headers("volunteer", sub="worker-a"),
                           json={"expected_version": 1, "action": "decline"})
    assert declined.status_code == 200
    item = main.read_entity(f"inventory:{stock['resource_id']}")
    assert (item["available_quantity"], item["reserved_quantity"]) == (3, 0)
    assert main.read_entity(f"inventory-audit:{stock['resource_id']}:3")["action"] == "RESERVATION_RELEASED"


@pytest.mark.parametrize("initial_status", ["OFFERED", "ACCEPTED"])
def test_coordinator_recovers_uncollected_assignment_once(
    fulfillment_store, client, event, auth_headers, initial_status
):
    request_id, resource_id, task = create_assignment(client, event, auth_headers)
    if initial_status == "ACCEPTED":
        accepted = client.post(f"/tasks/{task['task_id']}/response",
                               headers=auth_headers("volunteer", sub="worker-a"),
                               json={"expected_version": 1, "action": "accept"})
        assert accepted.status_code == 200
        task = accepted.json()

    path = f"/tasks/{task['task_id']}/recovery"
    body = {"expected_version": task["version"], "reason": "Volunteer unavailable"}
    assert client.post(path, headers=auth_headers("volunteer", sub="worker-a"),
                       json=body).status_code == 403
    recovered = client.post(path, headers=auth_headers("coordinator"), json=body)
    assert recovered.status_code == 200
    assert recovered.json()["status"] == "RECOVERED"
    assert recovered.json()["recovery_reason"] == "Volunteer unavailable"
    assert recovered.json()["allocations"] == task["allocations"]
    report = main.read_entity(f"report:{request_id}")
    assert (report["status"], report["assignment_id"], report["last_recovered_task_id"]) == (
        "REVIEWED", None, task["task_id"])
    inventory = main.read_entity(f"inventory:{resource_id}")
    assert (inventory["available_quantity"], inventory["reserved_quantity"],
            inventory["consumed_quantity"]) == (3, 0, 0)
    audit = main.read_entity(f"inventory-audit:{resource_id}:3")
    assert (audit["action"], audit["quantity"], audit["reason"]) == (
        "RESERVATION_RELEASED", 3, "Volunteer unavailable")
    assert client.post(path, headers=auth_headers("coordinator"), json=body).status_code == 409
    assert main.read_entity(f"inventory:{resource_id}")["available_quantity"] == 3


def test_recovery_reason_must_be_nonempty(client, event, auth_headers):
    _, _, task = create_assignment(client, event, auth_headers)
    result = client.post(f"/tasks/{task['task_id']}/recovery",
                         headers=auth_headers("coordinator"),
                         json={"expected_version": 1, "reason": "   "})
    assert result.status_code == 422


def test_recovery_and_collection_are_conditionally_serialized(
    fulfillment_store, client, event, auth_headers
):
    request_id, resource_id, task = create_assignment(client, event, auth_headers)
    accepted = client.post(f"/tasks/{task['task_id']}/response",
                           headers=auth_headers("volunteer", sub="worker-a"),
                           json={"expected_version": 1, "action": "accept"})
    assert accepted.status_code == 200
    task_id = task["task_id"]

    def recover():
        return client.post(f"/tasks/{task_id}/recovery", headers=auth_headers("coordinator"),
                           json={"expected_version": 2, "reason": "Volunteer unavailable"}).status_code

    def collect():
        return client.post(f"/tasks/{task_id}/collection",
                           headers=auth_headers("volunteer", sub="worker-a"),
                           json={"expected_version": 2}).status_code

    with ThreadPoolExecutor(max_workers=2) as workers:
        statuses = list(workers.map(lambda fn: fn(), (recover, collect)))
    assert sorted(statuses) == [200, 409]
    final_task = main.read_entity(f"task:{task_id}")
    inventory = main.read_entity(f"inventory:{resource_id}")
    report = main.read_entity(f"report:{request_id}")
    if final_task["status"] == "RECOVERED":
        assert report["status"] == "REVIEWED"
        assert (inventory["available_quantity"], inventory["reserved_quantity"],
                inventory["consumed_quantity"]) == (3, 0, 0)
    else:
        assert final_task["status"] == "COLLECTED"
        assert report["status"] == "ASSIGNED"
        assert (inventory["available_quantity"], inventory["reserved_quantity"],
                inventory["consumed_quantity"]) == (0, 0, 3)


@pytest.mark.parametrize("rejected_delivery", [False, True])
def test_reconciliation_returns_stock_and_keeps_lost_stock_unavailable(
    fulfillment_store, client, event, auth_headers, rejected_delivery
):
    request_id, resource_id, task = create_assignment(client, event, auth_headers)
    volunteer = auth_headers("volunteer", sub="worker-a")
    assert client.post(f"/tasks/{task['task_id']}/response", headers=volunteer,
                       json={"expected_version": 1, "action": "accept"}).status_code == 200
    collected = client.post(f"/tasks/{task['task_id']}/collection", headers=volunteer,
                            json={"expected_version": 2})
    assert collected.status_code == 200
    expected_version = 3
    if rejected_delivery:
        delivery = client.post(f"/tasks/{task['task_id']}/delivery", headers=volunteer,
                               json={"expected_version": 3,
                                     "delivered": [{"resource_id": resource_id, "quantity": 3}],
                                     "volunteer_confirmation": True})
        assert delivery.status_code == 200
        rejected = client.post(f"/tasks/{task['task_id']}/verification",
                               headers=auth_headers("coordinator"),
                               json={"expected_version": 4, "verified": False,
                                     "note": "Synthetic mismatch"})
        assert rejected.status_code == 200
        expected_version = 5

    path = f"/tasks/{task['task_id']}/reconciliation"
    body = {"expected_version": expected_version, "reason": "Two returned; one lost",
            "resources": [{"resource_id": resource_id, "returned_quantity": 2,
                           "lost_quantity": 1}]}
    assert client.post(path, headers=auth_headers("volunteer", sub="worker-a"),
                       json=body).status_code == 403
    reconciled = client.post(path, headers=auth_headers("coordinator"), json=body)
    assert reconciled.status_code == 200
    assert reconciled.json()["status"] == "RECONCILED"
    assert reconciled.json()["collected_resources"] == task["allocations"]
    assert reconciled.json()["reconciliation_reason"] == "Two returned; one lost"
    inventory = main.read_entity(f"inventory:{resource_id}")
    assert (inventory["available_quantity"], inventory["reserved_quantity"],
            inventory["consumed_quantity"]) == (2, 0, 1)
    report = main.read_entity(f"report:{request_id}")
    assert (report["status"], report["assignment_id"]) == ("REVIEWED", None)
    audit = main.read_entity(f"inventory-audit:{resource_id}:4")
    assert (audit["action"], audit["returned_quantity"], audit["lost_quantity"],
            audit["reason"]) == ("STOCK_RECONCILED", 2, 1, "Two returned; one lost")
    assert client.post(path, headers=auth_headers("coordinator"), json=body).status_code == 409
    assert main.read_entity(f"inventory:{resource_id}")["available_quantity"] == 2


@pytest.mark.parametrize("resources", [
    [{"resource_id": "missing", "returned_quantity": 3, "lost_quantity": 0}],
    [{"resource_id": "placeholder", "returned_quantity": 1, "lost_quantity": 1}],
])
def test_reconciliation_requires_exact_resource_quantities(
    fulfillment_store, client, event, auth_headers, resources
):
    _, resource_id, task = create_assignment(client, event, auth_headers)
    volunteer = auth_headers("volunteer", sub="worker-a")
    client.post(f"/tasks/{task['task_id']}/response", headers=volunteer,
                json={"expected_version": 1, "action": "accept"})
    client.post(f"/tasks/{task['task_id']}/collection", headers=volunteer,
                json={"expected_version": 2})
    if resources[0]["resource_id"] == "placeholder":
        resources = [{**resources[0], "resource_id": resource_id}]
    result = client.post(f"/tasks/{task['task_id']}/reconciliation",
                         headers=auth_headers("coordinator"),
                         json={"expected_version": 3, "reason": "Synthetic count", "resources": resources})
    assert result.status_code == 409
    assert main.read_entity(f"task:{task['task_id']}")["status"] == "COLLECTED"
    assert main.read_entity(f"inventory:{resource_id}")["consumed_quantity"] == 3

