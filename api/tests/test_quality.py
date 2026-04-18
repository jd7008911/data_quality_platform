import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_quality_rule(client: AsyncClient):
    payload = {
        "name": "test_completeness",
        "rule_type": "completeness",
        "severity": "high",
        "table_name": "test_table",
        "column_name": "email",
        "expression": "email IS NOT NULL",
        "threshold": 0.01,
    }
    resp = await client.post("/api/v1/quality/rules", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "test_completeness"
    assert data["rule_type"] == "completeness"
    assert data["is_active"] is True


@pytest.mark.asyncio
async def test_list_quality_rules(client: AsyncClient):
    payload = {
        "name": "list_rule",
        "rule_type": "uniqueness",
        "table_name": "test_table",
        "column_name": "id",
        "expression": "id IS NOT NULL",
    }
    await client.post("/api/v1/quality/rules", json=payload)

    resp = await client.get("/api/v1/quality/rules")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_get_quality_rule(client: AsyncClient):
    payload = {
        "name": "get_rule",
        "rule_type": "validity",
        "table_name": "orders",
        "expression": "amount > 0",
    }
    create_resp = await client.post("/api/v1/quality/rules", json=payload)
    rule_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/quality/rules/{rule_id}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "get_rule"


@pytest.mark.asyncio
async def test_update_quality_rule(client: AsyncClient):
    payload = {
        "name": "update_rule",
        "rule_type": "completeness",
        "table_name": "test_table",
        "expression": "col IS NOT NULL",
    }
    create_resp = await client.post("/api/v1/quality/rules", json=payload)
    rule_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/quality/rules/{rule_id}",
        json={"threshold": 0.05, "is_active": False},
    )
    assert resp.status_code == 200
    assert resp.json()["threshold"] == 0.05
    assert resp.json()["is_active"] is False


@pytest.mark.asyncio
async def test_delete_quality_rule(client: AsyncClient):
    payload = {
        "name": "delete_rule",
        "rule_type": "completeness",
        "table_name": "test_table",
        "expression": "col IS NOT NULL",
    }
    create_resp = await client.post("/api/v1/quality/rules", json=payload)
    rule_id = create_resp.json()["id"]

    resp = await client.delete(f"/api/v1/quality/rules/{rule_id}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_list_quarantine_records(client: AsyncClient):
    resp = await client.get("/api/v1/quality/quarantine")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_list_rule_templates(client: AsyncClient):
    resp = await client.get("/api/v1/quality/templates")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 5
    names = [t["name"] for t in data]
    assert "not_null" in names
    assert "unique_values" in names
    assert "positive_values" in names


@pytest.mark.asyncio
async def test_apply_rule_template(client: AsyncClient):
    resp = await client.post(
        "/api/v1/quality/templates/not_null/apply",
        params={"table_name": "orders", "column_name": "customer_id"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["rule_type"] == "completeness"
    assert data["table_name"] == "orders"
    assert data["column_name"] == "customer_id"


@pytest.mark.asyncio
async def test_apply_template_missing_column(client: AsyncClient):
    resp = await client.post(
        "/api/v1/quality/templates/not_null/apply",
        params={"table_name": "orders"},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_apply_template_not_found(client: AsyncClient):
    resp = await client.post(
        "/api/v1/quality/templates/nonexistent/apply",
        params={"table_name": "orders", "column_name": "id"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_quality_report_summary(client: AsyncClient):
    # Create a rule first
    payload = {
        "name": "report_rule",
        "rule_type": "completeness",
        "table_name": "test_table",
        "expression": "col IS NOT NULL",
    }
    await client.post("/api/v1/quality/rules", json=payload)

    resp = await client.get("/api/v1/quality/reports/summary")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
