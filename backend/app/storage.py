"""Atomic persistence adapters for the demo and Lambda."""
import json
import logging
import os
import sqlite3
from contextlib import closing
from functools import lru_cache


logger = logging.getLogger("warmreach.storage")


class StorageUnavailable(RuntimeError):
    """A known transient persistence failure safe for clients to retry."""


class StorageConfigurationError(RuntimeError):
    """A persistence permission or configuration failure requiring operator action."""


_TRANSIENT_AWS_CODES = frozenset({
    "ProvisionedThroughputExceededException", "ThrottlingException",
    "RequestLimitExceeded", "InternalServerError", "ServiceUnavailable",
})
_CONFIGURATION_AWS_CODES = frozenset({
    "AccessDeniedException", "ResourceNotFoundException", "UnrecognizedClientException",
    "InvalidSignatureException", "IncompleteSignatureException", "ValidationException",
})
_TRANSIENT_TRANSACTION_REASONS = frozenset({
    "TransactionConflict", "ProvisionedThroughputExceeded", "ThrottlingError",
})


def _translate_aws_error(error, operation):
    """Translate only known AWS conditions; leave unknown failures as server errors."""
    transient_exception_types = ()
    configuration_exception_types = ()
    try:
        from botocore.exceptions import (
            ConnectTimeoutError, ConnectionClosedError, EndpointConnectionError,
            NoCredentialsError, PartialCredentialsError, ReadTimeoutError,
        )
        transient_exception_types = (EndpointConnectionError, ConnectTimeoutError,
                                     ReadTimeoutError, ConnectionClosedError)
        configuration_exception_types = (NoCredentialsError, PartialCredentialsError)
    except ImportError:  # pragma: no cover - boto3 installs botocore together
        pass

    if transient_exception_types and isinstance(error, transient_exception_types):
        logger.warning("dynamodb_transient_failure operation=%s type=%s", operation,
                       type(error).__name__)
        raise StorageUnavailable("DynamoDB is temporarily unavailable.") from error
    if configuration_exception_types and isinstance(error, configuration_exception_types):
        logger.error("dynamodb_configuration_failure operation=%s type=%s", operation,
                     type(error).__name__)
        raise StorageConfigurationError("DynamoDB credentials are unavailable.") from error

    response = getattr(error, "response", {}) or {}
    aws_error = response.get("Error", {}) if isinstance(response, dict) else {}
    code = aws_error.get("Code") if isinstance(aws_error, dict) else None
    if code in _TRANSIENT_AWS_CODES:
        logger.warning("dynamodb_transient_failure operation=%s code=%s", operation, code)
        raise StorageUnavailable("DynamoDB is temporarily unavailable.") from error
    if code in _CONFIGURATION_AWS_CODES:
        logger.error("dynamodb_configuration_failure operation=%s code=%s", operation, code)
        raise StorageConfigurationError("DynamoDB configuration or permissions need attention.") from error

    logger.exception("dynamodb_unclassified_failure operation=%s code=%s", operation, code)
    raise error


class SQLite:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db:
            db.execute("CREATE TABLE IF NOT EXISTS records (key TEXT PRIMARY KEY, body TEXT NOT NULL)")

    def get(self, key):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT body FROM records WHERE key=?", (key,)).fetchone()
            return json.loads(row[0]) if row else None

    def records(self, prefix):
        with closing(sqlite3.connect(self.path)) as db:
            return [json.loads(row[0]) for row in db.execute(
                "SELECT body FROM records WHERE key LIKE ?", (prefix + "%",))]

    def reports(self):
        return self.records("report:")

    def commit(self, records, expected=None, expected_versions=None):
        expected_versions = expected_versions or {}
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            for key, value in records.items():
                current = db.execute("SELECT body FROM records WHERE key=?", (key,)).fetchone()
                current_value = json.loads(current[0]) if current else None
                if key in expected_versions:
                    wanted = expected_versions[key]
                    if (current_value is None) != (wanted is None):
                        db.rollback()
                        return False
                    if wanted is not None and current_value.get("version") != wanted:
                        db.rollback()
                        return False
                elif key.startswith("report:") and expected is not None:
                    if current_value is None or current_value.get("version") != expected:
                        db.rollback()
                        return False
                elif current_value is not None:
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
        try:
            item = self.client.get_item(TableName=self.table, Key={"pk": {"S": key}},
                                        ConsistentRead=True).get("Item")
        except Exception as error:
            _translate_aws_error(error, "get_item")
        return json.loads(item["body"]["S"]) if item else None

    def records(self, prefix):
        rows = []
        try:
            pages = self.client.get_paginator("scan").paginate(
                TableName=self.table, ConsistentRead=True, FilterExpression="begins_with(pk, :p)",
                ExpressionAttributeValues={":p": {"S": prefix}})
            for page in pages:
                rows.extend(json.loads(item["body"]["S"]) for item in page["Items"])
        except Exception as error:
            _translate_aws_error(error, "scan")
        return rows

    def reports(self):
        return self.records("report:")

    def commit(self, records, expected=None, expected_versions=None):
        expected_versions = expected_versions or {}
        if not records or len(records) > 100:
            raise ValueError("DynamoDB transactions require 1 to 100 records.")
        writes = []
        for key, value in records.items():
            put = {"TableName": self.table,
                   "Item": {"pk": {"S": key}, "body": {"S": json.dumps(value)},
                            "revision": {"N": str(value.get("version", 1))}}}
            if key in expected_versions:
                wanted = expected_versions[key]
                if wanted is None:
                    put["ConditionExpression"] = "attribute_not_exists(pk)"
                else:
                    put.update(ConditionExpression="#v = :v",
                               ExpressionAttributeNames={"#v": "revision"},
                               ExpressionAttributeValues={":v": {"N": str(wanted)}})
            elif expected is not None and key.startswith("report:"):
                put.update(ConditionExpression="#v = :v",
                           ExpressionAttributeNames={"#v": "revision"},
                           ExpressionAttributeValues={":v": {"N": str(expected)}})
            else:
                put["ConditionExpression"] = "attribute_not_exists(pk)"
            writes.append({"Put": put})
        try:
            self.client.transact_write_items(TransactItems=writes)
        except self.client.exceptions.TransactionCanceledException as error:
            reasons = error.response.get("CancellationReasons") or []
            codes = {reason.get("Code") for reason in reasons if isinstance(reason, dict)}
            if "ConditionalCheckFailed" in codes:
                return False
            if codes.intersection(_TRANSIENT_TRANSACTION_REASONS):
                logger.warning("dynamodb_transient_failure operation=transact_write_items reasons=%s",
                               sorted(codes.intersection(_TRANSIENT_TRANSACTION_REASONS)))
                raise StorageUnavailable("DynamoDB is temporarily unavailable.") from error
            _translate_aws_error(error, "transact_write_items")
        except Exception as error:
            _translate_aws_error(error, "transact_write_items")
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
