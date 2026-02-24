# App Spec Template Kit

Use this folder to define new app requirements in a way Codex can build and validate consistently.

## Files

- `business-intake-template.md`
  - Business-user friendly worksheet for goals, users, workflows, and policies.
- `application-spec-template.json`
  - Machine-readable implementation spec for engineering generation and verification.
- `acceptance-test-template.md`
  - Test and quality criteria with measurable pass/fail conditions.
- `gold-standard-comparison-template.md`
  - Parity rubric for comparing generated apps to this repository (the current gold standard).

## Recommended workflow

1. Fill `business-intake-template.md` with stakeholders.
2. Convert it into `application-spec-template.json`.
3. Complete `acceptance-test-template.md` with concrete thresholds.
4. Generate the application from the spec.
5. Run comparison and validation using `gold-standard-comparison-template.md`.

## Gold standard

For this project, the gold standard baseline is:

- repository root: `C:\Users\omack\Intrepid\pythonFramework\loan-engine_v3`
- architecture style: FastAPI + React + PostgreSQL + Terraform + AWS ECS/RDS/S3/ALB
- delivery quality: endpoint coverage, role-based auth, migration safety, CI/testability, and deployment repeatability

