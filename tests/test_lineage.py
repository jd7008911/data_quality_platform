import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_lineage(client: AsyncClient):
    # Create a pipeline first
    pipeline_payload = {
        "name": "lineage_pipeline",
        "source_type": "file",
        "source_config": {},
        "destination_type": "database",
        "destination_config": {},
    }
    p_resp = await client.post("/api/v1/pipelines", json=pipeline_payload)
    pipeline_id = p_resp.json()["id"]

    payload = {
        "pipeline_id": pipeline_id,
        "source_table": "raw_data",
        "source_column": "col_a",
        "destination_table": "clean_data",
        "destination_column": "col_a_clean",
        "transformation": "TRIM(col_a)",
    }
    resp = await client.post("/api/v1/lineage", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["source_table"] == "raw_data"
    assert data["destination_column"] == "col_a_clean"


@pytest.mark.asyncio
async def test_list_lineage(client: AsyncClient):
    resp = await client.get("/api/v1/lineage")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_upstream_downstream(client: AsyncClient):
    pipeline_payload = {
        "name": "tracing_pipeline",
        "source_type": "database",
        "source_config": {},
        "destination_type": "database",
        "destination_config": {},
    }
    p_resp = await client.post("/api/v1/pipelines", json=pipeline_payload)
    pipeline_id = p_resp.json()["id"]

    await client.post(
        "/api/v1/lineage",
        json={
            "pipeline_id": pipeline_id,
            "source_table": "source_a",
            "destination_table": "destination_b",
        },
    )

    upstream = await client.get("/api/v1/lineage/upstream/destination_b")
    assert upstream.status_code == 200

    downstream = await client.get("/api/v1/lineage/downstream/source_a")
    assert downstream.status_code == 200
