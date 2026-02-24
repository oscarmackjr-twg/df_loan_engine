from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from backend.auth.security import create_access_token, hash_password
from backend.models import LoanException, LoanFact, PipelineRun, SalesTeam, User


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def sample_run(test_db):
    existing = (
        await test_db.execute(select(PipelineRun).where(PipelineRun.run_id == "test-run-001"))
    ).scalar_one_or_none()
    if existing:
        return existing
    run = PipelineRun(
        run_id="test-run-001",
        status="completed",
        total_loans=100,
        total_balance=15_000_000.0,
        exceptions_count=12,
        run_weekday=3,
        run_weekday_name="Thursday",
        pdate="2026-02-20",
        last_phase="archive",
        output_dir="outputs/test-run-001",
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
    )
    test_db.add(run)
    await test_db.commit()
    await test_db.refresh(run)
    return run


@pytest.fixture
async def sample_exceptions(test_db, sample_run) -> list[LoanException]:
    existing = (
        await test_db.execute(select(LoanException).where(LoanException.run_id == sample_run.run_id))
    ).scalars().all()
    if existing:
        return existing
    exceptions = [
        LoanException(
            run_id=sample_run.run_id,
            seller_loan_number=f"LOAN-{i:04d}",
            exception_type="ltv_ratio" if i % 2 == 0 else "credit_score",
            exception_category="credit",
            severity="hard" if i % 3 == 0 else "soft",
            message=f"Test exception {i}",
            rejection_criteria="notebook.ltv_exceeds_maximum"
            if i % 2 == 0
            else "notebook.credit_score_below_minimum",
            created_at=datetime.now(timezone.utc),
        )
        for i in range(12)
    ]
    test_db.add_all(exceptions)
    await test_db.commit()
    return exceptions


@pytest.fixture
async def sample_loan_facts(test_db, sample_run) -> list[LoanFact]:
    existing = (
        await test_db.execute(select(LoanFact).where(LoanFact.run_id == sample_run.run_id))
    ).scalars().all()
    if existing:
        return existing
    facts = []
    dispositions = ["to_purchase"] * 70 + ["rejected"] * 20 + ["projected"] * 10
    for i, disp in enumerate(dispositions):
        fact = LoanFact(
            run_id=sample_run.run_id,
            seller_loan_number=f"LOAN-{i:04d}",
            disposition=disp,
            loan_data={
                "seller_loan_number": f"LOAN-{i:04d}",
                "loan_amount": 150_000 + (i * 1000),
                "note_rate": 6.5 + (i * 0.01),
                "ltv_ratio": 80.0,
                "credit_score": 720,
            },
            created_at=datetime.now(timezone.utc),
        )
        facts.append(fact)
    test_db.add_all(facts)
    await test_db.commit()
    return facts


@pytest.fixture
async def sales_team_run(test_db) -> tuple[SalesTeam, PipelineRun]:
    team = (await test_db.execute(select(SalesTeam).where(SalesTeam.name == "Test Sales Team"))).scalar_one_or_none()
    if team is None:
        team = SalesTeam(name="Test Sales Team")
        test_db.add(team)
        await test_db.commit()
        await test_db.refresh(team)
    run = (
        await test_db.execute(select(PipelineRun).where(PipelineRun.run_id == "team-run-001"))
    ).scalar_one_or_none()
    if run:
        return team, run
    run = PipelineRun(
        run_id="team-run-001",
        status="completed",
        sales_team_id=team.id,
        total_loans=50,
        total_balance=7_500_000.0,
        exceptions_count=3,
        created_at=datetime.now(timezone.utc),
    )
    test_db.add(run)
    await test_db.commit()
    await test_db.refresh(run)
    return team, run


