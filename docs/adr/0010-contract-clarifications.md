# ADR-0010: Clarify v1 contract boundaries and cost assumptions

- Status: Accepted
- Date: 2026-12-05
- Decider: Amit (project lead and sole active maintainer)

## Context

The Phase 1 contract review found four areas where the written requirements were ambiguous or inconsistent: the attrition endpoint's row count, the employee hierarchy depth boundary, month validation in the API contract, and the exact cardinality of attrition factors. The cost requirement also described a $0 bill as if it were guaranteed by Free Tier eligibility.

## Decisions proposed

1. **Top-10 means up to 10.** The endpoint returns at most ten active employees. It may return fewer when fewer than ten active employees have eligible scores. This aligns the functional requirement with the existing API schema and WFA-021 acceptance criteria.
2. **Hierarchy depth uses manager edges.** The root has depth 0. Each manager-to-report edge adds one. Depth 6 is valid; depth 7 is invalid.
3. **Month keys are calendar-valid.** API month strings must match YYYY-MM with month 01 through 12. A two-digit month alone is not sufficient validation.
4. **Attrition factors are exactly three.** Every risk row contains one performance, one leave and one tenure factor.
5. **$0 is a target, not a guarantee.** Free Tier eligibility, account plan, remaining credits, region, usage and current service pricing must be verified before provisioning. Budgets are alerts, not hard spending caps.
6. **V1 uses synthetic workforce data only.** Real employee data is blocked until a documented privacy/security review approves the purpose, data minimisation, access controls, auditability, retention/deletion and applicable legal requirements. Attrition scores remain human-review signals, not automated employment decisions.

## Consequences

- Requirements, data-model and OpenAPI documents use consistent definitions.
- WFA-005 tests must enforce the agreed depth boundary once this contract change is approved.
- API contract tests must reject invalid calendar months and missing/duplicate attrition factors.
- V1 fixtures and mocks remain synthetic; real HR data requires a separate privacy/security approval gate.
- AWS provisioning remains blocked until the separate account and cost-readiness gate has current evidence.

## Alternatives considered

- Keep the existing ambiguity and let implementation choose: rejected because producers, consumers and tests could disagree.
- Treat $0 as a guaranteed bill: rejected because Free Tier eligibility and usage limits are account- and time-dependent.

## Approval

- [x] Project lead approval — Amit (project lead), 2026-12-04
- [x] Data contract review — Amit (project lead and sole active maintainer), 2026-12-05
- [x] API contract review — Amit (project lead and sole active maintainer), 2026-12-05

The repository is proceeding in documented single-maintainer mode. No separate data/API workstream owners are assigned; contract ownership and approval therefore remain with the project lead. Independent review is welcome but is not represented as having occurred.
