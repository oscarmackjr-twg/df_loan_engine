# Gold Standard Comparison Template

Use this to compare a generated application against the current repository baseline.

## Baseline

- Gold standard repo: `C:\Users\omack\Intrepid\pythonFramework\loan-engine_v3`
- Comparison target repo: `<path>`
- Comparison date: `YYYY-MM-DD`
- Reviewer: `<name>`

## Scoring Model

Score each dimension from `0` to `5`.

- `0`: missing
- `1`: severely incomplete
- `2`: partial
- `3`: mostly complete
- `4`: complete with minor gaps
- `5`: equivalent or better than baseline

Weighted score formula:

`(sum(dimension_score * weight) / sum(5 * weight)) * 100`

## Dimensions

| Dimension | Weight | Score (0-5) | Evidence |
|---|---:|---:|---|
| Backend architecture parity (FastAPI modules, layering, async DB) | 15 |  |  |
| Data model parity (entities, keys, constraints, migrations) | 15 |  |  |
| Auth and authorization parity (JWT, roles, route guards) | 15 |  |  |
| API surface parity (coverage, contract quality, errors) | 15 |  |  |
| Frontend parity (route coverage, auth flow, data UX) | 10 |  |  |
| Storage and file security parity | 5 |  |  |
| Test suite rigor parity (unit, integration, security, concurrency) | 15 |  |  |
| Infrastructure parity (Terraform + AWS operational shape) | 5 |  |  |
| Deployment and operability parity (scripts, health, logs) | 5 |  |  |

## Required Evidence Artifacts

- Endpoint inventory and OpenAPI diff summary.
- DB schema/migration comparison summary.
- Test result summary (`passed`, `failed`, `skipped`, total count).
- Smoke test results for core workflows.
- Deployment run summary (build, push, rollout, health status).
- Security validation summary (authz, traversal, secret leakage checks).

## Minimum Release Threshold

- Minimum weighted parity score: `85%`
- No critical security failures.
- No migration failures.
- No failed critical-path smoke tests.

## Gap Register

| Gap ID | Dimension | Severity | Description | Remediation |
|---|---|---|---|---|
| G-01 |  |  |  |  |

## Final Assessment

- Weighted parity score:
- Meets threshold: yes/no
- Go/No-Go:
- Notes:

