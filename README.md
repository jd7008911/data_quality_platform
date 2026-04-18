# Data Quality Platform

Enterprise-grade data quality and ETL governance platform built with FastAPI, SQLAlchemy (async), and Pydantic v2. Provides idempotent pipeline execution, configurable quality rules with quarantine, schema drift detection, data contracts with SLA enforcement, and column-level lineage tracking — all exposed through a RESTful API.

---

## Table of Contents

- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [API Reference](#api-reference)
- [Core Modules](#core-modules)
- [Configuration](#configuration)
- [Testing](#testing)
- [Docker Deployment](#docker-deployment)
- [Makefile Targets](#makefile-targets)

---

## Architecture

```
┌─────────────┐     ┌──────────────────────────────────────────┐
│   Client     │────▶│  FastAPI  (src/main.py)                  │
└─────────────┘     │  ├── /api/v1/pipelines                   │
                    │  ├── /api/v1/quality                     │
                    │  ├── /api/v1/contracts                   │
                    │  ├── /api/v1/lineage                     │
                    │  ├── /api/v1/variance                    │
                    │  ├── /health                             │
                    │  └── /metrics  (Prometheus)               │
                    └──────────┬───────────────────────────────┘
                               │
              ┌────────────────┼────────────────┐
              ▼                ▼                ▼
     ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
     │  ETL Engine   │ │ Quality      │ │ Variance     │
     │  runner.py    │ │ engine.py    │ │ detector     │
     │  idempotency  │ │ contracts.py │ │ schema drift │
     └──────┬───────┘ └──────┬───────┘ │ vol anomaly  │
            │                │         └──────────────┘
            ▼                ▼
     ┌─────────────────────────────┐
     │  SQLAlchemy Async ORM       │
     │  (SQLite local / PostgreSQL)│
     └─────────────────────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|------------|
| API Framework | FastAPI 0.115+ with Pydantic v2 |
| ORM | SQLAlchemy 2.0 (async) |
| Local Database | SQLite via `aiosqlite` |
| Production Database | PostgreSQL 15 via `asyncpg` |
| Monitoring | Prometheus + Grafana |
| Migrations | Alembic |
| Alerting | Slack webhooks |
| Data Processing | pandas, NumPy |
| Testing | pytest + pytest-asyncio (25 tests) |

## Project Structure

```
data_quality_platform/
├── src/
│   ├── main.py                  # FastAPI application entry point
│   ├── config.py                # Pydantic settings (env-based)
│   ├── api/
│   │   ├── schemas.py           # Pydantic request/response models
│   │   ├── pipelines.py         # Pipeline CRUD + execution endpoints
│   │   ├── quality.py           # Quality rule management + evaluation
│   │   ├── contracts.py         # Data contract CRUD + validations
│   │   ├── lineage.py           # Lineage tracking + upstream/downstream
│   │   └── variance.py          # Schema drift + volume anomaly detection
│   ├── models/
│   │   ├── base.py              # SQLAlchemy declarative base + mixins
│   │   ├── pipeline.py          # Pipeline, PipelineRun, IdempotencyLog
│   │   ├── quality.py           # QualityRule, QualityResult, Quarantine
│   │   ├── contract.py          # DataContract, ContractValidation
│   │   └── lineage.py           # DataLineage
│   ├── etl/
│   │   ├── runner.py            # Extract → Transform → Load engine
│   │   ├── idempotency.py       # Checksum-based duplicate detection
│   │   └── variance.py          # Schema drift + anomaly detection logic
│   ├── quality/
│   │   ├── engine.py            # Rule evaluation engine (7 rule types)
│   │   └── contracts.py         # Contract validation engine
│   └── utils/
│       ├── database.py          # Async engine + session factory
│       ├── logging.py           # Structured logging (structlog)
│       └── alerting.py          # Slack alert integration
├── tests/
│   ├── conftest.py              # Async fixtures (in-memory SQLite)
│   ├── test_pipelines.py        # Pipeline API tests
│   ├── test_quality.py          # Quality rule + quarantine tests
│   ├── test_contracts.py        # Data contract tests
│   ├── test_lineage.py          # Lineage API tests
│   └── test_variance.py         # Variance detection tests
├── scripts/
│   ├── init_db.py               # Create database tables
│   └── demo.py                  # Seed sample data + display via API
├── migrations/
│   ├── env.py                   # Alembic async migration config
│   └── versions/                # Migration versions
├── docker-compose.yml           # Postgres, API, Prometheus, Grafana
├── Dockerfile                   # Multi-stage build (python:3.11-slim)
├── prometheus.yml               # Prometheus scrape config
├── Makefile                     # Dev workflow automation
├── requirements.txt             # Python dependencies
└── pytest.ini                   # Test configuration
```

## Quick Start

### Prerequisites

- Python 3.10+
- (Optional) Docker & Docker Compose for production-like deployment

### Local Development

```bash
# Install dependencies
make install

# Initialize database (SQLite)
make db-init

# Start API server (http://localhost:8000)
make run

# In another terminal — seed sample data and view
make db-seed
```

### One-liner

```bash
make install && make db-init && make run
```

The API is available at `http://localhost:8000` with interactive Swagger docs at `http://localhost:8000/docs`.

### Verify

```bash
curl http://localhost:8000/health
# {"status":"healthy","version":"1.0.0"}
```

---

## API Reference

All endpoints are prefixed with `/api/v1`. Full interactive documentation is at `/docs` (Swagger UI) or `/redoc`.

### Pipelines `/api/v1/pipelines`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/pipelines` | List all pipelines |
| `POST` | `/pipelines` | Create a pipeline |
| `GET` | `/pipelines/{id}` | Get pipeline by ID |
| `PATCH` | `/pipelines/{id}` | Update pipeline |
| `DELETE` | `/pipelines/{id}` | Delete pipeline |
| `POST` | `/pipelines/{id}/execute` | Execute pipeline with idempotency |
| `GET` | `/pipelines/{id}/runs` | List pipeline runs |
| `GET` | `/pipelines/{id}/runs/{run_id}` | Get specific run |

### Quality Rules `/api/v1/quality`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/quality/rules` | List all rules |
| `POST` | `/quality/rules` | Create a rule |
| `GET` | `/quality/rules/{id}` | Get rule by ID |
| `PATCH` | `/quality/rules/{id}` | Update rule |
| `DELETE` | `/quality/rules/{id}` | Delete rule |
| `POST` | `/quality/rules/{id}/evaluate` | Evaluate single rule |
| `POST` | `/quality/evaluate` | Evaluate all active rules |
| `GET` | `/quality/results` | List evaluation results |
| `GET` | `/quality/quarantine` | List quarantined records |
| `PATCH` | `/quality/quarantine/{id}/resolve` | Resolve quarantine record |

### Data Contracts `/api/v1/contracts`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/contracts` | List all contracts |
| `POST` | `/contracts` | Create a contract |
| `GET` | `/contracts/{id}` | Get contract by ID |
| `PATCH` | `/contracts/{id}` | Update contract |
| `DELETE` | `/contracts/{id}` | Delete contract |
| `GET` | `/contracts/{id}/validations` | List contract validations |

### Data Lineage `/api/v1/lineage`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/lineage` | List all lineage entries |
| `POST` | `/lineage` | Create lineage entry |
| `GET` | `/lineage/upstream/{table}` | Get upstream dependencies |
| `GET` | `/lineage/downstream/{table}` | Get downstream dependents |

### Variance Detection `/api/v1/variance`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/variance/schema-drift` | Detect schema changes between two schemas |
| `POST` | `/variance/volume-anomaly` | Detect row count anomalies vs. history |

### System

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/metrics` | Prometheus metrics |

---

## Core Modules

### ETL Engine (`src/etl/`)

Supports three source types and two destination types:

| Source Type | Configuration |
|-------------|--------------|
| `database` | `{"query": "SELECT ..."}` |
| `api` | `{"url": "https://...", "headers": {...}}` |
| `file` | `{"path": "data/file.csv", "format": "csv\|json\|parquet"}` |

| Destination Type | Configuration |
|------------------|--------------|
| `database` | `{"table": "target_table"}` |
| `file` | `{"path": "data/out.csv", "format": "csv\|json\|parquet"}` |

**Idempotency**: Each pipeline run generates a checksum from the pipeline ID + idempotency key. Duplicate successful runs are skipped automatically.

### Quality Engine (`src/quality/`)

Seven built-in rule types with configurable thresholds:

| Rule Type | What It Evaluates |
|-----------|-------------------|
| `completeness` | Null/missing values in a column |
| `uniqueness` | Duplicate values in a column |
| `validity` | Values against a custom SQL expression |
| `consistency` | Cross-column or cross-table SQL constraints |
| `timeliness` | Data freshness (configurable `max_age_hours`) |
| `accuracy` | Custom expression-based accuracy check |
| `custom` | Arbitrary SQL returning `(total, failed)` counts |

Rules that fail beyond their threshold trigger Slack alerts and optionally quarantine failing records (up to 1,000 rows per evaluation).

### Variance Detection (`src/etl/variance.py`)

| Method | Input | Detection |
|--------|-------|-----------|
| Schema Drift | Two schema dicts | Columns added, removed, or type-changed |
| Volume Anomaly | Current count + historical counts | Flags deviation > threshold (default 50%) |
| Value Anomaly | Current stats + historical stats | Z-score based outlier detection (default > 3σ) |

### Data Contracts (`src/quality/contracts.py`)

Enforce three types of SLAs per table:

- **Schema validation** — column names and types match the contract definition
- **Volume validation** — row count within `[volume_min, volume_max]`
- **Freshness validation** — data updated within `freshness_sla_minutes`

---

## Configuration

All settings are loaded from environment variables (`.env` file supported). Key settings:

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://...` | Database connection string |
| `DATABASE_POOL_SIZE` | `20` | Connection pool size |
| `SLACK_WEBHOOK_URL` | `""` | Slack alerting webhook |
| `DQ_ALERT_THRESHOLD` | `0.1` | Global quality alert threshold |
| `QUARANTINE_RETENTION_DAYS` | `30` | Days to retain quarantined records |
| `PROMETHEUS_ENABLED` | `true` | Enable `/metrics` endpoint |
| `LOG_LEVEL` | `INFO` | Logging level |

For local development, the `.env` uses SQLite (`sqlite+aiosqlite:///./data/app.db`). For production, use PostgreSQL via `asyncpg`.

---

## Testing

```bash
# Run all tests
make test

# Run with coverage
make test-cov
```

25 tests across 5 modules, using an in-memory SQLite backend:

| Module | Tests | Coverage |
|--------|-------|----------|
| `test_pipelines.py` | 7 | CRUD + health check + not-found |
| `test_quality.py` | 6 | Rules CRUD + quarantine listing |
| `test_contracts.py` | 5 | Contracts CRUD |
| `test_lineage.py` | 3 | Lineage CRUD + upstream/downstream |
| `test_variance.py` | 4 | Schema drift + volume anomaly |

---

## Docker Deployment

```bash
# Build and start all services
make docker-build && make docker-up

# View logs
make docker-logs

# Stop
make docker-down
```

Services:

| Service | Port | Purpose |
|---------|------|---------|
| `postgres` | 5432 | PostgreSQL 15 |
| `api` | 8000 | FastAPI application |
| `monitor` | 9091 | Prometheus |
| `grafana` | 3000 | Grafana dashboards (admin/admin) |

---

## Makefile Targets

```bash
make help        # Show all available targets
```

| Target | Description |
|--------|-------------|
| `install` | Create venv and install dependencies |
| `dev` | Install with dev extras (ruff, pre-commit) |
| `test` | Run pytest |
| `test-cov` | Run pytest with coverage report |
| `lint` | Run ruff linter |
| `format` | Auto-format code with ruff |
| `run` | Start API server locally with hot reload |
| `db-init` | Create database tables |
| `db-seed` | Seed sample data via API (requires running server) |
| `db-migrate` | Run Alembic migrations |
| `db-revision` | Create new Alembic migration |
| `docker-up` | Start Docker Compose services |
| `docker-down` | Stop Docker Compose services |
| `docker-build` | Rebuild Docker images |
| `docker-logs` | Tail Docker Compose logs |
| `clean` | Remove build artifacts and caches |