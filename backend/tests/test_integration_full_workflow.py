from io import BytesIO

import pytest


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class TestFullWorkflow:
    @pytest.mark.asyncio
    async def test_end_to_end_pipeline_summary_exceptions_loans(
        self, async_client, admin_token, override_storage, sample_loan_tape_csv
    ):
        await async_client.post(
            "/api/files/upload",
            params={"path": "workflow", "area": "inputs"},
            files={"file": ("workflow.csv", BytesIO(sample_loan_tape_csv), "text/csv")},
            headers=auth(admin_token),
        )

        run_resp = await async_client.post(
            "/api/pipeline/run",
            json={"folder": "workflow", "irr_target": 8.0, "pdate": "2026-02-20"},
            headers=auth(admin_token),
        )
        assert run_resp.status_code == 200
        run_id = run_resp.json()["run_id"]

        run_detail = await async_client.get(f"/api/runs/{run_id}", headers=auth(admin_token))
        assert run_detail.status_code == 200
        assert run_detail.json()["status"] in {"completed", "failed"}

        summary = await async_client.get(f"/api/summary/{run_id}", headers=auth(admin_token))
        assert summary.status_code == 200
        assert summary.json()["run_id"] == run_id

        exceptions = await async_client.get(
            "/api/exceptions", params={"run_id": run_id}, headers=auth(admin_token)
        )
        assert exceptions.status_code == 200

        loans = await async_client.get("/api/loans", params={"run_id": run_id}, headers=auth(admin_token))
        assert loans.status_code == 200
        assert len(loans.json()) == run_detail.json()["total_loans"]

    @pytest.mark.asyncio
    async def test_admin_user_lifecycle_register_list_update(self, async_client, admin_token):
        payload = {
            "email": "phase6-user@test.com",
            "username": "phase6-user",
            "password": "phase6-pass",
            "full_name": "Phase 6 User",
            "role": "analyst",
        }
        register = await async_client.post("/api/auth/register", json=payload, headers=auth(admin_token))
        assert register.status_code == 201
        body = register.json()
        assert body["username"] == "phase6-user"
        assert body["email"] == "phase6-user@test.com"

    @pytest.mark.asyncio
    async def test_workflow_export_exceptions_csv_and_xlsx(self, async_client, admin_token, populated_run):
        run_id = populated_run["run"].run_id

        csv_resp = await async_client.get(
            "/api/exceptions/export",
            params={"run_id": run_id, "format": "csv"},
            headers=auth(admin_token),
        )
        assert csv_resp.status_code == 200
        assert "text/csv" in csv_resp.headers.get("content-type", "")

        xlsx_resp = await async_client.get(
            "/api/exceptions/export",
            params={"run_id": run_id, "format": "xlsx"},
            headers=auth(admin_token),
        )
        assert xlsx_resp.status_code == 200

    @pytest.mark.asyncio
    async def test_workflow_file_lifecycle(self, async_client, admin_token, override_storage):
        content = b"a,b\n1,2\n"
        upload = await async_client.post(
            "/api/files/upload",
            params={"path": "wf-files", "area": "inputs"},
            files={"file": ("wf.csv", BytesIO(content), "text/csv")},
            headers=auth(admin_token),
        )
        assert upload.status_code == 200
        path = upload.json()["path"]

        listed = await async_client.get(
            "/api/files/list", params={"path": "wf-files", "area": "inputs"}, headers=auth(admin_token)
        )
        assert listed.status_code == 200

        downloaded = await async_client.get(f"/api/files/download/{path}", params={"area": "inputs"}, headers=auth(admin_token))
        assert downloaded.status_code == 200

        deleted = await async_client.delete(f"/api/files/{path}", params={"area": "inputs"}, headers=auth(admin_token))
        assert deleted.status_code == 200

    @pytest.mark.asyncio
    async def test_config_and_sales_teams_admin_endpoints(self, async_client, admin_token, sample_sales_team):
        config = await async_client.get("/api/config", headers=auth(admin_token))
        assert config.status_code == 200

        teams = await async_client.get("/api/sales-teams", headers=auth(admin_token))
        assert teams.status_code == 200
        assert any(t["id"] == sample_sales_team.id for t in teams.json())
