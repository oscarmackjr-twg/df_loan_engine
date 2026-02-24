import pytest


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class TestRunsPagination:
    @pytest.mark.asyncio
    async def test_default_pagination(self, async_client, admin_token, multiple_runs):
        response = await async_client.get("/api/runs", headers=auth(admin_token))
        assert response.status_code == 200
        assert len(response.json()) <= 25

    @pytest.mark.asyncio
    async def test_custom_limit(self, async_client, admin_token, multiple_runs):
        response = await async_client.get("/api/runs", params={"limit": 3}, headers=auth(admin_token))
        assert len(response.json()) == 3

    @pytest.mark.asyncio
    async def test_skip_offset(self, async_client, admin_token, multiple_runs):
        first = await async_client.get("/api/runs", params={"skip": 0, "limit": 5}, headers=auth(admin_token))
        second = await async_client.get("/api/runs", params={"skip": 5, "limit": 5}, headers=auth(admin_token))
        ids1 = {r["run_id"] for r in first.json()}
        ids2 = {r["run_id"] for r in second.json()}
        assert ids1.isdisjoint(ids2)

    @pytest.mark.asyncio
    async def test_ordered_by_created_at_desc(self, async_client, admin_token, multiple_runs):
        response = await async_client.get("/api/runs", headers=auth(admin_token))
        dates = [r["created_at"] for r in response.json()]
        assert dates == sorted(dates, reverse=True)

    @pytest.mark.asyncio
    async def test_skip_beyond_total(self, async_client, admin_token, multiple_runs):
        response = await async_client.get("/api/runs", params={"skip": 1000}, headers=auth(admin_token))
        assert response.json() == []


class TestExceptionsPagination:
    @pytest.mark.asyncio
    async def test_default_pagination(self, async_client, admin_token, populated_run):
        run_id = populated_run["run"].run_id
        response = await async_client.get("/api/exceptions", params={"run_id": run_id}, headers=auth(admin_token))
        assert response.status_code == 200
        assert len(response.json()) == 12

    @pytest.mark.asyncio
    async def test_combined_filters_and_pagination(self, async_client, admin_token, populated_run):
        run_id = populated_run["run"].run_id
        response = await async_client.get(
            "/api/exceptions",
            params={"run_id": run_id, "severity": "hard", "limit": 2},
            headers=auth(admin_token),
        )
        assert response.status_code == 200
        assert len(response.json()) <= 2
        assert all(r["severity"] == "hard" for r in response.json())

    @pytest.mark.asyncio
    async def test_consistent_across_pages(self, async_client, admin_token, populated_run):
        run_id = populated_run["run"].run_id
        full = await async_client.get("/api/exceptions", params={"run_id": run_id, "limit": 100}, headers=auth(admin_token))
        p1 = await async_client.get("/api/exceptions", params={"run_id": run_id, "skip": 0, "limit": 5}, headers=auth(admin_token))
        p2 = await async_client.get("/api/exceptions", params={"run_id": run_id, "skip": 5, "limit": 100}, headers=auth(admin_token))
        combined = [*p1.json(), *p2.json()]
        assert {r["id"] for r in combined} == {r["id"] for r in full.json()}


class TestLoansPagination:
    @pytest.mark.asyncio
    async def test_default_pagination(self, async_client, admin_token, populated_run):
        run_id = populated_run["run"].run_id
        response = await async_client.get("/api/loans", params={"run_id": run_id}, headers=auth(admin_token))
        assert len(response.json()) == 100

    @pytest.mark.asyncio
    async def test_disposition_filter_with_pagination(self, async_client, admin_token, populated_run):
        run_id = populated_run["run"].run_id
        response = await async_client.get(
            "/api/loans",
            params={"run_id": run_id, "disposition": "to_purchase", "limit": 10, "skip": 5},
            headers=auth(admin_token),
        )
        assert len(response.json()) == 10
        assert all(r["disposition"] == "to_purchase" for r in response.json())


class TestUsersPagination:
    @pytest.mark.asyncio
    async def test_default_pagination(self, async_client, admin_token):
        response = await async_client.get("/api/auth/users", headers=auth(admin_token))
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_role_filter_with_pagination(self, async_client, admin_token):
        response = await async_client.get(
            "/api/auth/users",
            params={"role": "admin", "limit": 10},
            headers=auth(admin_token),
        )
        assert response.status_code == 200
        assert all(u["role"] == "admin" for u in response.json())

    @pytest.mark.asyncio
    async def test_deterministic_order(self, async_client, admin_token):
        r1 = await async_client.get("/api/auth/users", params={"limit": 100}, headers=auth(admin_token))
        r2 = await async_client.get("/api/auth/users", params={"limit": 100}, headers=auth(admin_token))
        assert [u["id"] for u in r1.json()] == [u["id"] for u in r2.json()]
