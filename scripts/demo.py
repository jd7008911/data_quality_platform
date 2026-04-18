"""Seed data via API and display all platform data."""
import asyncio
import httpx

API = "http://localhost:8000/api/v1"


async def seed_and_display():
    async with httpx.AsyncClient(timeout=30) as c:
        # --- Seed Pipelines ---
        pipelines = [
            {
                "name": "customer_ingestion",
                "description": "Ingest customer data from CRM API",
                "source_type": "api",
                "source_config": {"url": "https://crm.example.com/api/customers"},
                "destination_type": "database",
                "destination_config": {"table": "raw_customers"},
                "schedule": "0 */6 * * *",
                "is_idempotent": True,
            },
            {
                "name": "order_etl",
                "description": "Daily order data ETL from CSV export",
                "source_type": "file",
                "source_config": {"path": "data/orders.csv", "format": "csv"},
                "destination_type": "database",
                "destination_config": {"table": "raw_orders"},
                "schedule": "0 2 * * *",
                "is_idempotent": True,
            },
            {
                "name": "product_sync",
                "description": "Sync product catalog from warehouse DB",
                "source_type": "database",
                "source_config": {"query": "SELECT * FROM products"},
                "destination_type": "file",
                "destination_config": {"path": "data/products.parquet", "format": "parquet"},
                "schedule": "0 0 * * *",
                "is_idempotent": False,
            },
        ]
        pipeline_ids = []
        for p in pipelines:
            r = await c.post(f"{API}/pipelines", json=p)
            pipeline_ids.append(r.json()["id"])

        # --- Seed Quality Rules ---
        rules = [
            {
                "name": "customer_email_not_null",
                "description": "Customer email must not be null",
                "rule_type": "completeness",
                "severity": "high",
                "table_name": "raw_customers",
                "column_name": "email",
                "expression": "email IS NOT NULL",
                "threshold": 0.01,
                "alert_on_failure": True,
                "quarantine_on_failure": True,
            },
            {
                "name": "customer_email_unique",
                "description": "Customer email must be unique",
                "rule_type": "uniqueness",
                "severity": "critical",
                "table_name": "raw_customers",
                "column_name": "email",
                "expression": "email IS NOT NULL",
                "threshold": 0.0,
                "alert_on_failure": True,
            },
            {
                "name": "order_amount_positive",
                "description": "Order amount must be positive",
                "rule_type": "validity",
                "severity": "high",
                "table_name": "raw_orders",
                "column_name": "amount",
                "expression": "amount > 0",
                "threshold": 0.005,
                "alert_on_failure": True,
            },
            {
                "name": "order_date_fresh",
                "description": "Order dates must be within 24 hours",
                "rule_type": "timeliness",
                "severity": "medium",
                "table_name": "raw_orders",
                "column_name": "order_date",
                "expression": "order_date >= datetime('now', '-1 day')",
                "parameters": {"max_age_hours": 24},
                "threshold": 0.1,
            },
        ]
        for rule in rules:
            await c.post(f"{API}/quality/rules", json=rule)

        # --- Seed Data Contracts ---
        contracts = [
            {
                "name": "customer_contract",
                "description": "Schema and volume SLA for customer data",
                "table_name": "raw_customers",
                "schema_definition": {
                    "columns": {
                        "id": "integer",
                        "name": "varchar",
                        "email": "varchar",
                        "created_at": "timestamp",
                    },
                    "required": ["id", "name", "email"],
                },
                "volume_min": 100,
                "volume_max": 1000000,
                "freshness_sla_minutes": 360,
                "owner": "data-team",
            },
            {
                "name": "order_contract",
                "description": "Schema and volume SLA for order data",
                "table_name": "raw_orders",
                "schema_definition": {
                    "columns": {
                        "id": "integer",
                        "customer_id": "integer",
                        "amount": "numeric",
                        "order_date": "timestamp",
                    },
                    "required": ["id", "customer_id", "amount"],
                },
                "volume_min": 50,
                "volume_max": 500000,
                "freshness_sla_minutes": 1440,
                "owner": "data-team",
            },
        ]
        for ct in contracts:
            await c.post(f"{API}/contracts", json=ct)

        # --- Seed Lineage ---
        lineage_entries = [
            {
                "pipeline_id": pipeline_ids[0],
                "source_table": "crm_api.customers",
                "source_column": "email",
                "destination_table": "raw_customers",
                "destination_column": "email",
                "transformation": "direct_copy",
            },
            {
                "pipeline_id": pipeline_ids[0],
                "source_table": "crm_api.customers",
                "source_column": "full_name",
                "destination_table": "raw_customers",
                "destination_column": "name",
                "transformation": "TRIM(UPPER(full_name))",
            },
            {
                "pipeline_id": pipeline_ids[1],
                "source_table": "orders.csv",
                "source_column": "total_amount",
                "destination_table": "raw_orders",
                "destination_column": "amount",
                "transformation": "CAST(total_amount AS NUMERIC(12,2))",
            },
        ]
        for ln in lineage_entries:
            await c.post(f"{API}/lineage", json=ln)

        # === DISPLAY ALL DATA ===
        print("=" * 70)
        print("  DATA QUALITY PLATFORM — CURRENT DATA")
        print("=" * 70)

        # Pipelines
        r = await c.get(f"{API}/pipelines")
        data = r.json()
        print(f"\n  PIPELINES ({len(data)})")
        print("-" * 70)
        for p in data:
            print(f"  [{p['status'].upper():>8}] {p['name']}")
            print(f"           Source: {p['source_type']} -> Dest: {p['destination_type']}")
            print(f"           Schedule: {p['schedule'] or 'manual'}  |  Idempotent: {p['is_idempotent']}")
            print(f"           ID: {p['id']}")
            print()

        # Quality Rules
        r = await c.get(f"{API}/quality/rules")
        data = r.json()
        print(f"  QUALITY RULES ({len(data)})")
        print("-" * 70)
        for q in data:
            active = "ACTIVE" if q["is_active"] else "INACTIVE"
            col = q.get("column_name") or "*"
            print(f"  [{q['severity'].upper():>8}] {q['name']}  ({active})")
            print(f"           Type: {q['rule_type']}  |  Table: {q['table_name']}.{col}")
            print(f"           Threshold: {q['threshold']}  |  Alert: {q['alert_on_failure']}  |  Quarantine: {q['quarantine_on_failure']}")
            print()

        # Contracts
        r = await c.get(f"{API}/contracts")
        data = r.json()
        print(f"  DATA CONTRACTS ({len(data)})")
        print("-" * 70)
        for ct in data:
            cols = ct["schema_definition"].get("columns", {})
            col_str = ", ".join(f"{k}:{v}" for k, v in cols.items())
            print(f"  [{ct['status'].upper():>8}] {ct['name']}  (owner: {ct['owner']})")
            print(f"           Table: {ct['table_name']}")
            print(f"           Schema: {col_str}")
            print(f"           Volume: [{ct['volume_min']} - {ct['volume_max']}]  |  Freshness SLA: {ct['freshness_sla_minutes']}min")
            print()

        # Lineage
        r = await c.get(f"{API}/lineage")
        data = r.json()
        print(f"  DATA LINEAGE ({len(data)})")
        print("-" * 70)
        for ln in data:
            src = f"{ln['source_table']}.{ln.get('source_column') or '*'}"
            dst = f"{ln['destination_table']}.{ln.get('destination_column') or '*'}"
            print(f"  {src}  ->  {dst}")
            print(f"           Transform: {ln.get('transformation') or 'none'}")
            print()

        # Variance demo
        print("  VARIANCE DETECTION (live demo)")
        print("-" * 70)
        drift = await c.post(
            f"{API}/variance/schema-drift",
            json={
                "previous_schema": {"id": "integer", "name": "varchar", "email": "varchar"},
                "current_schema": {"id": "integer", "name": "varchar", "email": "varchar", "phone": "varchar"},
            },
        )
        d = drift.json()
        print(f"  Schema Drift:  has_drift={d['has_drift']}")
        print(f"    Added: {d['columns_added']}  |  Removed: {d['columns_removed']}")

        anomaly = await c.post(
            f"{API}/variance/volume-anomaly",
            json={
                "current_count": 5000,
                "historical_counts": [100, 110, 95, 105, 100],
                "threshold": 0.5,
            },
        )
        a = anomaly.json()
        print(f"  Volume Anomaly: is_anomaly={a['is_anomaly']}")
        print(f"    Current: {a['current_count']}  |  Avg: {a['historical_average']}  |  Deviation: {a['deviation_pct']}%")

        print()
        print("=" * 70)
        print("  Server running at: http://localhost:8000")
        print("  Swagger docs:      http://localhost:8000/docs")
        print("=" * 70)


if __name__ == "__main__":
    asyncio.run(seed_and_display())
