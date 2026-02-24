# Codex Build Prompt Template

Use this prompt after filling `business-intake-template.md` and `application-spec-template.json`.

## Prompt

You are implementing a production-grade full-stack application from the provided specification.

### Inputs

- Business intake: `<path>/business-intake.md`
- Technical spec JSON: `<path>/application-spec.json`
- Acceptance template: `<path>/acceptance-tests.md`
- Gold standard baseline repo: `C:\Users\omack\Intrepid\pythonFramework\loan-engine_v3`

### Required stack

- Backend: Python + FastAPI + SQLAlchemy + Alembic
- Frontend: React + Vite
- Database: PostgreSQL
- Infra: Terraform on AWS (ECS, RDS, S3, ALB, ECR)

### Requirements

1. Implement all required features from the spec.
2. Enforce role-based auth exactly as defined.
3. Provide API contracts and error handling consistency.
4. Implement data model + migrations with reproducible bootstrap.
5. Include deployment scripts and environment config.
6. Add automated tests with measurable coverage and acceptance checks.

### Validation obligations

Before finalizing:

1. Run tests and lint checks.
2. Run smoke checks for core endpoints.
3. Produce an acceptance report with pass/fail status.
4. Produce a gold-standard parity score using the comparison template.
5. If parity score < threshold or critical checks fail, iterate until fixed.

### Deliverables

- Source code
- Migration files
- Test suite
- Deployment/IaC files
- `acceptance-report.json`
- `gold-standard-comparison-report.md`
- Summary of risks and remaining gaps

