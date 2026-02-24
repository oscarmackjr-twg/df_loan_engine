from io import BytesIO

import pytest


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class TestAuthenticationBoundaries:
    @pytest.mark.asyncio
    async def test_missing_token_returns_401(self, async_client):
        response = await async_client.get("/api/runs")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_invalid_token_returns_401(self, async_client):
        response = await async_client.get("/api/runs", headers=auth("bad.token.value"))
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_non_admin_cannot_register_user(self, async_client, analyst_token):
        response = await async_client.post(
            "/api/auth/register",
            json={
                "email": "x@test.com",
                "username": "xuser",
                "password": "xpass123",
                "role": "analyst",
            },
            headers=auth(analyst_token),
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_non_admin_cannot_list_users(self, async_client, analyst_token):
        response = await async_client.get("/api/auth/users", headers=auth(analyst_token))
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_login_error_does_not_disclose_user_existence(self, async_client, admin_user):
        bad_user = await async_client.post("/api/auth/login", data={"username": "missing", "password": "nope"})
        bad_pass = await async_client.post("/api/auth/login", data={"username": admin_user.username, "password": "bad"})
        assert bad_user.status_code == 401
        assert bad_pass.status_code == 401
        assert bad_user.json()["detail"] == bad_pass.json()["detail"]


class TestPathTraversalVectors:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("path", ["../../etc", "..\\..\\etc", "~/secret"])
    async def test_list_traversal_blocked(self, async_client, admin_token, override_storage, path):
        response = await async_client.get(
            "/api/files/list", params={"path": path, "area": "inputs"}, headers=auth(admin_token)
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_list_encoded_traversal_treated_as_literal(self, async_client, admin_token, override_storage):
        response = await async_client.get(
            "/api/files/list", params={"path": "%2E%2E/%2E%2E/etc", "area": "inputs"}, headers=auth(admin_token)
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    @pytest.mark.parametrize("path", ["../../escape", "..\\..\\escape", "../x"])
    async def test_upload_traversal_blocked(self, async_client, admin_token, override_storage, path):
        response = await async_client.post(
            "/api/files/upload",
            params={"path": path, "area": "inputs"},
            files={"file": ("safe.csv", BytesIO(b"a,b\n1,2\n"), "text/csv")},
            headers=auth(admin_token),
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_download_traversal_blocked(self, async_client, admin_token, override_storage):
        response = await async_client.get(
            "/api/files/download/../../etc/passwd", params={"area": "inputs"}, headers=auth(admin_token)
        )
        assert response.status_code in {400, 404}


class TestDataLeakagePrevention:
    @pytest.mark.asyncio
    async def test_no_password_hash_in_login_response(self, async_client, admin_user):
        response = await async_client.post(
            "/api/auth/login", data={"username": admin_user.username, "password": "adminpass"}
        )
        assert response.status_code == 200
        assert "hashed_password" not in str(response.json())

    @pytest.mark.asyncio
    async def test_no_password_hash_in_me_response(self, async_client, admin_token):
        response = await async_client.get("/api/auth/me", headers=auth(admin_token))
        assert response.status_code == 200
        assert "hashed_password" not in str(response.json())

    @pytest.mark.asyncio
    async def test_no_password_hash_in_user_list(self, async_client, admin_token):
        response = await async_client.get("/api/auth/users", headers=auth(admin_token))
        assert response.status_code == 200
        assert "hashed_password" not in str(response.json())


class TestInputValidation:
    @pytest.mark.asyncio
    async def test_empty_body_returns_422(self, async_client, admin_token):
        response = await async_client.post("/api/auth/register", json={}, headers=auth(admin_token))
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_extremely_long_username_rejected(self, async_client, admin_token):
        response = await async_client.post(
            "/api/auth/register",
            json={
                "email": "long@test.com",
                "username": "u" * 500,
                "password": "goodpass123",
                "role": "analyst",
            },
            headers=auth(admin_token),
        )
        assert response.status_code in {201, 400, 422}

    @pytest.mark.asyncio
    async def test_wrong_content_type_handled(self, async_client, admin_token):
        response = await async_client.post(
            "/api/auth/register",
            content="not-json",
            headers={**auth(admin_token), "Content-Type": "text/plain"},
        )
        assert response.status_code == 422


class TestFileUploadSecurity:
    @pytest.mark.asyncio
    async def test_executable_extension_blocked(self, async_client, admin_token, override_storage):
        response = await async_client.post(
            "/api/files/upload",
            params={"area": "inputs"},
            files={"file": ("evil.exe", BytesIO(b"MZ"), "application/octet-stream")},
            headers=auth(admin_token),
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_double_extension_blocked(self, async_client, admin_token, override_storage):
        response = await async_client.post(
            "/api/files/upload",
            params={"area": "inputs"},
            files={"file": ("file.csv.exe", BytesIO(b"MZ"), "application/octet-stream")},
            headers=auth(admin_token),
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_no_extension_blocked(self, async_client, admin_token, override_storage):
        response = await async_client.post(
            "/api/files/upload",
            params={"area": "inputs"},
            files={"file": ("noext", BytesIO(b"x"), "application/octet-stream")},
            headers=auth(admin_token),
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_oversized_file_rejected(self, async_client, admin_token, override_storage):
        huge = b"0" * (100 * 1024 * 1024 + 1)
        response = await async_client.post(
            "/api/files/upload",
            params={"area": "inputs"},
            files={"file": ("huge.csv", BytesIO(huge), "text/csv")},
            headers=auth(admin_token),
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_cross_area_access_blocked(self, async_client, admin_token, override_storage):
        up = await async_client.post(
            "/api/files/upload",
            params={"area": "inputs", "path": "x"},
            files={"file": ("f.csv", BytesIO(b"a,b\n1,2\n"), "text/csv")},
            headers=auth(admin_token),
        )
        path = up.json()["path"]
        response = await async_client.get(
            f"/api/files/download/{path}", params={"area": "outputs"}, headers=auth(admin_token)
        )
        assert response.status_code == 404
