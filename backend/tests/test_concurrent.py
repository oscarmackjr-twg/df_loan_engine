import asyncio
from io import BytesIO

import pytest


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class TestConcurrentAccess:
    @pytest.mark.asyncio
    async def test_concurrent_run_listings(self, async_client, admin_token, multiple_runs):
        tasks = [async_client.get("/api/runs", headers=auth(admin_token)) for _ in range(10)]
        responses = await asyncio.gather(*tasks)
        counts = [len(r.json()) for r in responses]
        assert all(c == counts[0] for c in counts)

    @pytest.mark.asyncio
    async def test_concurrent_exception_queries(self, async_client, admin_token, populated_run):
        run_id = populated_run["run"].run_id
        tasks = [
            async_client.get("/api/exceptions", params={"run_id": run_id}, headers=auth(admin_token))
            for _ in range(8)
        ]
        responses = await asyncio.gather(*tasks)
        assert all(r.status_code == 200 for r in responses)
        lengths = {len(r.json()) for r in responses}
        assert len(lengths) == 1

    @pytest.mark.asyncio
    async def test_concurrent_file_uploads(self, async_client, admin_token, override_storage):
        async def upload(idx: int):
            return await async_client.post(
                "/api/files/upload",
                params={"path": "concurrent", "area": "inputs"},
                files={"file": (f"f{idx}.csv", BytesIO(b"a,b\n1,2\n"), "text/csv")},
                headers=auth(admin_token),
            )

        responses = await asyncio.gather(*[upload(i) for i in range(6)])
        assert all(r.status_code == 200 for r in responses)

        listed = await async_client.get(
            "/api/files/list", params={"path": "concurrent", "area": "inputs"}, headers=auth(admin_token)
        )
        assert listed.status_code == 200
        assert listed.json()["count"] == 6

    @pytest.mark.asyncio
    async def test_concurrent_logins(self, async_client, admin_user):
        async def login():
            return await async_client.post(
                "/api/auth/login", data={"username": admin_user.username, "password": "adminpass"}
            )

        responses = await asyncio.gather(*[login() for _ in range(8)])
        assert all(r.status_code == 200 for r in responses)

    @pytest.mark.asyncio
    async def test_concurrent_loan_queries(self, async_client, admin_token, populated_run):
        run_id = populated_run["run"].run_id
        tasks = [async_client.get("/api/loans", params={"run_id": run_id}, headers=auth(admin_token)) for _ in range(5)]
        responses = await asyncio.gather(*tasks)
        assert all(r.status_code == 200 for r in responses)
        assert len({len(r.json()) for r in responses}) == 1
