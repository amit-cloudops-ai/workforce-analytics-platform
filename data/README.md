# data/ (Workstream B)

The seed generator creates deterministic **synthetic** workforce data using seed
42 and reference date `2026-11-27`. It produces 80 active employees in the
department distribution defined by `docs/03-data-model.md`, 14 terminated
employees, leave records that never cross a calendar month, and 25 recruitment
candidates for each of the 12 months in the seed window.

## Local generation

```bash
python data/seed.py --dry-run
python data/seed.py --as-of 2026-11-27 --dry-run
```

The CLI prints record counts, the active department distribution and a SHA-256
dataset checksum. It **does not connect to AWS**, create a boto3 session, read
AWS credentials or write to any remote service. The reference date and random
seed are fixed by default so repeated runs produce the same checksum.

## DynamoDB serialization tests

`generate_dataset()` and `dataset_checksum()` are pure local functions.
`write_dataset()` accepts already-created DynamoDB table objects and performs
idempotent batch puts. Automated tests supply moto-backed tables; the seed
module itself never creates a client or chooses an endpoint. Do not pass live
AWS table handles to this helper during the GitHub-first phases.

```bash
pytest -q tests/unit/test_seed.py
make verify
```

The five table schemas and cross-record fixtures are maintained under
`data/schemas/` and `data/fixtures/` by WFA-005. This seed generator is
tracked by WFA-009; its validation and moto coverage are tracked by WFA-010.
