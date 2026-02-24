from io import BytesIO

import pytest

from backend.pipeline.eligibility import run_eligibility_checks


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class TestEmptyData:
    @pytest.mark.asyncio
    async def test_list_runs_when_none_exist(self, async_client, admin_token):
        response = await async_client.get("/api/runs", headers=auth(admin_token))
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_list_exceptions_when_none_exist(self, async_client, admin_token):
        response = await async_client.get("/api/exceptions", headers=auth(admin_token))
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_list_loans_for_empty_run(self, async_client, admin_token, sample_run_pending):
        response = await async_client.get(
            "/api/loans", params={"run_id": sample_run_pending.run_id}, headers=auth(admin_token)
        )
        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.asyncio
    async def test_list_files_empty_directory(self, async_client, admin_token, override_storage):
        response = await async_client.get(
            "/api/files/list", params={"path": "", "area": "inputs"}, headers=auth(admin_token)
        )
        assert response.status_code == 200
        assert response.json()["count"] == 0


class TestBoundaryValues:
    @pytest.mark.asyncio
    async def test_pagination_skip_beyond_results(self, async_client, admin_token, multiple_runs):
        response = await async_client.get("/api/runs", params={"skip": 999}, headers=auth(admin_token))
        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.asyncio
    async def test_pagination_limit_one(self, async_client, admin_token, multiple_runs):
        response = await async_client.get("/api/runs", params={"limit": 1}, headers=auth(admin_token))
        assert response.status_code == 200
        assert len(response.json()) == 1

    @pytest.mark.parametrize(
        ("loan_amount", "expected_pass"),
        [(50_000, True), (49_999, False), (5_000_000, True), (5_000_001, False)],
    )
    def test_loan_amount_boundaries(self, loan_amount, expected_pass):
        loan = {
            "seller_loan_number": "B1",
            "loan_amount": loan_amount,
            "ltv_ratio": 75,
            "dti_ratio": 35,
            "credit_score": 700,
            "property_type": "sfr",
            "occupancy_status": "primary",
            "loan_purpose": "purchase",
            "purchase_price": 250000,
            "appraisal_value": 260000,
            "note_rate": 6,
        }
        passed, _ = run_eligibility_checks(loan)
        assert passed is expected_pass

    @pytest.mark.parametrize(("ltv", "expected"), [(97.0, True), (97.01, False)])
    def test_ltv_boundaries(self, ltv, expected):
        loan = {
            "seller_loan_number": "B2",
            "loan_amount": 250000,
            "ltv_ratio": ltv,
            "dti_ratio": 35,
            "credit_score": 700,
            "property_type": "sfr",
            "occupancy_status": "primary",
            "loan_purpose": "purchase",
            "purchase_price": 250000,
            "appraisal_value": 260000,
            "note_rate": 6,
        }
        passed, _ = run_eligibility_checks(loan)
        assert passed is expected

    @pytest.mark.parametrize(("score", "expected"), [(620, True), (619, False)])
    def test_credit_score_boundaries(self, score, expected):
        loan = {
            "seller_loan_number": "B3",
            "loan_amount": 250000,
            "ltv_ratio": 75,
            "dti_ratio": 35,
            "credit_score": score,
            "property_type": "sfr",
            "occupancy_status": "primary",
            "loan_purpose": "purchase",
            "purchase_price": 250000,
            "appraisal_value": 260000,
            "note_rate": 6,
        }
        passed, _ = run_eligibility_checks(loan)
        assert passed is expected


class TestSpecialCharacters:
    @pytest.mark.asyncio
    async def test_filename_with_spaces(self, async_client, admin_token, override_storage):
        response = await async_client.post(
            "/api/files/upload",
            params={"path": "", "area": "inputs"},
            files={"file": ("my data.csv", BytesIO(b"a,b\n1,2\n"), "text/csv")},
            headers=auth(admin_token),
        )
        assert response.status_code == 200
        assert "my_data.csv" in response.json()["path"]

    @pytest.mark.asyncio
    async def test_filename_with_unicode(self, async_client, admin_token, override_storage):
        response = await async_client.post(
            "/api/files/upload",
            params={"path": "", "area": "inputs"},
            files={"file": ("naïve.csv", BytesIO(b"a,b\n1,2\n"), "text/csv")},
            headers=auth(admin_token),
        )
        assert response.status_code == 200


class TestConcurrentRequests:
    @pytest.mark.asyncio
    async def test_multiple_simultaneous_run_listings(self, async_client, admin_token, multiple_runs):
        import asyncio

        tasks = [async_client.get("/api/runs", headers=auth(admin_token)) for _ in range(6)]
        responses = await asyncio.gather(*tasks)
        assert all(r.status_code == 200 for r in responses)
        lengths = {len(r.json()) for r in responses}
        assert len(lengths) == 1
