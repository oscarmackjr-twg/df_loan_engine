import pytest
from datetime import datetime, timezone

from backend.models import PipelineRun, SalesTeam


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class TestAuthPipelineIntegration:
    @pytest.mark.asyncio
    async def test_admin_sees_all_runs(self, async_client, admin_token, multiple_runs):
        response = await async_client.get("/api/runs", headers=auth(admin_token))
        assert response.status_code == 200
        run_ids = {row["run_id"] for row in response.json()}
        assert len(run_ids) >= 10
        assert all(run.run_id in run_ids for run in multiple_runs)

    @pytest.mark.asyncio
    async def test_analyst_sees_all_runs(self, async_client, analyst_token, multiple_runs):
        response = await async_client.get("/api/runs", headers=auth(analyst_token))
        assert response.status_code == 200
        run_ids = {row["run_id"] for row in response.json()}
        assert len(run_ids) >= 10
        assert all(run.run_id in run_ids for run in multiple_runs)

    @pytest.mark.asyncio
    async def test_sales_team_user_sees_only_own_team_runs(
        self, async_client, sales_team_token, multiple_runs, sample_sales_team
    ):
        response = await async_client.get("/api/runs", headers=auth(sales_team_token))
        assert response.status_code == 200
        runs = response.json()
        assert runs
        assert all(run["sales_team_id"] == sample_sales_team.id for run in runs)

    @pytest.mark.asyncio
    async def test_sales_team_user_cannot_access_other_team_run(self, async_client, sales_team_token, test_db):
        other_team = SalesTeam(name="Other Team")
        test_db.add(other_team)
        await test_db.commit()
        await test_db.refresh(other_team)

        run = PipelineRun(
            run_id="other-team-run",
            status="completed",
            sales_team_id=other_team.id,
            total_loans=10,
            total_balance=1_000_000.0,
            exceptions_count=0,
            created_at=datetime.now(timezone.utc),
        )
        test_db.add(run)
        await test_db.commit()

        response = await async_client.get("/api/runs/other-team-run", headers=auth(sales_team_token))
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_admin_accesses_any_run_detail(self, async_client, admin_token, sample_run_completed):
        response = await async_client.get(
            f"/api/runs/{sample_run_completed.run_id}", headers=auth(admin_token)
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_summary_requires_auth(self, async_client, sample_run_completed):
        response = await async_client.get(f"/api/summary/{sample_run_completed.run_id}")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_exceptions_scope_for_sales_team_user(self, async_client, sales_team_token, populated_run):
        response = await async_client.get(
            "/api/exceptions",
            params={"run_id": populated_run["run"].run_id},
            headers=auth(sales_team_token),
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_sales_team_user_forbidden_on_other_run_summary(self, async_client, sales_team_token, test_db):
        other_team = SalesTeam(name="Summary Other Team")
        test_db.add(other_team)
        await test_db.commit()
        await test_db.refresh(other_team)
        run = PipelineRun(
            run_id="summary-other-run",
            status="completed",
            sales_team_id=other_team.id,
            total_loans=1,
            total_balance=100_000.0,
            exceptions_count=0,
            created_at=datetime.now(timezone.utc),
        )
        test_db.add(run)
        await test_db.commit()

        response = await async_client.get(
            f"/api/summary/{run.run_id}",
            headers=auth(sales_team_token),
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_non_admin_cannot_filter_runs_by_sales_team_id(self, async_client, analyst_token, sample_sales_team):
        response = await async_client.get(
            "/api/runs",
            params={"sales_team_id": sample_sales_team.id},
            headers=auth(analyst_token),
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_admin_can_filter_runs_by_sales_team_id(self, async_client, admin_token, multiple_runs, sample_sales_team):
        response = await async_client.get(
            "/api/runs",
            params={"sales_team_id": sample_sales_team.id},
            headers=auth(admin_token),
        )
        assert response.status_code == 200
        assert all(row["sales_team_id"] == sample_sales_team.id for row in response.json())
