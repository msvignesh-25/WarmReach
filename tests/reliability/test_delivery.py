"""Local fault injection. The test queue is not the field application's outbox."""
import asyncio
import json
import socket
import threading
from http.client import HTTPConnection
from time import monotonic, perf_counter
from uuid import uuid4

import pytest
import uvicorn

from backend.app.main import app

SYNC = "/v1/sync/events"
REPORTS = "/assistance-requests"


@pytest.mark.parametrize("failure", ["disconnect", "read_timeout"])
def test_connection_lost_after_acceptance(event, failure, auth_headers):
    """Withhold the first response body until the TCP client disconnects."""
    accepted = threading.Event()
    release = threading.Event()
    sent = []

    async def delayed_app(scope, receive, send):
        async def gate(message):
            if message["type"] == "http.response.body" and not sent:
                sent.append(json.loads(message["body"]))
                accepted.set()
                await asyncio.to_thread(release.wait, 5)
            await send(message)

        await app(scope, receive, gate)

    config = uvicorn.Config(delayed_app, lifespan="off", access_log=False,
                            log_level="error", http="h11", ws="none")
    server = uvicorn.Server(config)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        address = sock.getsockname()
        worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        first = HTTPConnection(*address, timeout=5)
        retry = HTTPConnection(*address, timeout=5)
        try:
            deadline = monotonic() + 5
            while not server.started:
                assert worker.is_alive() and monotonic() < deadline, "Server startup failed"
                worker.join(0.01)
            headers = {"Content-Type": "application/json", **auth_headers()}
            body = json.dumps(event)
            first.request("POST", SYNC, body, headers)
            assert accepted.wait(5), "Backend did not produce the first acknowledgement"
            if failure == "read_timeout":
                # Headers have arrived, but acceptance is uncertain to the client.
                with first.getresponse() as initial:
                    assert initial.status == 201
                    first.sock.settimeout(0.15)
                    with pytest.raises(TimeoutError):
                        initial.read()
            first.close()  # no response body reaches the client
            release.set()
            assert sent[0]["result"] == "ACCEPTED"
            retry.request("POST", SYNC, body, headers)
            response = retry.getresponse()
            assert response.status == 200
            assert json.load(response) == dict(sent[0], result="ALREADY_PROCESSED", duplicate=True)
            retry.request("GET", REPORTS, headers=headers)
            assert json.load(retry.getresponse())["count"] == 1
            print(f"{failure}: accepted=201 retry=200 duplicate=true records=1")
        finally:
            release.set()
            first.close()
            retry.close()
            server.should_exit = True
            worker.join(5)
            assert not worker.is_alive()


def test_retry_after_json_key_reordering(client, event):
    """Serializing the same payload in another key order must not cause a conflict."""
    first = client.post(SYNC, json=event)
    assert first.status_code == 201
    reordered = dict(reversed(list(event["payload"].items())))
    retry = client.post(SYNC, json=dict(event, payload=reordered))
    assert retry.status_code == 200
    assert retry.json() == dict(first.json(), duplicate=True, result="ALREADY_PROCESSED")
    assert client.get(REPORTS).json()["count"] == 1


def test_identical_reports_with_distinct_event_ids_survive_retries(client, event):
    """Two volunteers can independently submit the same synthetic description."""
    other = dict(event, event_id=str(uuid4()))
    receipts = {}
    for item in (event, other):
        response = client.post(SYNC, json=item)
        assert response.status_code == 201
        receipts[item["event_id"]] = response.json()["request_id"]
    assert len(set(receipts.values())) == 2
    for item in (other, event):
        retry = client.post(SYNC, json=item)
        assert retry.status_code == 200
        assert retry.json()["request_id"] == receipts[item["event_id"]]
    reports = client.get(REPORTS).json()
    assert reports["count"] == 2
    assert {row["request_id"] for row in reports["items"]} == set(receipts.values())


def test_intermittent_delivery_and_delayed_queue(client, event):
    # The oldest report is delivered last. Do not sleep or rely on wall-clock dates.
    events = [dict(event, event_id=str(uuid4()), client_created_at=f"2026-12-17T10:{i:02}:00Z")
              for i in range(10)]
    pending = list(reversed(events))
    failed = set()
    acknowledged = {}
    failures = duplicates = 0

    def attempt(fault=None):
        nonlocal failures, duplicates
        item = pending[0]
        key = item["event_id"]
        if fault != "offline":
            response = client.post(SYNC, json=item)
            assert response.status_code in (201, 200)
            if fault != "lost_ack":
                ack = response.json()
                assert ack["event_id"] == key
                assert ack["duplicate"] == (response.status_code == 200)
                duplicates += int(ack["duplicate"])
                acknowledged[key] = ack["request_id"]
                pending.pop(0)
                return
        failures += 1
        failed.add(key)

    attempt("offline")
    assert len(pending) == 10 and client.get(REPORTS).json()["count"] == 0
    for _ in range(3):
        attempt("lost_ack")
        attempt("offline")
        attempt()
    assert len(pending) == 7 and client.get(REPORTS).json()["count"] == 3
    attempt("offline")
    start = perf_counter()
    while pending:
        attempt()
    elapsed_ms = (perf_counter() - start) * 1000
    records = client.get(REPORTS).json()
    assert set(acknowledged) == {item["event_id"] for item in events}
    assert records["count"] == len(set(acknowledged.values())) == len(events)
    assert {row["request_id"] for row in records["items"]} == set(acknowledged.values())
    assert failed <= acknowledged.keys()
    assert duplicates == 3
    print(f"acknowledged={len(acknowledged)}/{len(events)} failures={failures} "
          f"recovered_events={len(failed)} duplicates={duplicates} "
          f"final_drain_7_ms={elapsed_ms:.2f}")


def test_late_retry_preserves_coordinator_update(client, event):
    first = client.post(SYNC, json=event)
    assert first.status_code == 201
    path = REPORTS + "/" + first.json()["request_id"]
    update = client.patch(path + "/status", json={"expected_version": 1, "status": "REVIEWED"})
    assert update.status_code == 200 and update.json()["version"] == 2
    for _ in range(5):
        duplicate = client.post(SYNC, json=event)
        assert duplicate.status_code == 200
        assert duplicate.json()["request_id"] == first.json()["request_id"]
    changed = dict(event, payload=dict(event["payload"], items_requested=["food"]))
    assert client.post(SYNC, json=changed).status_code == 409
    stale = client.patch(path + "/status", json={"expected_version": 1, "status": "CLOSED"})
    assert stale.status_code == 409
    assert client.get(path).json() == update.json()
    assert client.get(REPORTS).json()["count"] == 1
    print("late retries=5 altered_payload=409 stale_update=409 preserved=REVIEWED/v2")
