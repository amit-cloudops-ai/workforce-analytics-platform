"""Tests for cohort-based recruitment funnel calculations."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from services.aggregator.metrics_funnel import calculate_recruitment_funnel  # noqa: E402


def test_funnel_counts_candidates_reaching_at_least_each_stage():
    events = [
        {"month": "2026-10", "candidate_id": "C1", "stage_reached": "received"},
        {"month": "2026-10", "candidate_id": "C2", "stage_reached": "shortlisted"},
        {"month": "2026-10", "candidate_id": "C3", "stage_reached": "interviewed"},
        {"month": "2026-10", "candidate_id": "C4", "stage_reached": "offered"},
        {"month": "2026-10", "candidate_id": "C5", "stage_reached": "joined"},
    ]
    result = calculate_recruitment_funnel(events, ["2026-10"])
    assert [result[f"funnel_{stage}"]["2026-10"] for stage in (
        "received", "shortlisted", "interviewed", "offered", "joined"
    )] == [5, 4, 3, 2, 1]


def test_empty_cohort_has_zero_for_every_stage():
    result = calculate_recruitment_funnel([], ["2026-10", "2026-11"])
    for metric in result.values():
        assert metric == {"2026-10": 0, "2026-11": 0}


def test_funnel_is_monotonic_for_mixed_cohort_and_ignores_other_months():
    events = [
        {"month": "2026-10", "candidate_id": "C1", "stage_reached": "received"},
        {"month": "2026-10", "candidate_id": "C2", "stage_reached": "offered"},
        {"month": "2026-10", "candidate_id": "C3", "stage_reached": "joined"},
        {"month": "2026-11", "candidate_id": "C4", "stage_reached": "joined"},
    ]
    result = calculate_recruitment_funnel(events, ["2026-10"])
    counts = [result[f"funnel_{stage}"]["2026-10"] for stage in (
        "received", "shortlisted", "interviewed", "offered", "joined"
    )]
    assert counts == sorted(counts, reverse=True)
    assert counts == [3, 2, 2, 2, 1]


def test_unknown_stage_fails_loudly():
    with pytest.raises(ValueError, match="unsupported recruitment stage"):
        calculate_recruitment_funnel(
            [{"month": "2026-10", "stage_reached": "rejected"}], ["2026-10"]
        )
