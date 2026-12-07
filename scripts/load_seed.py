#!/usr/bin/env python3
"""Load the synthetic dataset into a deployed environment and run the aggregator.

Usage:
  python3 scripts/load_seed.py dev              # empty tables, reference date = today (IST)
  python3 scripts/load_seed.py dev --replace    # clear the three source tables first

--replace is needed to reload with a different date: candidate and leave keys
include the date, so old rows would otherwise stay and mix with the new ones.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import boto3
from botocore.config import Config

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data.seed import TABLE_KEYS, generate_dataset, write_dataset  # noqa: E402

LOGGER = logging.getLogger("load_seed")
REGION = "ap-south-1"


def has_items(table: Any) -> bool:
    return bool(table.scan(Limit=1).get("Items"))


def clear_table(table: Any, key_fields: tuple[str, ...]) -> int:
    names = {f"#k{index}": field for index, field in enumerate(key_fields)}
    request: dict[str, Any] = {
        "ProjectionExpression": ", ".join(names),
        "ExpressionAttributeNames": names,
    }
    deleted = 0
    while True:
        page = table.scan(**request)
        with table.batch_writer() as writer:
            for item in page.get("Items", []):
                writer.delete_item(Key={field: item[field] for field in key_fields})
                deleted += 1
        if not page.get("LastEvaluatedKey"):
            return deleted
        request["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def load(dynamodb: Any, environment: str, as_of: date, replace: bool) -> dict[str, int]:
    """Write the three source tables; refuse to mix with existing rows."""
    tables = {
        name: dynamodb.Table(f"wfa-{environment}-{name.replace('_', '-')}")
        for name in TABLE_KEYS
    }
    occupied = [table.name for table in tables.values() if has_items(table)]
    if occupied and not replace:
        raise SystemExit(f"Tables already contain data: {', '.join(occupied)}. Use --replace.")
    for name, table in tables.items():
        if replace:
            LOGGER.info("cleared %s rows from %s", clear_table(table, TABLE_KEYS[name]), table.name)
    dataset = generate_dataset(as_of)
    LOGGER.info("writing (small tables: this can take a few minutes)")
    write_dataset(tables, dataset, as_of=as_of)
    return {name: len(rows) for name, rows in dataset.items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("environment", choices=("dev", "prod"))
    parser.add_argument("--as-of", type=date.fromisoformat,
                        default=datetime.now(ZoneInfo("Asia/Kolkata")).date())
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    config = Config(region_name=REGION, read_timeout=180,
                    retries={"mode": "adaptive", "max_attempts": 15})
    session = boto3.session.Session(region_name=REGION)
    counts = load(session.resource("dynamodb", config=config), args.environment,
                  args.as_of, args.replace)
    LOGGER.info("loaded %s for %s", counts, args.as_of.isoformat())

    result = session.client("lambda", config=config).invoke(
        FunctionName=f"wfa-{args.environment}-aggregator",
        Payload=json.dumps({"as_of": args.as_of.isoformat()}).encode(),
    )
    body = result["Payload"].read().decode()
    LOGGER.info("aggregator: %s", body)
    return 1 if result.get("FunctionError") else 0


if __name__ == "__main__":
    raise SystemExit(main())
