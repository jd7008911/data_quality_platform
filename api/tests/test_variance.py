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


@pytest.mark.asyncio
async def test_value_anomaly_detected(client: AsyncClient):
    payload = {
        "column_name": "amount",
        "current_stats": {"mean": 500, "min": 0, "max": 10000, "null_pct": 0.01},
        "historical_stats": {"mean": 100, "min": 0, "max": 200, "null_pct": 0.02,
                             "mean_std": 10, "min_std": 5, "max_std": 20, "null_pct_std": 0.005},
        "threshold": 3.0,
    }
    resp = await client.post("/api/v1/variance/value-anomaly", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["column"] == "amount"
    assert data["has_anomalies"] is True
    assert len(data["anomalies"]) > 0


@pytest.mark.asyncio
async def test_value_anomaly_normal(client: AsyncClient):
    payload = {
        "column_name": "price",
        "current_stats": {"mean": 101, "min": 5, "max": 205},
        "historical_stats": {"mean": 100, "min": 5, "max": 200,
                             "mean_std": 10, "min_std": 5, "max_std": 20},
        "threshold": 3.0,
    }
    resp = await client.post("/api/v1/variance/value-anomaly", json=payload)
    assert resp.status_code == 200
    assert resp.json()["has_anomalies"] is False
