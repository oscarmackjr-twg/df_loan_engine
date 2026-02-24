"""Unit tests for S3Storage backend using mocked boto3 client."""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from backend.storage.s3 import S3Storage


@pytest.fixture
def mock_s3_client():
    with patch("backend.storage.s3.boto3") as mock_boto3:
        client = MagicMock()
        mock_boto3.client.return_value = client
        yield client


@pytest.fixture
def s3_storage(mock_s3_client) -> S3Storage:
    return S3Storage(
        bucket_name="test-bucket",
        region="us-east-1",
        aws_access_key_id="test-key",
        aws_secret_access_key="test-secret",
    )


class TestS3StorageList:
    @pytest.mark.asyncio
    async def test_list_files(self, s3_storage, mock_s3_client):
        paginator = MagicMock()
        mock_s3_client.get_paginator.return_value = paginator
        paginator.paginate.return_value = [
            {
                "Contents": [
                    {
                        "Key": "inputs/test.csv",
                        "Size": 1024,
                        "LastModified": datetime(2026, 2, 20, tzinfo=timezone.utc),
                    }
                ],
                "CommonPrefixes": [{"Prefix": "inputs/subdir/"}],
            }
        ]

        files = await s3_storage.list("", recursive=False, area="inputs")
        assert len(files) == 2
        assert files[0]["type"] == "directory"
        assert files[1]["name"] == "test.csv"


class TestS3StorageUpload:
    @pytest.mark.asyncio
    async def test_upload(self, s3_storage, mock_s3_client):
        content = b"col1,col2\nval1,val2\n"
        result = await s3_storage.upload("", "upload.csv", content, area="inputs")

        mock_s3_client.put_object.assert_called_once()
        call_kwargs = mock_s3_client.put_object.call_args.kwargs
        assert call_kwargs["Bucket"] == "test-bucket"
        assert call_kwargs["Key"] == "inputs/upload.csv"
        assert result["status"] == "uploaded"


class TestS3StorageDownload:
    @pytest.mark.asyncio
    async def test_download(self, s3_storage, mock_s3_client):
        body = MagicMock()
        body.read.return_value = b"csv content"
        mock_s3_client.get_object.return_value = {"Body": body, "ContentLength": 11}

        response = await s3_storage.download("test.csv", area="inputs")
        assert response is not None
        assert response.read() == b"csv content"

    @pytest.mark.asyncio
    async def test_download_not_found(self, s3_storage, mock_s3_client):
        mock_s3_client.get_object.side_effect = ClientError(
            {"Error": {"Code": "NoSuchKey", "Message": "Not found"}},
            "GetObject",
        )
        response = await s3_storage.download("nonexistent.csv", area="inputs")
        assert response is None


class TestS3StoragePresignedUrl:
    @pytest.mark.asyncio
    async def test_presigned_url(self, s3_storage, mock_s3_client):
        mock_s3_client.head_object.return_value = {}
        mock_s3_client.generate_presigned_url.return_value = "https://s3.example.com/signed"

        url = await s3_storage.url("test.csv", area="inputs", expires_in=3600)
        assert url["url"].startswith("https://")
        mock_s3_client.generate_presigned_url.assert_called_once()


class TestS3StorageDelete:
    @pytest.mark.asyncio
    async def test_delete(self, s3_storage, mock_s3_client):
        mock_s3_client.head_object.return_value = {}
        result = await s3_storage.delete("test.csv", area="inputs")
        assert result["status"] == "deleted"
        mock_s3_client.delete_object.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_not_found(self, s3_storage, mock_s3_client):
        mock_s3_client.head_object.side_effect = ClientError(
            {"Error": {"Code": "NoSuchKey", "Message": "Not found"}},
            "HeadObject",
        )
        with pytest.raises(FileNotFoundError):
            await s3_storage.delete("missing.csv", area="inputs")


class TestS3StorageSecurity:
    @pytest.mark.asyncio
    async def test_path_traversal_blocked(self, s3_storage):
        with pytest.raises(ValueError):
            await s3_storage.upload("../../escape", "safe.csv", b"x", area="inputs")

    @pytest.mark.asyncio
    async def test_bad_extension_blocked(self, s3_storage):
        with pytest.raises(ValueError, match="not allowed"):
            await s3_storage.upload("", "bad.exe", b"x", area="inputs")
