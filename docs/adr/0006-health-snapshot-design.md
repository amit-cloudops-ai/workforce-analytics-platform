# ADR-0006: System health widget reads stored non-overlapping snapshots, not CloudWatch per request

- Status: Accepted
- Date: 2026-11-27
- Deciders: Amit, Sushmitha M, GopiKrishna

## Context
The dashboard must show API Gateway request counts and Lambda errors. `GetMetricData` is billed per metric requested and could exceed free tier if called per page view.

## Decision
A `health_snapshot` Lambda runs every 15 minutes and makes one batched CloudWatch `GetMetricData` request for the previous, UTC-aligned 15-minute interval. It writes four `sys_*` rows to the analytics table (API requests, API 5xx, Lambda errors and Lambda invocations), keyed by the interval-end minute and with a seven-day TTL.

The `/system/health` API reads the stored points from the last 60 minutes and sums the four non-overlapping 15-minute buckets. Dashboard requests never call CloudWatch directly.

## Alternatives considered
- Call CloudWatch from the API on each request: cost and latency risk.
- Store a rolling 60-minute total every 15 minutes: overlapping windows would be double-counted when the API aggregates the last 60 minutes.
- Embed a CloudWatch dashboard: needs sharing config and public exposure.

## Consequences
Health data is at most ~15 minutes stale (acceptable, NFR-4). Each scheduled run uses one batched metric query request and writes four rows. A delayed schedule may leave a missing interval rather than double-counting an overlapping window.
