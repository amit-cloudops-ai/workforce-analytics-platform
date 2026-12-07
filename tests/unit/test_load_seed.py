"""The deployed-environment seed loader, against mocked DynamoDB."""

from __future__ import annotations

from datetime import date

import boto3
import pytest
from moto import mock_aws

from data.seed import TABLE_KEYS
from scripts.load_seed import load


def _tables(dynamodb):
    tables = {}
    for name, keys in TABLE_KEYS.items():
        roles = ["HASH", "RANGE"]
        tables[name] = dynamodb.create_table(
            TableName=f"wfa-dev-{name.replace('_', '-')}",
            KeySchema=[{"AttributeName": k, "KeyType": r} for k, r in zip(keys, roles, strict=False)],
            AttributeDefinitions=[{"AttributeName": k, "AttributeType": "S"} for k in keys],
            BillingMode="PAY_PER_REQUEST",
        )
    return tables


@mock_aws
def test_reload_with_a_new_date_leaves_no_old_rows() -> None:
    dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
    tables = _tables(dynamodb)
    load(dynamodb, "dev", date(2026, 11, 27), replace=False)

    with pytest.raises(SystemExit, match="--replace"):
        load(dynamodb, "dev", date(2027, 1, 15), replace=False)

    counts = load(dynamodb, "dev", date(2027, 1, 15), replace=True)
    for name, table in tables.items():
        assert table.scan(Select="COUNT")["Count"] == counts[name], name
