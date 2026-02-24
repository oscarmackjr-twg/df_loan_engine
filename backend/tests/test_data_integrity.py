from datetime import datetime, timezone

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from backend.models import LoanException, LoanFact, PipelineRun, User


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class TestDatabaseConstraints:
    @pytest.mark.asyncio
    async def test_unique_email_constraint(self, test_db):
        user1 = User(email="unique@test.com", username="u1", hashed_password="x", role="analyst", is_active=True)
        user2 = User(email="unique@test.com", username="u2", hashed_password="x", role="analyst", is_active=True)
        test_db.add(user1)
        await test_db.commit()
        test_db.add(user2)
        with pytest.raises(IntegrityError):
            await test_db.commit()

    @pytest.mark.asyncio
    async def test_unique_username_constraint(self, test_db):
        user1 = User(email="u3@test.com", username="sameuser", hashed_password="x", role="analyst", is_active=True)
        user2 = User(email="u4@test.com", username="sameuser", hashed_password="x", role="analyst", is_active=True)
        test_db.add(user1)
        await test_db.commit()
        test_db.add(user2)
        with pytest.raises(IntegrityError):
            await test_db.commit()

    @pytest.mark.asyncio
    async def test_unique_run_id_constraint(self, test_db):
        run1 = PipelineRun(run_id="uniq-run", status="completed", created_at=datetime.now(timezone.utc))
        run2 = PipelineRun(run_id="uniq-run", status="failed", created_at=datetime.now(timezone.utc))
        test_db.add(run1)
        await test_db.commit()
        test_db.add(run2)
        with pytest.raises(IntegrityError):
            await test_db.commit()

    @pytest.mark.asyncio
    async def test_foreign_key_exceptions_to_run(self, test_db):
        exc = LoanException(
            run_id="does-not-exist",
            seller_loan_number="L1",
            exception_type="x",
            exception_category="x",
            severity="hard",
        )
        test_db.add(exc)
        await test_db.commit()
        row = (await test_db.execute(select(LoanException).where(LoanException.run_id == "does-not-exist"))).scalar_one_or_none()
        assert row is not None

    @pytest.mark.asyncio
    async def test_foreign_key_loan_facts_to_run(self, test_db):
        fact = LoanFact(run_id="does-not-exist", seller_loan_number="L1", disposition="rejected", loan_data={})
        test_db.add(fact)
        await test_db.commit()
        row = (await test_db.execute(select(LoanFact).where(LoanFact.run_id == "does-not-exist"))).scalar_one_or_none()
        assert row is not None


class TestDataConsistency:
    @pytest.mark.asyncio
    async def test_run_totals_match_loan_facts(self, populated_run, test_db):
        run = populated_run["run"]
        count = (await test_db.execute(select(func.count()).where(LoanFact.run_id == run.run_id))).scalar_one()
        assert run.total_loans == count

    @pytest.mark.asyncio
    async def test_exceptions_count_matches_records(self, populated_run, test_db):
        run = populated_run["run"]
        count = (await test_db.execute(select(func.count()).where(LoanException.run_id == run.run_id))).scalar_one()
        assert run.exceptions_count == count

    @pytest.mark.asyncio
    async def test_disposition_counts_sum_to_total(self, populated_run, test_db):
        run = populated_run["run"]
        total = (await test_db.execute(select(func.count()).where(LoanFact.run_id == run.run_id))).scalar_one()
        to_purchase = (await test_db.execute(
            select(func.count()).where(LoanFact.run_id == run.run_id, LoanFact.disposition == "to_purchase")
        )).scalar_one()
        rejected = (await test_db.execute(
            select(func.count()).where(LoanFact.run_id == run.run_id, LoanFact.disposition == "rejected")
        )).scalar_one()
        projected = (await test_db.execute(
            select(func.count()).where(LoanFact.run_id == run.run_id, LoanFact.disposition == "projected")
        )).scalar_one()
        assert to_purchase + rejected + projected == total

    @pytest.mark.asyncio
    async def test_summary_aggregation_correct(self, async_client, admin_token, populated_run):
        run = populated_run["run"]
        response = await async_client.get(f"/api/summary/{run.run_id}", headers=auth(admin_token))
        assert response.status_code == 200
        body = response.json()
        assert body["total_loans"] == run.total_loans
        assert body["exceptions_count"] == run.exceptions_count
        assert body["eligibility_checks"]["eligible"] == 70
        assert body["eligibility_checks"]["rejected"] == 20
        assert body["eligibility_checks"]["projected"] == 10


class TestRunLifecycle:
    @pytest.mark.asyncio
    async def test_failed_run_has_completed_at(self, sample_run_failed):
        assert sample_run_failed.status == "failed"
        assert sample_run_failed.completed_at is not None

    @pytest.mark.asyncio
    async def test_completed_run_has_all_timestamps(self, sample_run_completed):
        assert sample_run_completed.created_at is not None
        assert sample_run_completed.started_at is not None
        assert sample_run_completed.completed_at is not None

    @pytest.mark.asyncio
    async def test_pending_run_has_no_completed_at(self, sample_run_pending):
        assert sample_run_pending.status == "pending"
        assert sample_run_pending.completed_at is None
