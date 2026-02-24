# Gold Standard Comparison: Claims Triage App

## Baseline

- Gold standard repo: `C:\Users\omack\Intrepid\pythonFramework\loan-engine_v3`
- Comparison target repo: `<generated app path>`
- Comparison date: `<YYYY-MM-DD>`
- Reviewer: `<name>`

## Scoring Model

Use 0-5 scoring per dimension with weighted total:

`(sum(dimension_score * weight) / sum(5 * weight)) * 100`

## Dimension Scores

| Dimension | Weight | Score (0-5) | Evidence |
|---|---:|---:|---|
| Backend architecture parity | 15 |  |  |
| Data model and migrations parity | 15 |  |  |
| Auth/authz parity | 15 |  |  |
| API surface parity | 15 |  |  |
| Frontend parity | 10 |  |  |
| Storage/file security parity | 5 |  |  |
| Test rigor parity | 15 |  |  |
| Infrastructure parity | 5 |  |  |
| Deployment and observability parity | 5 |  |  |

## Required Evidence Artifacts

- OpenAPI endpoint inventory + diff summary.
- DB entity and migration diff summary.
- Test report (`passed/failed/skipped`, counts by category).
- Staging smoke test report.
- Deploy report (`build/push/rollout/health`).
- Security check report for role boundaries and path safety.

## Release Threshold

- Minimum weighted parity score: 85%
- No critical security defects
- No migration failure
- No critical smoke test failure

## Gap Register

| Gap ID | Dimension | Severity | Description | Remediation |
|---|---|---|---|---|
| G-01 |  |  |  |  |

## Final Assessment

- Weighted parity score: `<xx%>`
- Meets threshold: `<yes/no>`
- Go/No-Go: `<go/no-go>`
- Notes: `<notes>`

