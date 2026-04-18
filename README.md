# Data Quality Platform

Enterprise-grade data quality and ETL governance platform with a Vue.js dashboard. Backend built with FastAPI, SQLAlchemy (async), and Pydantic v2. Frontend built with Vue 3, Vite, and TypeScript. Provides idempotent pipeline execution, configurable quality rules with quarantine, schema drift detection, data contracts with SLA enforcement, and column-level lineage tracking.

---

## Table of Contents

- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [Web UI](#web-ui)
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
│  Vue 3 SPA  │────▶│  Vite Dev Server (:5173)                 │
│  (web/)     │     │  Proxy /api/* ──▶ localhost:8000          │
└─────────────┘     └──────────────────────────────────────────┘
                                       │
┌─────────────┐     ┌──────────────────▼───────────────────────┐
│   Client     │────▶│  FastAPI  (api/main.py)                  │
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
     │  Pipeline     │ │ Rule         │ │ Variance     │
     │  Runner       │ │ Engine       │ │ Detector     │
     │  Idempotency  │ │              │ │ Schema Drift │
     └──────┬───────┘ └──────┬───────┘ │ Vol Anomaly  │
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
| Frontend | Vue 3.5 + Vite 8 + TypeScript + Vue Router |
| API Framework | FastAPI 0.115+ with Pydantic v2 |
| ORM | SQLAlchemy 2.0 (async) |
| Local Database | SQLite via `aiosqlite` |
| Production Database | PostgreSQL 15 via `asyncpg` |
| HTTP Client | Axios |
| Monitoring | Prometheus + Grafana |
| Migrations | Alembic |
| Alerting | Slack webhooks |
| Data Processing | pandas, NumPy |
| Testing | pytest + pytest-asyncio (34 tests) |

## Project Structure

```
data_quality_platform/
├── api/                             # Backend (FastAPI)
│   ├── main.py                      # FastAPI application entry point
│   ├── config.py                    # Pydantic settings (env-based)
│   ├── .env                         # Environment variables
│   ├── routers/                     # HTTP route handlers
│   │   ├── pipelines.py             # Pipeline CRUD + execution endpoints
│   │   ├── quality.py               # Quality rule management + evaluation
│   │   ├── contracts.py             # Data contract CRUD + validations
│   │   ├── lineage.py               # Lineage tracking + upstream/downstream
│   │   └── variance.py              # Schema drift + volume anomaly endpoints
│   ├── schemas/                     # Pydantic request/response models
│   │   ├── pipelines.py             # Pipeline schemas
│   │   ├── quality.py               # Quality rule + result schemas
│   │   ├── contracts.py             # Data contract schemas
│   │   ├── lineage.py               # Lineage schemas
│   │   └── variance.py              # Variance request schemas
│   ├── services/                    # Business logic layer
│   │   ├── pipeline_runner.py       # Extract → Transform → Load engine
│   │   ├── rule_engine.py           # Quality rule evaluation (7 rule types)
│   │   ├── contract_validator.py    # Schema/volume/freshness contract validation
│   │   ├── idempotency.py           # Checksum-based duplicate detection
│   │   └── variance.py              # Schema drift + anomaly detection logic
│   ├── models/                      # SQLAlchemy ORM models
│   │   ├── base.py                  # Declarative base + mixins
│   │   ├── pipeline.py              # Pipeline, PipelineRun, IdempotencyLog
│   │   ├── quality.py               # QualityRule, QualityResult, Quarantine
│   │   ├── contract.py              # DataContract, ContractValidation
│   │   └── lineage.py               # DataLineage
│   ├── utils/                       # Shared utilities
│   │   ├── database.py              # Async engine + session factory
│   │   ├── logging.py               # Structured logging (structlog)
│   │   └── alerting.py              # Slack alert integration
│   ├── tests/                       # Backend tests (34 tests)
│   │   ├── conftest.py              # Async fixtures (in-memory SQLite)
│   │   ├── test_pipelines.py        # Pipeline API tests
│   │   ├── test_quality.py          # Quality rule + template + report tests
│   │   ├── test_contracts.py        # Data contract + validation tests
│   │   ├── test_lineage.py          # Lineage API tests
│   │   └── test_variance.py         # Schema drift + volume + value anomaly tests
│   ├── data/                        # SQLite database (app.db)
│   ├── logs/                        # Application logs
│   ├── Dockerfile                   # API container image
│   ├── docker-compose.yml           # Postgres, API, Prometheus, Grafana
│   ├── Makefile                     # Dev workflow automation
│   ├── prometheus.yml               # Prometheus scrape config
│   └── pytest.ini                   # Test configuration
├── web/                             # Frontend (Vue 3 + TypeScript)
│   ├── index.html                   # HTML entry point
│   ├── vite.config.ts               # Vite config with API proxy
│   ├── tsconfig.json                # TypeScript configuration
│   ├── package.json                 # Node dependencies
│   ├── src/
│   │   ├── main.ts                  # Vue app bootstrap
│   │   ├── App.vue                  # Root layout with sidebar nav
│   │   ├── types.ts                 # TypeScript interfaces for API models
│   │   ├── style.css                # Global dark theme styles
│   │   ├── router/
│   │   │   └── index.ts             # Vue Router (6 routes)
│   │   ├── api/                     # Typed Axios API service layer
│   │   │   ├── client.ts            # Axios instance
│   │   │   ├── pipelines.ts         # Pipeline CRUD + execute + runs
│   │   │   ├── quality.ts           # Rules CRUD + evaluate + quarantine
│   │   │   ├── contracts.ts         # Contract CRUD + validations
│   │   │   ├── lineage.ts           # Lineage list + upstream/downstream
│   │   │   ├── variance.ts          # Schema drift + volume anomaly
│   │   │   └── health.ts            # Health check
│   │   └── views/                   # Page components
│   │       ├── Dashboard.vue        # Stats overview + recent pipelines
│   │       ├── Pipelines.vue        # Pipeline CRUD table + form
│   │       ├── QualityRules.vue     # Quality rules management
│   │       ├── Contracts.vue        # Data contract management
│   │       ├── Lineage.vue          # Lineage graph + lookup
│   │       └── Variance.vue         # Drift + anomaly detection
│   └── public/                      # Static assets
├── requirements.txt                 # Python dependencies
└── README.md
```

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- (Optional) Docker & Docker Compose for production-like deployment

### Backend (API)

```bash
# Create virtual environment
python3 -m venv api/venv
source api/venv/bin/activate
pip install -r requirements.txt

# Start API server (http://localhost:8000)
# Run from project root so `api.*` imports resolve
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

Tables are created automatically on startup — no manual `db-init` needed.

### Frontend (Web)

```bash
cd web

# Install dependencies
npm install

# Start dev server (http://localhost:5173)
npm run dev
```

The Vite dev server proxies `/api/*`, `/health`, and `/metrics` to `http://localhost:8000`.

### One-liner

```bash
source api/venv/bin/activate && uvicorn api.main:app --port 8000 --reload &
cd web && npm install && npm run dev
```

The API is available at `http://localhost:8000` with interactive Swagger docs at `http://localhost:8000/docs`.

### Verify

```bash
curl http://localhost:8000/health
# {"status":"healthy","version":"1.0.0"}
```

---

## Web UI

The Vue 3 frontend (`web/`) provides a dark-themed dashboard with full CRUD for all platform resources.

| Page | Route | Features |
|------|-------|----------|
| Dashboard | `/` | Pipeline/rule/contract/lineage counts, recent pipelines, severity breakdown |
| Pipelines | `/pipelines` | CRUD table with inline create/edit form, status badges |
| Quality Rules | `/quality` | 7 rule types, severity badges, create/edit/delete, 10 rule templates with one-click apply |
| Data Contracts | `/contracts` | JSON schema editor, volume/freshness SLA config, validate button with live results |
| Data Lineage | `/lineage` | Create entries, upstream/downstream table lookup |
| Variance | `/variance` | Interactive schema drift + volume anomaly + Z-score value anomaly detection |

**Tech**: Vue 3.5 + Vite 8 + TypeScript (strict) + Vue Router 4 + Axios. All components use `<script setup lang="ts">` with typed refs and API responses.

**API Proxy**: Vite dev server proxies `/api/*` → `http://localhost:8000` so no CORS issues during development.

**Build**:

```bash
cd web
npm run build    # Type-checks with vue-tsc, then bundles with Vite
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
| `GET` | `/quality/templates` | List 10 built-in rule templates |
| `POST` | `/quality/templates/{name}/apply` | Apply a template to create a rule |
| `GET` | `/quality/reports/summary` | Quality report with window-function rankings |

### Data Contracts `/api/v1/contracts`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/contracts` | List all contracts |
| `POST` | `/contracts` | Create a contract |
| `GET` | `/contracts/{id}` | Get contract by ID |
| `PATCH` | `/contracts/{id}` | Update contract |
| `DELETE` | `/contracts/{id}` | Delete contract |
| `GET` | `/contracts/{id}/validations` | List contract validations |
| `POST` | `/contracts/{id}/validate` | Run live schema/volume/freshness validation |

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
| `POST` | `/variance/value-anomaly` | Z-score based value anomaly detection |

### System

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/metrics` | Prometheus metrics |

---

## Core Modules

### Pipeline Runner (`api/services/pipeline_runner.py`)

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

### Rule Engine (`api/services/rule_engine.py`)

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

### Variance Detection (`api/services/variance.py`)

| Method | Input | Detection |
|--------|-------|-----------|
| Schema Drift | Two schema dicts | Columns added, removed, or type-changed |
| Volume Anomaly | Current count + historical counts | Flags deviation > threshold (default 50%) |
| Value Anomaly | Current stats + historical stats | Z-score based outlier detection (default > 3σ) |

### Data Contracts (`api/models/contract.py`)

Enforce three types of SLAs per table:

- **Schema validation** — column names and types match the contract definition
- **Volume validation** — row count within `[volume_min, volume_max]`
- **Freshness validation** — data updated within `freshness_sla_minutes`

---

## Configuration

All settings are loaded from environment variables (`api/.env` file). Key settings:

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://...` | Database connection string |
| `DATABASE_POOL_SIZE` | `20` | Connection pool size |
| `SLACK_WEBHOOK_URL` | `""` | Slack alerting webhook |
| `DQ_ALERT_THRESHOLD` | `0.1` | Global quality alert threshold |
| `QUARANTINE_RETENTION_DAYS` | `30` | Days to retain quarantined records |
| `PROMETHEUS_ENABLED` | `true` | Enable `/metrics` endpoint |
| `LOG_LEVEL` | `INFO` | Logging level |

For local development, `api/.env` uses SQLite (`sqlite+aiosqlite:///./api/data/app.db`). For production, use PostgreSQL via `asyncpg`.

---

## Testing

```bash
# Run all tests (from project root)
source api/venv/bin/activate
python -m pytest api/tests/ -v

# Run with coverage
python -m pytest api/tests/ --cov=api --cov-report=term-missing
```

34 tests across 5 modules, using an in-memory SQLite backend:

| Module | Tests | Coverage |
|--------|-------|----------|
| `test_pipelines.py` | 7 | CRUD + health check + not-found |
| `test_quality.py` | 12 | Rules CRUD + quarantine + templates + apply + report |
| `test_contracts.py` | 7 | Contracts CRUD + validate + not-found |
| `test_lineage.py` | 3 | Lineage CRUD + upstream/downstream |
| `test_variance.py` | 6 | Schema drift + volume anomaly + value anomaly (Z-score) |

---

## Docker Deployment

```bash
cd api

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

All `make` commands run from inside `api/`:

```bash
cd api && make help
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