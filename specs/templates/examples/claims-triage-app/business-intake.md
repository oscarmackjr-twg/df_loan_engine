# Business Intake: Claims Triage App

## 1. Business Context

- Product name: Claims Triage App
- Business owner: Director of Claims Operations
- Primary outcome: Reduce claim intake-to-decision time from 2 days to under 2 hours for standard claims
- Success date: 2026-06-30
- Budget and constraints: Use existing AWS account, no paid third-party workflow engines

## 2. User Roles

| Role | Goal | Allowed Actions | Forbidden Actions |
|---|---|---|---|
| admin | Configure users/policies and oversee operations | Full access, user management, all claim records | None |
| adjuster | Triage and disposition assigned claims | Create/update triage runs, review exceptions, upload supporting docs | Cannot manage users/system config |
| supervisor | Review team outcomes and approve escalations | View all team claims, override dispositions, export reports | Cannot modify system auth settings |

## 3. Core Workflows

| Workflow Name | Trigger | Steps | Expected Output | SLA |
|---|---|---|---|---|
| Daily claim import | CSV upload from carrier portal | Upload file -> validate -> triage rules -> scoring -> disposition | Claim-level decisions + exception report | < 30 min |
| Supervisor review | Claims flagged high risk | Filter high-risk claims -> inspect details -> approve/reject override | Approved/denied override with audit trail | < 2 hours |
| Monthly reporting | Month-end close | Run summary export by adjuster and claim type | CSV/XLSX KPI package | < 15 min |

## 4. Data Requirements

- Required entities: User, Team, TriageRun, ClaimException, ClaimFact
- Critical fields: claim_id, policy_id, loss_date, claimed_amount, fraud_score, disposition
- Data retention policy: 7 years
- Audit requirements: All status transitions and overrides logged with user and timestamp
- Privacy/compliance constraints: PII masked in UI for non-admin roles, no secrets in logs

## 5. UI Expectations

- Key pages/screens: Login, Dashboard, Run Detail, Exceptions, Claims, Teams, Users
- Required tables/charts: Throughput by day, exception severity mix, approval rates
- Required filters/search: date range, status, claim type, adjuster, severity
- Export/report formats: CSV and XLSX
- Accessibility expectations: WCAG 2.1 AA baseline for keyboard and contrast

## 6. Integrations

- External systems: Carrier file drop (CSV), optional S3 import bucket
- Required APIs/files: REST API and CSV/XLSX file ingest/export
- Authentication method: App-local JWT auth
- Failure behavior: Failed imports are quarantined with error report and no partial commit

## 7. Security and Access Rules

- Authentication model: JWT bearer tokens
- Authorization model: role-based + team scope for supervisors
- Session/token expectations: 8 hour token validity
- Rate limiting expectations: login 10/min per IP, API 120/min per token
- Logging and incident response expectations: request IDs, structured logs, security-relevant events

## 8. Deployment Requirements

- Environment(s): dev, test, staging, prod
- Cloud provider/account model: AWS single account, environment isolation by naming
- Infrastructure constraints: ECS Fargate + RDS PostgreSQL + S3 + ALB + ECR
- Backup/disaster recovery: daily automated DB backups, 7-day retention
- Observability requirements: CloudWatch logs and health probes

## 9. Acceptance Criteria (Business)

| Criterion | Metric | Target | Evidence |
|---|---|---|---|
| Intake speed | Median run completion time | < 20 minutes | Run telemetry export |
| Decision quality | Claims needing manual correction | < 5% | Supervisor audit sample |
| Reliability | Successful scheduled imports | > 99% | Ops dashboard |

## 10. Out of Scope

- Real-time insurer API integrations (batch only for v1)
- ML model training in app
- Mobile-native client

