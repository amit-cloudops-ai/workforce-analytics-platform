"""Cohort-based recruitment funnel metrics."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

STAGES = ("received", "shortlisted", "interviewed", "offered", "joined")
_STAGE_RANK = {stage: index for index, stage in enumerate(STAGES)}


def calculate_recruitment_funnel(
    recruitment_events: Iterable[dict[str, Any]],
    months: Iterable[str],
) -> dict[str, dict[str, int]]:
    """Count each monthly application cohort reaching at least each stage."""
    events_by_month: dict[str, list[dict[str, Any]]] = {}
    for event in recruitment_events:
        stage = event["stage_reached"]
        if stage not in _STAGE_RANK:
            raise ValueError(f"unsupported recruitment stage: {stage}")
        events_by_month.setdefault(event["month"], []).append(event)

    result = {f"funnel_{stage}": {} for stage in STAGES}
    for month in months:
        cohort = events_by_month.get(month, [])
        for stage in STAGES:
            threshold = _STAGE_RANK[stage]
            result[f"funnel_{stage}"][month] = sum(
                _STAGE_RANK[event["stage_reached"]] >= threshold
                for event in cohort
            )
    return result
