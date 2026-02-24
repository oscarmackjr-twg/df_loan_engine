# Acceptance and Validation: Claims Triage App

## 1. Scope Under Test

- Spec version: 1.0.0
- Build commit/ref: `<to be filled at run time>`
- Environment under test: staging
- Test date: `<YYYY-MM-DD>`

## 2. Functional Acceptance Criteria

| ID | Requirement | Test Method | Expected Result | Pass/Fail |
|---|---|---|---|---|
| F-01 | Admin login | API test | `POST /api/auth/login` returns token + admin profile |  |
| F-02 | Adjuster run creation | API test | Adjuster can create triage run |  |
| F-03 | Supervisor override | API + DB | Supervisor override persists with audit metadata |  |
| F-04 | Team scoping | API test | Supervisor cannot view other-team restricted data |  |

## 3. API Contract Validation

- OpenAPI spec generated: required
- Endpoint count target: >= 26
- Required endpoint families: auth, runs, pipeline, files, exceptions, claims, health
- Required status code behavior:
  - unauthenticated protected route => 401
  - unauthorized role action => 403 or 404 (as defined by policy)

## 4. Data and Migration Validation

| ID | Check | Expected Result | Pass/Fail |
|---|---|---|---|
| D-01 | Fresh DB migration | `alembic upgrade head` succeeds |  |
| D-02 | Bootstrap admin | `admin` user exists and can log in |  |
| D-03 | Constraints | unique claim IDs per run + FK integrity enforced |  |

## 5. Security Validation

| ID | Check | Expected Result | Pass/Fail |
|---|---|---|---|
| S-01 | No-auth request to `/api/runs` | 401 |  |
| S-02 | Path traversal in files API | blocked with 4xx |  |
| S-03 | SQL/XSS payloads | rejected/sanitized with no 500 |  |
| S-04 | Sensitive leakage | no password hashes or secrets in responses |  |

## 6. Frontend Validation

| ID | Check | Expected Result | Pass/Fail |
|---|---|---|---|
| U-01 | SPA shell load | `/` serves app and static assets |  |
| U-02 | Login flow | token stored and protected routes accessible |  |
| U-03 | Backend wiring | frontend API calls hit backend and return expected statuses |  |

## 7. Non-Functional Criteria

| ID | Metric | Target | Evidence |
|---|---|---|---|
| N-01 | `POST /api/pipeline/run` p95 | <= 5s for 1k-row claim file |  |
| N-02 | API error rate | < 1% over smoke run |  |
| N-03 | Startup readiness | healthy within 120s after deploy |  |
| N-04 | Recovery | service recovers after task restart |  |

## 8. Quality Gates (Must Pass)

- `pytest backend/tests/ -v --tb=short` passes.
- `ruff check backend/` passes.
- `npm run build` passes.
- `terraform -chdir=terraform plan -input=false` is clean against intended env.
- Smoke tests pass for:
  - `/`
  - `/health`
  - `/health/ready`
  - `/api/auth/login`
  - `/api/runs` (401 without token, 200 with valid token)

## 9. Suggested Command Set

```bash
pytest backend/tests/ -v --tb=short
ruff check backend/
npm run build
terraform -chdir=terraform plan -input=false
```

## 10. Final Release Decision

- Ready for release: `<yes/no>`
- Blocking issues: `<list>`
- Accepted risks: `<list>`
- Sign-off: `<name/date>`

