"""Regression tests for the clarified v1 OpenAPI contract."""

from __future__ import annotations

from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from openapi_spec_validator import validate

ROOT = Path(__file__).resolve().parents[2]
OPENAPI_PATH = ROOT / "docs" / "openapi.yaml"


def load_spec() -> dict:
    with OPENAPI_PATH.open(encoding="utf-8") as source:
        return yaml.safe_load(source)


def test_openapi_document_is_valid() -> None:
    validate(load_spec())


def test_month_schema_accepts_only_calendar_months() -> None:
    spec = load_spec()
    schema = spec["components"]["schemas"]["Month"]
    validator = Draft202012Validator(schema)

    for month in ("2026-01", "2026-06", "2026-12"):
        assert validator.is_valid(month)

    for month in ("2026-00", "2026-13", "2026-1", "2026-11junk", "26-11"):
        assert not validator.is_valid(month)


def test_month_query_parameters_reject_invalid_calendar_months() -> None:
    spec = load_spec()
    for endpoint in ("/metrics/leave", "/metrics/funnel"):
        parameter = next(
            item
            for item in spec["paths"][endpoint]["get"]["parameters"]
            if item["name"] == "month"
        )
        validator = Draft202012Validator(parameter["schema"])
        assert validator.is_valid("2026-11")
        assert not validator.is_valid("2026-13")
        assert not validator.is_valid("2026-11junk")


def test_risk_factors_require_one_of_each_type() -> None:
    spec = load_spec()
    schema = spec["components"]["schemas"]["RiskEmployee"]["properties"]["factors"]
    validator = Draft202012Validator(schema)
    performance = {"factor": "performance", "input": {"performance_score": 2}, "weighted_points": 30}
    leave = {"factor": "leave", "input": {"leave_days_12m": 20}, "weighted_points": 25}
    tenure = {"factor": "tenure", "input": {"tenure_months": 8}, "weighted_points": 20}

    assert validator.is_valid([performance, leave, tenure])
    assert validator.is_valid([tenure, performance, leave])
    assert not validator.is_valid([performance, performance, leave])
    assert not validator.is_valid([performance, leave, leave])
    unknown = {"factor": "unknown", "input": {}, "weighted_points": 0}
    assert not validator.is_valid([performance, leave, unknown])
