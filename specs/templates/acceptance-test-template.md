# Acceptance and Validation Template

## 1. Scope Under Test

- Spec version:
- Build commit/ref:
- Environment under test:
- Test date:

## 2. Functional Acceptance Criteria

| ID | Requirement | Test Method | Expected Result | Pass/Fail |
|---|---|---|---|---|
| F-01 | Auth login | API test | Valid credentials return token and user profile |  |
| F-02 | Role authorization | API test | Unauthorized role gets 403/404 per policy |  |
| F-03 | Core workflow run | API + DB | Workflow completes and outputs expected artifacts |  |

## 3. API Contract Validation

- OpenAPI spec generated: yes/no
- Endpoint count target:
- Required endpoints list:
- Required status codes per endpoint:
- Required response schema assertions:

## 4. Data and Migration Validation

| ID | Check | Expected Result | Pass/Fail |
|---|---|---|---|
| D-01 | Migrations apply from empty DB | Success, no manual edits |  |
| D-02 | Seed/admin setup | Required bootstrap users exist |  |
| D-03 | Data constraints | Unique and FK constraints enforced |  |

## 5. Security Validation

| ID | Check | Expected Result | Pass/Fail |
|---|---|---|---|
| S-01 | Unauthenticated protected route | 401 |  |
| S-02 | Path traversal attempts | blocked/rejected |  |
| S-03 | Input validation abuse cases | 4xx + no server error leak |  |
| S-04 | Sensitive field leakage | none in API responses/logs |  |

## 6. Frontend Validation

| ID | Check | Expected Result | Pass/Fail |
|---|---|---|---|
| U-01 | App loads and routes resolve | 200 and usable UI |  |
| U-02 | Login flow | token stored and auth state updated |  |
| U-03 | API integration | expected calls reach backend with correct auth |  |

## 7. Non-Functional Criteria

| ID | Metric | Target | Evidence |
|---|---|---|---|
| N-01 | API p95 latency | <= target ms |  |
| N-02 | Error rate | <= target % |  |
| N-03 | Startup readiness | <= target sec |  |
| N-04 | Recovery behavior | service self-heals after task restart |  |

## 8. Quality Gates (Must Pass)

- `pytest` full suite passes.
- Linting passes (`ruff check` and frontend lint if configured).
- Health checks pass (`/health`, `/health/ready`).
- Smoke tests pass for critical endpoints.
- Deployment scripts complete without manual patching.

## 9. Suggested Command Set

```bash
pytest backend/tests/ -v --tb=short
ruff check backend/
npm run build
terraform -chdir=terraform plan -input=false
```

## 10. Final Release Decision

- Ready for release: yes/no
- Blocking issues:
- Accepted risks:
- Sign-off:

