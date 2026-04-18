import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_schema_drift_detection(client: AsyncClient):
    payload = {
        "previous_schema": {"id": "integer", "name": "varchar", "email": "varchar"},
        "current_schema": {"id": "integer", "name": "varchar", "phone": "varchar"},
    }
    resp = await client.post("/api/v1/variance/schema-drift", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["has_drift"] is True
    assert "phone" in data["columns_added"]
    assert "email" in data["columns_removed"]


@pytest.mark.asyncio
async def test_no_schema_drift(client: AsyncClient):
    payload = {
        "previous_schema": {"id": "integer", "name": "varchar"},
        "current_schema": {"id": "integer", "name": "varchar"},
    }
    resp = await client.post("/api/v1/variance/schema-drift", json=payload)
    assert resp.status_code == 200
    assert resp.json()["has_drift"] is False


@pytest.mark.asyncio
async def test_volume_anomaly_detected(client: AsyncClient):
    payload = {
        "current_count": 5000,
        "historical_counts": [100, 110, 95, 105, 100],
        "threshold": 0.5,
    }
    resp = await client.post("/api/v1/variance/volume-anomaly", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_anomaly"] is True


@pytest.mark.asyncio
async def test_volume_normal(client: AsyncClient):
    payload = {
        "current_count": 102,
        "historical_counts": [100, 110, 95, 105, 100],
        "threshold": 0.5,
    }
    resp = await client.post("/api/v1/variance/volume-anomaly", json=payload)
    assert resp.status_code == 200
    assert resp.json()["is_anomaly"] is False