class TestListRuns:
    @pytest.mark.asyncio
    async def test_list_runs(self, async_client, admin_token, sample_run):
        response = await async_client.get("/api/runs", headers=auth_header(admin_token))
        assert response.status_code == 200
        runs = response.json()
        assert isinstance(runs, list)
        assert len(runs) >= 1
        assert any(r["run_id"] == "test-run-001" for r in runs)

    @pytest.mark.asyncio
    async def test_list_runs_unauthenticated(self, async_client):
        response = await async_client.get("/api/runs")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_list_runs_filter_status(self, async_client, admin_token, sample_run):
        response = await async_client.get(
            "/api/runs",
            params={"status": "completed"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert all(r["status"] == "completed" for r in response.json())

    @pytest.mark.asyncio
    async def test_list_runs_filter_weekday(self, async_client, admin_token, sample_run):
        response = await async_client.get(
            "/api/runs",
            params={"run_weekday": 3},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert all(r["run_weekday"] == 3 for r in response.json())

    @pytest.mark.asyncio
    async def test_list_runs_pagination(self, async_client, admin_token, sample_run):
        response = await async_client.get(
            "/api/runs",
            params={"skip": 0, "limit": 1},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert len(response.json()) <= 1

    @pytest.mark.asyncio
    async def test_list_runs_ordered_by_created_desc(self, async_client, admin_token, sample_run):
        response = await async_client.get("/api/runs", headers=auth_header(admin_token))
        runs = response.json()
        if len(runs) > 1:
            dates = [r["created_at"] for r in runs]
            assert dates == sorted(dates, reverse=True)


class TestGetRun:
    @pytest.mark.asyncio
    async def test_get_run(self, async_client, admin_token, sample_run):
        response = await async_client.get(
            f"/api/runs/{sample_run.run_id}", headers=auth_header(admin_token)
        )
        assert response.status_code == 200
        body = response.json()
        assert body["run_id"] == "test-run-001"
        assert body["status"] == "completed"
        assert body["total_loans"] == 100

    @pytest.mark.asyncio
    async def test_get_run_not_found(self, async_client, admin_token):
        response = await async_client.get(
            "/api/runs/nonexistent-run", headers=auth_header(admin_token)
        )
        assert response.status_code == 404


class TestRunSummary:
    @pytest.mark.asyncio
    async def test_get_summary(
        self,
        async_client,
        admin_token,
        sample_run,
        sample_exceptions,
        sample_loan_facts,
    ):
        response = await async_client.get(
            f"/api/summary/{sample_run.run_id}", headers=auth_header(admin_token)
        )
        assert response.status_code == 200
        body = response.json()
        assert body["run_id"] == "test-run-001"
        assert body["total_loans"] == 100
        assert body["total_balance"] == 15_000_000.0
        assert body["exceptions_count"] == 12
        assert isinstance(body["eligibility_checks"], dict)

    @pytest.mark.asyncio
    async def test_get_summary_not_found(self, async_client, admin_token):
        response = await async_client.get(
            "/api/summary/nonexistent", headers=auth_header(admin_token)
        )
        assert response.status_code == 404


class TestExceptions:
    @pytest.mark.asyncio
    async def test_list_exceptions(
        self, async_client, admin_token, sample_run, sample_exceptions
    ):
        response = await async_client.get(
            "/api/exceptions",
            params={"run_id": sample_run.run_id},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        exceptions = response.json()
        assert len(exceptions) == 12

    @pytest.mark.asyncio
    async def test_filter_by_exception_type(
        self, async_client, admin_token, sample_run, sample_exceptions
    ):
        response = await async_client.get(
            "/api/exceptions",
            params={"run_id": sample_run.run_id, "exception_type": "ltv_ratio"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert all(e["exception_type"] == "ltv_ratio" for e in response.json())

    @pytest.mark.asyncio
    async def test_filter_by_severity(
        self, async_client, admin_token, sample_run, sample_exceptions
    ):
        response = await async_client.get(
            "/api/exceptions",
            params={"run_id": sample_run.run_id, "severity": "hard"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert all(e["severity"] == "hard" for e in response.json())

    @pytest.mark.asyncio
    async def test_filter_by_rejection_criteria(
        self, async_client, admin_token, sample_run, sample_exceptions
    ):
        response = await async_client.get(
            "/api/exceptions",
            params={"rejection_criteria": "notebook.ltv_exceeds_maximum"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert all(
            e["rejection_criteria"] == "notebook.ltv_exceeds_maximum"
            for e in response.json()
        )

    @pytest.mark.asyncio
    async def test_exceptions_pagination(
        self, async_client, admin_token, sample_run, sample_exceptions
    ):
        response = await async_client.get(
            "/api/exceptions",
            params={"run_id": sample_run.run_id, "skip": 0, "limit": 5},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert len(response.json()) == 5


class TestExceptionsExport:
    @pytest.mark.asyncio
    async def test_export_csv(
        self, async_client, admin_token, sample_run, sample_exceptions
    ):
        response = await async_client.get(
            "/api/exceptions/export",
            params={"run_id": sample_run.run_id, "format": "csv"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert "text/csv" in response.headers.get("content-type", "")

    @pytest.mark.asyncio
    async def test_export_xlsx(
        self, async_client, admin_token, sample_run, sample_exceptions
    ):
        response = await async_client.get(
            "/api/exceptions/export",
            params={"run_id": sample_run.run_id, "format": "xlsx"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        content_type = response.headers.get("content-type", "")
        assert "spreadsheet" in content_type or "octet-stream" in content_type


class TestLoans:
    @pytest.mark.asyncio
    async def test_get_loans(self, async_client, admin_token, sample_run, sample_loan_facts):
        response = await async_client.get(
            "/api/loans",
            params={"run_id": sample_run.run_id},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        loans = response.json()
        assert len(loans) == 100

    @pytest.mark.asyncio
    async def test_filter_by_disposition(
        self, async_client, admin_token, sample_run, sample_loan_facts
    ):
        response = await async_client.get(
            "/api/loans",
            params={"run_id": sample_run.run_id, "disposition": "to_purchase"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert len(response.json()) == 70

    @pytest.mark.asyncio
    async def test_loans_requires_run_id(self, async_client, admin_token):
        response = await async_client.get(
            "/api/loans", headers=auth_header(admin_token)
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_loans_pagination(
        self, async_client, admin_token, sample_run, sample_loan_facts
    ):
        response = await async_client.get(
            "/api/loans",
            params={"run_id": sample_run.run_id, "skip": 0, "limit": 10},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert len(response.json()) == 10


class TestSalesTeams:
    @pytest.mark.asyncio
    async def test_list_sales_teams(self, async_client, admin_token, test_db):
        team = SalesTeam(name="Validation Team")
        test_db.add(team)
        await test_db.commit()

        response = await async_client.get(
            "/api/sales-teams", headers=auth_header(admin_token)
        )
        assert response.status_code == 200
        teams = response.json()
        assert isinstance(teams, list)
        assert any(t["name"] == "Validation Team" for t in teams)


class TestConfig:
    @pytest.mark.asyncio
    async def test_get_config(self, async_client, admin_token):
        response = await async_client.get(
            "/api/config", headers=auth_header(admin_token)
        )
        assert response.status_code == 200
        body = response.json()
        assert "storage_type" in body
        assert "environment" in body


class TestSalesTeamScoping:
    @pytest.mark.asyncio
    async def test_sales_team_user_sees_only_own_runs(
        self, async_client, test_db, sales_team_run
    ):
        team, team_run = sales_team_run

        st_user = User(
            email="salesuser@test.com",
            username="salesuser",
            hashed_password=hash_password("salespass"),
            full_name="Sales User",
            role="sales_team",
            sales_team_id=team.id,
            is_active=True,
        )
        test_db.add(st_user)
        await test_db.commit()
        await test_db.refresh(st_user)

        token = create_access_token(data={"sub": st_user.username})

        response = await async_client.get(
            "/api/runs", headers=auth_header(token)
        )
        assert response.status_code == 200
        runs = response.json()
        for r in runs:
            assert r["sales_team_id"] == team.id
