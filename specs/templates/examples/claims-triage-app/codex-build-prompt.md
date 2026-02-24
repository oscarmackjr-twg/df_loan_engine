# Codex Build Prompt: Claims Triage App

Build a production-grade full-stack Claims Triage App from the provided specs.

## Inputs

- Business intake: `specs/templates/examples/claims-triage-app/business-intake.md`
- Technical spec: `specs/templates/examples/claims-triage-app/application-spec.json`
- Acceptance criteria: `specs/templates/examples/claims-triage-app/acceptance-tests.md`
- Gold-standard rubric: `specs/templates/examples/claims-triage-app/gold-standard-comparison.md`
- Baseline repository for parity: `C:\Users\omack\Intrepid\pythonFramework\loan-engine_v3`

## Required stack

- Backend: Python + FastAPI + SQLAlchemy + Alembic
- Frontend: React + Vite
- Database: PostgreSQL
- Infra: Terraform on AWS (ECS, RDS, S3, ALB, ECR)

## Build requirements

1. Implement all required entities, APIs, role rules, and workflows from the spec.
2. Include startup bootstrap for migrations and admin user.
3. Include deployment scripts and env handling for staging/prod.
4. Ensure frontend is connected to backend auth and data routes.
5. Add comprehensive tests (unit + integration + security + smoke).

## Validation obligations

Before final handoff:

1. Run all quality gates defined in acceptance criteria.
2. Generate an acceptance report with pass/fail per criterion.
3. Score parity against gold standard with weighted score.
4. If parity score < 85% or any critical check fails, fix and rerun.

## Deliverables

- Source code + migrations + tests + IaC
- `acceptance-report.json`
- `gold-standard-comparison-report.md`
- deployment verification summary (health + login + core workflow smoke)

