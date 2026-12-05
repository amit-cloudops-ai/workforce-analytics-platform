# Aggregator golden outputs

The golden suite pins the complete, canonically ordered analytics and attrition-risk outputs for seed 42 at `as_of=2026-11-27`. Each committed JSON file records the row count, seed checksum and SHA-256 of every output row (all fields, including metric values, risk factors and timestamps). This compact fingerprint detects a change to any row or field without maintaining hundreds of lines of duplicated fixture JSON.

Run the regression checks:

```bash
pytest -q tests/golden/test_aggregator_golden.py
```

Regenerate only after an intentional, reviewed change to the data or scoring contract:

```bash
python tests/golden/test_aggregator_golden.py --regenerate
git diff -- tests/golden/expected_analytics.json tests/golden/expected_risk.json
```

The generator uses moto and deterministic synthetic data only. It does not create AWS sessions or resources. Review the metric/risk implementation and the complete output diff before accepting new fingerprints. Formula changes still require an ADR and approval under `docs/04-scoring.md`.
