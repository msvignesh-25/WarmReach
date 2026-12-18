"""Smoke-test a deployed WarmReach stack with synthetic data. Never print tokens."""
import argparse
from datetime import datetime, timezone
from getpass import getpass
import json
import time
from uuid import uuid4

import boto3
import httpx


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def verify_api(client, volunteer, coordinator):
    def call(method, path, expected, token=None, body=None):
        headers = {"Authorization": "Bearer " + token} if token else {}
        response = client.request(method, path, headers=headers, json=body)
        require(response.status_code == expected,
                f"{method} {path.split('/')[1]} expected {expected}, received {response.status_code}")
        print(method, path.split("/")[1] or "shell", response.status_code)
        return response

    require("WarmReach" in call("GET", "/", 200).text, "Missing web shell")
    call("GET", "/sw.js", 200)
    call("POST", "/demo-session/coordinator", 404)
    require(call("GET", "/api/health", 200).json()["status"] == "healthy", "Health check failed")
    event = {
        "event_id": str(uuid4()), "event_type": "ASSISTANCE_REQUEST_CREATED",
        "schema_version": 1, "client_created_at": datetime.now(timezone.utc).isoformat(),
        "payload": {"description": "DEMO DATA cloud verification blanket request.",
                    "need_category": "blanket", "items_requested": ["blanket"],
                    "location_text": "DEMO_AREA_01", "language": "en"},
    }
    sync = "/api/v1/sync/events"
    reports = "/api/assistance-requests"
    call("GET", reports, 401)
    call("POST", sync, 401, body=event)
    first = call("POST", sync, 201, volunteer, event).json()
    require(first["event_id"] == event["event_id"] and first["duplicate"] is False,
            "First acknowledgement invalid")
    retry = call("POST", sync, 200, volunteer, event).json()
    require(retry == dict(first, duplicate=True, result="ALREADY_PROCESSED"), "Replay mismatch")
    key = first["request_id"]
    report = reports + "/" + key
    change = {"expected_version": 1, "status": "REVIEWED"}
    call("GET", reports, 403, volunteer)
    call("PATCH", report + "/status", 401, body=change)
    call("PATCH", report + "/status", 403, volunteer, change)
    current = call("GET", report, 200, coordinator).json()
    require(current["version"] == 1 and current["status"] == "PENDING_REVIEW", "Denied write mutated state")
    call("PATCH", report + "/status", 200, coordinator, change)
    call("PATCH", report + "/status", 409, coordinator, dict(change, status="CLOSED"))
    current = call("GET", report, 200, coordinator).json()
    require(current["version"] == 2 and current["status"] == "REVIEWED", "Incorrect saved version")
    return key


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", required=True)
    parser.add_argument("--stack", required=True)
    args = parser.parse_args()
    session = boto3.Session(region_name=args.region)
    cf = session.client("cloudformation")
    stack = cf.describe_stacks(StackName=args.stack)["Stacks"][0]
    require(stack["StackStatus"] in ("CREATE_COMPLETE", "UPDATE_COMPLETE"), "Stack not ready")
    outputs = {row["OutputKey"]: row["OutputValue"] for row in stack["Outputs"]}
    gateway = cf.describe_stack_resource(StackName=args.stack, LogicalResourceId="Gateway")
    gateway_id = gateway["StackResourceDetail"]["PhysicalResourceId"]
    endpoint = session.client("apigatewayv2").get_api(ApiId=gateway_id)["ApiEndpoint"]
    require(endpoint.startswith("https://") and endpoint == outputs["BaseUrl"], "Gateway mismatch")
    volunteer = getpass("Volunteer test access token: ").strip()
    coordinator = getpass("Coordinator test access token: ").strip()
    require(volunteer and coordinator and volunteer != coordinator, "Two distinct test identities required")
    start = int(time.time() * 1000)
    with httpx.Client(base_url=endpoint, timeout=30, follow_redirects=False) as client:
        key = verify_api(client, volunteer, coordinator)
    result = session.client("dynamodb").get_item(
        TableName=outputs["TableName"], Key={"pk": {"S": f"audit:{key}:2"}}, ConsistentRead=True)
    audit = json.loads(result["Item"]["body"]["S"])
    require(audit["status"] == "REVIEWED" and audit["version"] == 2, "Audit mismatch")
    logs = session.client("logs")
    markers = {"sync_accepted", "sync_duplicate", "status_changed"}
    for _ in range(12):
        for page in logs.get_paginator("filter_log_events").paginate(
                logGroupName=outputs["LogGroup"], startTime=start):
            for entry in page["events"]:
                text = entry["message"]
                require(all(s not in text for s in (volunteer, coordinator, "DEMO DATA cloud verification")),
                        "Sensitive test data found in log window")
                markers = {marker for marker in markers if marker not in text}
        if not markers:
            print("Verified API, DynamoDB audit and CloudWatch activity in the test window.")
            return
        time.sleep(5)
    raise RuntimeError("CloudWatch evidence incomplete")


if __name__ == "__main__":
    main()
