from io import BytesIO

import pytest


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class TestPipelineFilesIntegration:
    @pytest.mark.asyncio
    async def test_pipeline_run_creates_output_files(
        self, async_client, admin_token, override_storage, sample_loan_tape_csv
    ):
        upload = await async_client.post(
            "/api/files/upload",
            params={"path": "daily", "area": "inputs"},
            files={"file": ("loan_tape.csv", BytesIO(sample_loan_tape_csv), "text/csv")},
            headers=auth(admin_token),
        )
        assert upload.status_code == 200

        run_resp = await async_client.post(
            "/api/pipeline/run",
            json={"pdate": "2026-02-20", "irr_target": 8.05, "folder": "daily"},
            headers=auth(admin_token),
        )
        assert run_resp.status_code == 200
        run_id = run_resp.json()["run_id"]

        outputs = await async_client.get(
            f"/api/runs/{run_id}/notebook-outputs",
            headers=auth(admin_token),
        )
        assert outputs.status_code == 200
        assert len(outputs.json()["files"]) >= 4

    @pytest.mark.asyncio
    async def test_download_notebook_output_file(
        self, async_client, admin_token, override_storage, sample_loan_tape_csv
    ):
        await async_client.post(
            "/api/files/upload",
            params={"path": "folder2", "area": "inputs"},
            files={"file": ("loan_tape.csv", BytesIO(sample_loan_tape_csv), "text/csv")},
            headers=auth(admin_token),
        )
        run_resp = await async_client.post(
            "/api/pipeline/run",
            json={"folder": "folder2"},
            headers=auth(admin_token),
        )
        run_id = run_resp.json()["run_id"]

        response = await async_client.get(
            f"/api/runs/{run_id}/notebook-outputs/purchase_tape/download",
            headers=auth(admin_token),
        )
        assert response.status_code == 200
        assert "text/csv" in response.headers.get("content-type", "")

    @pytest.mark.asyncio
    async def test_invalid_notebook_output_key_returns_404(
        self, async_client, admin_token, sample_run_completed, override_storage
    ):
        response = await async_client.get(
            f"/api/runs/{sample_run_completed.run_id}/notebook-outputs/not-real/download",
            headers=auth(admin_token),
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_archive_listing_and_download(
        self, async_client, admin_token, override_storage, sample_loan_tape_csv
    ):
        await async_client.post(
            "/api/files/upload",
            params={"path": "archive-src", "area": "inputs"},
            files={"file": ("loan_tape.csv", BytesIO(sample_loan_tape_csv), "text/csv")},
            headers=auth(admin_token),
        )
        run_resp = await async_client.post(
            "/api/pipeline/run",
            json={"folder": "archive-src"},
            headers=auth(admin_token),
        )
        run_id = run_resp.json()["run_id"]

        archive = await async_client.get(f"/api/runs/{run_id}/archive", headers=auth(admin_token))
        assert archive.status_code == 200
        body = archive.json()
        assert "input" in body and "output" in body

        input_paths = [item["path"] for item in body["input"] if item["type"] == "file"]
        if input_paths:
            download = await async_client.get(
                f"/api/runs/{run_id}/archive/download",
                params={"path": input_paths[0]},
                headers=auth(admin_token),
            )
            assert download.status_code == 200

    @pytest.mark.asyncio
    async def test_archive_download_missing_path_returns_404(self, async_client, admin_token, sample_run_completed, override_storage):
        response = await async_client.get(
            f"/api/runs/{sample_run_completed.run_id}/archive/download",
            params={"path": "archive/missing/file.csv"},
            headers=auth(admin_token),
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_notebook_outputs_requires_auth(self, async_client, sample_run_completed):
        response = await async_client.get(f"/api/runs/{sample_run_completed.run_id}/notebook-outputs")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_sales_team_cannot_view_other_team_outputs(self, async_client, sales_team_token, test_db, override_storage):
        from datetime import datetime, timezone
        from backend.models import PipelineRun, SalesTeam

        other_team = SalesTeam(name="Outputs Other Team")
        test_db.add(other_team)
        await test_db.commit()
        await test_db.refresh(other_team)

        run = PipelineRun(
            run_id="outputs-other-run",
            status="completed",
            sales_team_id=other_team.id,
            total_loans=1,
            total_balance=1.0,
            exceptions_count=0,
            created_at=datetime.now(timezone.utc),
        )
        test_db.add(run)
        await test_db.commit()

        response = await async_client.get(
            f"/api/runs/{run.run_id}/notebook-outputs",
            headers=auth(sales_team_token),
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_download_notebook_output_missing_file_returns_404(
        self, async_client, admin_token, sample_run_completed, override_storage
    ):
        response = await async_client.get(
            f"/api/runs/{sample_run_completed.run_id}/notebook-outputs/purchase_tape/download",
            headers=auth(admin_token),
        )
        assert response.status_code == 404
