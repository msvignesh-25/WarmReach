"""Reproducible interruption schedule against the in-process prototype."""

import asyncio
import json
from statistics import median
from time import perf_counter
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from starlette.responses import Response

from backend.app.main import app


@pytest.mark.parametrize("delay_ms", [0, 50])
def test_recovery_after_service_unavailable(event, tmp_path, delay_ms, auth_headers):
    """Test-only disk queue. Reopen files between attempts, including after 503."""
    unavailable = True

    async def impaired(scope, receive, send):
        if scope["type"] == "http" and scope["path"] == "/v1/sync/events":
            if unavailable:
                await Response(status_code=503)(scope, receive, send)
                return
            await asyncio.sleep(delay_ms / 1000)
        await app(scope, receive, send)

    created = set()
    acknowledged = {}
    failed = set()
    drain_ms = []
    with TestClient(impaired) as session:
        session.headers.update(auth_headers())
        for cycle in range(3):
            unavailable = True
            for index in range(4):
                key = str(uuid4())
                created.add(key)
                item = dict(event, event_id=key)
                item["payload"] = dict(event["payload"], location_text=f"DEMO_AREA_{index:02d}")
                (tmp_path / f"{key}.json").write_text(json.dumps(item), encoding="utf-8")

            for path in sorted(tmp_path.glob("*.json")):
                result = session.post("/v1/sync/events", json=json.loads(path.read_bytes()))
                assert result.status_code == 503
                failed.add(path.stem)
            assert len(list(tmp_path.glob("*.json"))) == 4
            assert session.get("/assistance-requests").json()["count"] == cycle * 4

            unavailable = False
            start = perf_counter()
            for path in sorted(tmp_path.glob("*.json")):
                result = session.post("/v1/sync/events", json=json.loads(path.read_bytes()))
                assert result.status_code == 201
                ack = result.json()
                assert ack["event_id"] == path.stem and ack["result"] == "ACCEPTED"
                assert ack["duplicate"] is False
                acknowledged[path.stem] = ack["request_id"]
                path.unlink()
            drain_ms.append((perf_counter() - start) * 1000)
            assert not list(tmp_path.glob("*.json"))
            reports = session.get("/assistance-requests").json()
            assert reports["count"] == len(created)
            assert {r["request_id"] for r in reports["items"]} == set(acknowledged.values())

    assert failed == created == set(acknowledged)
    assert len(set(acknowledged.values())) == 12
    print(f"delay_ms={delay_ms} cycles=3 failed_503={len(failed)} "
          f"recovered={len(acknowledged)}/{len(created)} "
          f"drain_4_ms={[round(t, 1) for t in drain_ms]} median_ms={median(drain_ms):.1f}")
