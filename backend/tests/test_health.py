import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_root(async_client: AsyncClient):
    response = await async_client.get('/')
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_health(async_client: AsyncClient):
    response = await async_client.get('/health')
    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'ok'
    assert 'timestamp' in data


@pytest.mark.asyncio
async def test_health_ready(async_client: AsyncClient):
    response = await async_client.get('/health/ready')
    assert response.status_code in (200, 503)
    data = response.json()
    assert 'status' in data
    assert 'database' in data
