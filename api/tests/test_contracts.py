import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_contract(client: AsyncClient):
    payload = {
        "name": "test_contract",
        "table_name": "raw_customers",
        "schema_definition": {
            "columns": {"id": "integer", "name": "varchar"},
            "required": ["id", "name"],
        },
        "volume_min": 10,
        "volume_max": 100000,
        "freshness_sla_minutes": 60,
        "owner": "data-team",
    }
    resp = await client.post("/api/v1/contracts", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "test_contract"
    assert data["is_active"] is True


@pytest.mark.asyncio
async def test_list_contracts(client: AsyncClient):
    payload = {
        "name": "list_contract",
        "table_name": "orders",
        "schema_definition": {"columns": {"id": "integer"}, "required": ["id"]},
    }
    await client.post("/api/v1/contracts", json=payload)

    resp = await client.get("/api/v1/contracts")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_get_contract(client: AsyncClient):
    payload = {
        "name": "get_contract",
        "table_name": "events",
        "schema_definition": {"columns": {"id": "integer"}, "required": ["id"]},
    }
    create_resp = await client.post("/api/v1/contracts", json=payload)
    contract_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/contracts/{contract_id}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "get_contract"


@pytest.mark.asyncio
async def test_update_contract(client: AsyncClient):
    payload = {
        "name": "update_contract",
        "table_name": "logs",
        "schema_definition": {"columns": {"id": "integer"}, "required": ["id"]},
    }
    create_resp = await client.post("/api/v1/contracts", json=payload)
    contract_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/contracts/{contract_id}",
        json={"volume_min": 50, "owner": "new-team"},
    )
    assert resp.status_code == 200
    assert resp.json()["volume_min"] == 50
    assert resp.json()["owner"] == "new-team"


@pytest.mark.asyncio
async def test_delete_contract(client: AsyncClient):
    payload = {
        "name": "delete_contract",
        "table_name": "temp",
        "schema_definition": {"columns": {}, "required": []},
    }
    create_resp = await client.post("/api/v1/contracts", json=payload)
    contract_id = create_resp.json()["id"]

    resp = await client.delete(f"/api/v1/contracts/{contract_id}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_validate_contract(client: AsyncClient):
    """Test contract validation endpoint (schema/volume/freshness)."""
    payload = {
        "name": "validate_contract",
        "table_name": "quality_rules",
        "schema_definition": {
            "columns": {"name": "varchar"},
            "required": ["name"],
        },
        "volume_min": 0,
        "volume_max": 1000000,
    }
    create_resp = await client.post("/api/v1/contracts", json=payload)
    contract_id = create_resp.json()["id"]

    resp = await client.post(f"/api/v1/contracts/{contract_id}/validate")
    assert resp.status_code == 200
    data = resp.json()
    assert "passed" in data
    assert "schema_valid" in data
    assert "volume_valid" in data
    assert "freshness_valid" in data


@pytest.mark.asyncio
async def test_validate_contract_not_found(client: AsyncClient):
    resp = await client.post("/api/v1/contracts/00000000-0000-0000-0000-000000000000/validate")
    assert resp.status_code == 404
