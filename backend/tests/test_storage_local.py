"""Unit tests for LocalStorage backend."""

from io import BytesIO
import shutil
from pathlib import Path
from uuid import uuid4

import pytest

from backend.storage.local import LocalStorage


@pytest.fixture
def local_storage() -> LocalStorage:
    base_dir = Path("backend/tests") / f"storage-local-{uuid4().hex}"
    base_dir.mkdir(parents=True, exist_ok=False)
    storage = LocalStorage(base_path=str(base_dir))
    inputs = base_dir / "inputs"
    (inputs / "test.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    (inputs / "subdir").mkdir(parents=True, exist_ok=True)
    (inputs / "subdir" / "nested.csv").write_text("x,y\n3,4\n", encoding="utf-8")
    try:
        yield storage
    finally:
        shutil.rmtree(base_dir, ignore_errors=True)


class TestLocalStorageList:
    @pytest.mark.asyncio
    async def test_list_root(self, local_storage):
        files = await local_storage.list("", recursive=False, area="inputs")
        names = [item["name"] for item in files]
        assert "test.csv" in names
        assert "subdir" in names

    @pytest.mark.asyncio
    async def test_list_recursive(self, local_storage):
        files = await local_storage.list("", recursive=True, area="inputs")
        paths = [item["path"] for item in files]
        assert any(path.endswith("nested.csv") for path in paths)

    @pytest.mark.asyncio
    async def test_list_nonexistent(self, local_storage):
        files = await local_storage.list("missing", recursive=False, area="inputs")
        assert files == []


class TestLocalStorageUpload:
    @pytest.mark.asyncio
    async def test_upload(self, local_storage):
        content = b"col1,col2\nval1,val2\n"
        result = await local_storage.upload("", "uploaded.csv", content, area="inputs")
        assert result["status"] == "uploaded"
        assert result["size"] == len(content)

    @pytest.mark.asyncio
    async def test_upload_to_subdir(self, local_storage):
        content = b"data"
        result = await local_storage.upload("new/deep/path", "deep.csv", content, area="inputs")
        assert result["path"].endswith("new/deep/path/deep.csv")

    @pytest.mark.asyncio
    async def test_upload_bad_extension(self, local_storage):
        with pytest.raises(ValueError, match="not allowed"):
            await local_storage.upload("", "bad.exe", b"malware", area="inputs")


class TestLocalStorageDownload:
    @pytest.mark.asyncio
    async def test_download(self, local_storage):
        response = await local_storage.download("test.csv", area="inputs")
        assert response is not None
        assert response.read().replace(b"\r\n", b"\n") == b"a,b\n1,2\n"

    @pytest.mark.asyncio
    async def test_download_not_found(self, local_storage):
        response = await local_storage.download("nonexistent.csv", area="inputs")
        assert response is None


class TestLocalStorageDelete:
    @pytest.mark.asyncio
    async def test_delete(self, local_storage):
        await local_storage.upload("", "temp.csv", b"temp", area="inputs")
        result = await local_storage.delete("temp.csv", area="inputs")
        assert result["status"] == "deleted"

    @pytest.mark.asyncio
    async def test_delete_not_found(self, local_storage):
        with pytest.raises(FileNotFoundError):
            await local_storage.delete("ghost.csv", area="inputs")


class TestLocalStorageMkdir:
    @pytest.mark.asyncio
    async def test_create_directory(self, local_storage):
        result = await local_storage.mkdir("new_dir", area="inputs")
        assert result["status"] == "created"

    @pytest.mark.asyncio
    async def test_create_existing_directory(self, local_storage):
        result = await local_storage.mkdir("subdir", area="inputs")
        assert result["status"] == "exists"


class TestLocalStoragePathSecurity:
    @pytest.mark.asyncio
    async def test_traversal_in_list(self, local_storage):
        with pytest.raises(ValueError):
            await local_storage.list("../../etc", recursive=False, area="inputs")

    @pytest.mark.asyncio
    async def test_traversal_in_download(self, local_storage):
        with pytest.raises(ValueError):
            await local_storage.download("../../etc/passwd", area="inputs")

    @pytest.mark.asyncio
    async def test_traversal_in_upload(self, local_storage):
        with pytest.raises(ValueError):
            await local_storage.upload("../../escape", "test.csv", b"data", area="inputs")

    @pytest.mark.asyncio
    async def test_area_isolation(self, local_storage):
        await local_storage.upload("", "isolated.csv", b"x,y", area="inputs")
        outputs_result = await local_storage.download("isolated.csv", area="outputs")
        assert outputs_result is None

    @pytest.mark.asyncio
    async def test_upload_oversize(self, local_storage):
        payload = BytesIO(b"0" * (100 * 1024 * 1024 + 1)).getvalue()
        with pytest.raises(ValueError, match="exceeds maximum"):
            await local_storage.upload("", "too_big.csv", payload, area="inputs")
