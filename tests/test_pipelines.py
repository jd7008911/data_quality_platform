import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert "version" in data


@pytest.mark.asyncio
async def test_create_pipeline(client: AsyncClient):
    payload = {
        "name": "test_pipeline",
        "description": "A test pipeline",
        "source_type": "file",
        "source_config": {"path": "data/test.csv", "format": "csv"},
        "destination_type": "database",
        "destination_config": {"table": "test_output"},
        "is_idempotent": True,
    }
    resp = await client.post("/api/v1/pipelines", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "test_pipeline"
    assert data["source_type"] == "file"
    assert data["is_idempotent"] is True
    assert "id" in data


@pytest.mark.asyncio
async def test_list_pipelines(client: AsyncClient):
    # Create a pipeline first
    payload = {
        "name": "list_test",
        "source_type": "api",
        "source_config": {},
        "destination_type": "database",
        "destination_config": {},
    }
    await client.post("/api/v1/pipelines", json=payload)

    resp = await client.get("/api/v1/pipelines")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 1


@pytest.mark.asyncio
async def test_get_pipeline(client: AsyncClient):
    payload = {
        "name": "get_test",
        "source_type": "file",
        "source_config": {},
        "destination_type": "file",
        "destination_config": {},
    }
    create_resp = await client.post("/api/v1/pipelines", json=payload)
    pipeline_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/pipelines/{pipeline_id}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "get_test"


@pytest.mark.asyncio
async def test_update_pipeline(client: AsyncClient):
    payload = {
        "name": "update_test",
        "source_type": "file",
        "source_config": {},
        "destination_type": "file",
        "destination_config": {},
    }
    create_resp = await client.post("/api/v1/pipelines", json=payload)
    pipeline_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/pipelines/{pipeline_id}",
        json={"description": "Updated description"},
    )
    assert resp.status_code == 200
    assert resp.json()["description"] == "Updated description"


@pytest.mark.asyncio
async def test_delete_pipeline(client: AsyncClient):
    payload = {
        "name": "delete_test",
        "source_type": "file",
        "source_config": {},
        "destination_type": "file",
        "destination_config": {},
    }
    create_resp = await client.post("/api/v1/pipelines", json=payload)
    pipeline_id = create_resp.json()["id"]

    resp = await client.delete(f"/api/v1/pipelines/{pipeline_id}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_pipeline_not_found(client: AsyncClient):
    resp = await client.get("/api/v1/pipelines/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404
