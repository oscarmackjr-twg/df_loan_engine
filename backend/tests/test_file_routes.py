"""Integration tests for file management API routes."""

from io import BytesIO
import shutil
from pathlib import Path
from uuid import uuid4

import pytest

from backend.api.dependencies import get_storage
from backend.api.main import app
from backend.storage.local import LocalStorage


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def override_storage():
    base_dir = Path("backend/tests") / f"storage-api-{uuid4().hex}"
    base_dir.mkdir(parents=True, exist_ok=False)
    storage = LocalStorage(base_path=str(base_dir))

    inputs = base_dir / "inputs"
    (inputs / "test_loans.csv").write_text(
        "seller_loan_number,loan_amount\nLOAN-001,250000\n",
        encoding="utf-8",
    )
    (inputs / "subdir").mkdir(parents=True, exist_ok=True)
    (inputs / "subdir" / "nested.csv").write_text("a,b\n1,2\n", encoding="utf-8")

    app.dependency_overrides[get_storage] = lambda: storage
    try:
        yield storage
    finally:
        app.dependency_overrides.pop(get_storage, None)
        shutil.rmtree(base_dir, ignore_errors=True)


class TestListFiles:
    @pytest.mark.asyncio
    async def test_list_root(self, async_client, admin_token, override_storage):
        response = await async_client.get(
            "/api/files/list",
            params={"path": "", "area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        body = response.json()
        assert body["area"] == "inputs"
        assert body["count"] >= 2

    @pytest.mark.asyncio
    async def test_list_recursive(self, async_client, admin_token, override_storage):
        response = await async_client.get(
            "/api/files/list",
            params={"path": "", "recursive": True, "area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        paths = [item["path"] for item in response.json()["files"]]
        assert any(path.endswith("nested.csv") for path in paths)

    @pytest.mark.asyncio
    async def test_list_path_traversal_blocked(self, async_client, admin_token, override_storage):
        response = await async_client.get(
            "/api/files/list",
            params={"path": "../../etc", "area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_list_invalid_area(self, async_client, admin_token, override_storage):
        response = await async_client.get(
            "/api/files/list",
            params={"path": "", "area": "bad-area"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 400


class TestUploadFile:
    @pytest.mark.asyncio
    async def test_upload_csv(self, async_client, admin_token, override_storage):
        content = b"seller_loan_number,loan_amount\nLOAN-002,300000\n"
        response = await async_client.post(
            "/api/files/upload",
            params={"path": "daily", "area": "inputs"},
            files={"file": ("new_loans.csv", BytesIO(content), "text/csv")},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "uploaded"
        assert body["path"].endswith("daily/new_loans.csv")

    @pytest.mark.asyncio
    async def test_upload_bad_extension_blocked(self, async_client, admin_token, override_storage):
        response = await async_client.post(
            "/api/files/upload",
            params={"path": "", "area": "inputs"},
            files={"file": ("script.exe", BytesIO(b"MZ"), "application/octet-stream")},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_upload_path_traversal_blocked(self, async_client, admin_token, override_storage):
        response = await async_client.post(
            "/api/files/upload",
            params={"path": "../../escape", "area": "inputs"},
            files={"file": ("safe.csv", BytesIO(b"a,b\n1,2\n"), "text/csv")},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 400


class TestDownloadFile:
    @pytest.mark.asyncio
    async def test_download_existing(self, async_client, admin_token, override_storage):
        response = await async_client.get(
            "/api/files/download/test_loans.csv",
            params={"area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert "text/csv" in response.headers.get("content-type", "")
        assert b"LOAN-001" in response.content

    @pytest.mark.asyncio
    async def test_download_not_found(self, async_client, admin_token, override_storage):
        response = await async_client.get(
            "/api/files/download/missing.csv",
            params={"area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 404


class TestGetUrl:
    @pytest.mark.asyncio
    async def test_get_url(self, async_client, admin_token, override_storage):
        response = await async_client.get(
            "/api/files/url/test_loans.csv",
            params={"area": "inputs", "expires_in": 3600},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        body = response.json()
        assert "url" in body
        assert body["area"] == "inputs"


class TestDeleteFile:
    @pytest.mark.asyncio
    async def test_delete_file(self, async_client, admin_token, override_storage):
        upload = await async_client.post(
            "/api/files/upload",
            params={"path": "", "area": "inputs"},
            files={"file": ("temp.csv", BytesIO(b"a,b\n1,2\n"), "text/csv")},
            headers=auth_header(admin_token),
        )
        uploaded_path = upload.json()["path"]

        response = await async_client.delete(
            f"/api/files/{uploaded_path}",
            params={"area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert response.json()["status"] == "deleted"

    @pytest.mark.asyncio
    async def test_delete_missing(self, async_client, admin_token, override_storage):
        response = await async_client.delete(
            "/api/files/ghost.csv",
            params={"area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 404


class TestCreateDirectory:
    @pytest.mark.asyncio
    async def test_create_directory(self, async_client, admin_token, override_storage):
        response = await async_client.post(
            "/api/files/mkdir",
            params={"path": "new_folder", "area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200
        assert response.json()["status"] in {"created", "exists"}

    @pytest.mark.asyncio
    async def test_create_nested_directory(self, async_client, admin_token, override_storage):
        response = await async_client.post(
            "/api/files/mkdir",
            params={"path": "level1/level2/level3", "area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert response.status_code == 200


class TestAuthAndIsolation:
    @pytest.mark.asyncio
    async def test_unauthenticated_requests_return_401(self, async_client, override_storage):
        response = await async_client.get("/api/files/list", params={"path": "", "area": "inputs"})
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_cross_area_isolation(self, async_client, admin_token, override_storage):
        inputs_resp = await async_client.get(
            "/api/files/download/test_loans.csv",
            params={"area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert inputs_resp.status_code == 200

        outputs_resp = await async_client.get(
            "/api/files/download/test_loans.csv",
            params={"area": "outputs"},
            headers=auth_header(admin_token),
        )
        assert outputs_resp.status_code == 404


class TestLifecycle:
    @pytest.mark.asyncio
    async def test_full_file_lifecycle(self, async_client, admin_token, override_storage):
        csv_content = b"seller_loan_number,loan_amount\nLOAN-999,500000\n"

        upload_resp = await async_client.post(
            "/api/files/upload",
            params={"path": "lifecycle_test", "area": "inputs"},
            files={"file": ("lifecycle.csv", BytesIO(csv_content), "text/csv")},
            headers=auth_header(admin_token),
        )
        assert upload_resp.status_code == 200
        uploaded_path = upload_resp.json()["path"]

        list_resp = await async_client.get(
            "/api/files/list",
            params={"path": "lifecycle_test", "area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert list_resp.status_code == 200
        names = [item["name"] for item in list_resp.json()["files"]]
        assert "lifecycle.csv" in names

        download_resp = await async_client.get(
            f"/api/files/download/{uploaded_path}",
            params={"area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert download_resp.status_code == 200
        assert download_resp.content == csv_content

        url_resp = await async_client.get(
            f"/api/files/url/{uploaded_path}",
            params={"area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert url_resp.status_code == 200
        assert "url" in url_resp.json()

        delete_resp = await async_client.delete(
            f"/api/files/{uploaded_path}",
            params={"area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert delete_resp.status_code == 200

        verify_resp = await async_client.get(
            f"/api/files/download/{uploaded_path}",
            params={"area": "inputs"},
            headers=auth_header(admin_token),
        )
        assert verify_resp.status_code == 404
