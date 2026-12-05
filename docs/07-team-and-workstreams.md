# 07. Work areas and ownership

The repository is delivered in **single-maintainer mode**. Amit (@amit-cloudops-ai) is the sole active maintainer, project lead and integration owner. External contributors and independent reviewers are welcome, but no workstream claim, collaborator permission or staffing assignment is required for progress.

The three workstreams below are logical areas for planning and issue scoping—not three required people. CODEOWNERS remains assigned to the project lead until ownership is explicitly changed in a future governance decision.

| Work area | Current owner | Paths |
|---|---|---|
| **A. Platform & Reliability** | Amit (@amit-cloudops-ai) | `infra/`, `.github/`, `scripts/`, platform runbooks |
| **B. Data & Aggregation** | Amit (@amit-cloudops-ai) | `data/`, `services/aggregator/`, `tests/golden/`, scoring tests |
| **C. API & Frontend** | Amit (@amit-cloudops-ai) | `services/shared/`, `services/api_*/`, `frontend/`, `tests/contract/` |

## A. Platform & Reliability

**Scope:** Terraform modules, GitHub Actions CI/CD, OIDC policy design, Cognito, API Gateway, CloudFront/S3, alarms, cost controls, runbooks and release operations.

**Relevant work items:** WFA-001..004, WFA-008, WFA-017, WFA-018, WFA-023, WFA-025, WFA-032, WFA-034..038.

## B. Data & Aggregation

**Scope:** Data-model validation, deterministic synthetic seed generation, headcount/leave/funnel aggregation, attrition-risk heuristic and golden tests.

**Relevant work items:** WFA-005, WFA-009..016.

## C. API & Frontend

**Scope:** Shared Lambda library, API handlers, endpoint contract tests, PKCE login, charts, sortable attrition table, D3 org chart and system-health widget.

**Relevant work items:** WFA-006, WFA-007, WFA-019..022, WFA-024, WFA-026..031.

## Shared work

WFA-033 (accessibility/responsive pass), WFA-039 (final diagram and README) and WFA-040 (demo script) affect multiple areas. The project lead coordinates integration and acceptance.

## Working agreements

1. Read `AGENTS.md` and the relevant issue acceptance criteria before changing files.
2. One issue = one branch = one PR. Respect the issue's allowed paths.
3. Run `make verify` before and after changes. PR titles use `WFA-<id>: summary`.
4. Do not push directly to `main`.
5. Contract changes require an ADR, producer/consumer review, regression tests and project-lead approval.
6. Independent review is encouraged where available; external reviewer availability is not a staffing dependency for local implementation.
7. Never create AWS resources before the Phase 7 release-readiness gate.

## Integration contracts

| From → To | Artifact | Source of truth |
|---|---|---|
| Platform → Data | DynamoDB table names, keys and capacity | Terraform module interfaces and `docs/03-data-model.md` |
| Data → API/UI | Metric names and computed data | `docs/03-data-model.md` |
| Platform → API/UI | API URL, Cognito IDs and CloudFront domain | Terraform outputs contract in `docs/02-architecture.md` |
| API → Platform | Lambda zip layout and handler entrypoint | `scripts/package.sh` and `docs/02-architecture.md` |
| All | Request/response schemas | `docs/openapi.yaml` |
