"""DynamoDB scan and bounded batch-write helpers for the aggregator."""

from __future__ import annotations

import time
from collections.abc import Iterable
from typing import Any

from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

_RETRYABLE_CODES = {
    "InternalServerError",
    "ProvisionedThroughputExceededException",
    "RequestLimitExceeded",
    "ServiceUnavailable",
    "ThrottlingException",
}


def scan_all(table: Any) -> list[dict[str, Any]]:
    """Read every item from a table, following DynamoDB scan pagination."""
    items: list[dict[str, Any]] = []
    request: dict[str, Any] = {}
    while True:
        response = table.scan(**request)
        items.extend(response.get("Items", []))
        last_key = response.get("LastEvaluatedKey")
        if not last_key:
            return items
        request = {"ExclusiveStartKey": last_key}


def batch_put(
    table: Any,
    items: Iterable[dict[str, Any]],
    *,
    max_attempts: int = 5,
    base_delay: float = 0.1,
    sleep: Any = time.sleep,
) -> int:
    """Put items in batches of 25 and retry throttled/unprocessed writes.

    Retries are bounded. A persistent throttle or unprocessed batch raises
    RuntimeError so Lambda reports a failed invocation instead of false success.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least one")
    serializer = TypeSerializer()
    client = table.meta.client
    item_count = 0
    rows = list(items)

    for offset in range(0, len(rows), 25):
        pending = [
            {"PutRequest": {"Item": {
                key: serializer.serialize(value) for key, value in row.items()
            }}}
            for row in rows[offset : offset + 25]
        ]
        for attempt in range(max_attempts):
            try:
                response = client.batch_write_item(
                    RequestItems={table.name: pending}
                )
                pending = response.get("UnprocessedItems", {}).get(table.name, [])
            except ClientError as error:
                code = error.response.get("Error", {}).get("Code", "")
                if code not in _RETRYABLE_CODES or attempt == max_attempts - 1:
                    raise RuntimeError(
                        f"DynamoDB batch write failed for {table.name}: {code}"
                    ) from error
            else:
                if not pending:
                    item_count += min(25, len(rows) - offset)
                    break

            if attempt == max_attempts - 1:
                raise RuntimeError(
                    f"DynamoDB left writes unprocessed for {table.name} "
                    f"after {max_attempts} attempts"
                )
            sleep(base_delay * (2**attempt))

    return item_count
