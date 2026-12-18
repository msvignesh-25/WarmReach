"""Atomic creation and versioned updates for the demo and Lambda."""
import json
import os
import sqlite3
from contextlib import closing
from functools import lru_cache


class SQLite:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db:
            db.execute("CREATE TABLE IF NOT EXISTS records (key TEXT PRIMARY KEY, body TEXT NOT NULL)")

    def get(self, key):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT body FROM records WHERE key=?", (key,)).fetchone()
            return json.loads(row[0]) if row else None

    def reports(self):
        with closing(sqlite3.connect(self.path)) as db:
            return [json.loads(row[0]) for row in db.execute(
                "SELECT body FROM records WHERE key LIKE 'report:%'")]

    def commit(self, records, expected=None):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            for key, value in records.items():
                current = db.execute("SELECT body FROM records WHERE key=?", (key,)).fetchone()
                version = expected if key.startswith("report:") else None
                if (json.loads(current[0])["version"] if current else None) != version:
                    db.rollback()
                    return False
                db.execute("INSERT OR REPLACE INTO records VALUES (?,?)", (key, json.dumps(value)))
        return True


class Dynamo:
    def __init__(self, table):
        import boto3
        self.client = boto3.client("dynamodb")
        self.table = table

    def get(self, key):
        item = self.client.get_item(TableName=self.table, Key={"pk": {"S": key}},
                                    ConsistentRead=True).get("Item")
        return json.loads(item["body"]["S"]) if item else None

    def reports(self):
        rows = []
        pages = self.client.get_paginator("scan").paginate(
            TableName=self.table, ConsistentRead=True, FilterExpression="begins_with(pk, :p)",
            ExpressionAttributeValues={":p": {"S": "report:"}})
        for page in pages:
            rows.extend(json.loads(item["body"]["S"]) for item in page["Items"])
        return rows

    def commit(self, records, expected=None):
        writes = []
        for key, value in records.items():
            put = {"TableName": self.table, "ConditionExpression": "attribute_not_exists(pk)",
                   "Item": {"pk": {"S": key}, "body": {"S": json.dumps(value)},
                            "revision": {"N": str(value["version"])}}}
            if expected is not None and key.startswith("report:"):
                put.update(ConditionExpression="#v = :v", ExpressionAttributeNames={"#v": "revision"},
                           ExpressionAttributeValues={":v": {"N": str(expected)}})
            writes.append({"Put": put})
        try:
            self.client.transact_write_items(TransactItems=writes)
        except self.client.exceptions.TransactionCanceledException as error:
            reasons = error.response.get("CancellationReasons", [])
            if any(r["Code"] in ("ConditionalCheckFailed", "TransactionConflict") for r in reasons):
                return False
            raise
        return True


@lru_cache(maxsize=4)
def _open(table, path):
    if table and path:
        raise RuntimeError("Select one persistent store")
    if table:
        return Dynamo(table)
    if path:
        return SQLite(path)
    return None


def store():
    return _open(os.getenv("WARMREACH_TABLE"), os.getenv("WARMREACH_DB"))
