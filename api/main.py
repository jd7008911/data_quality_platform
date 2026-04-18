from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from api.config import get_settings
from api.utils.logging import setup_logging
from api.utils.database import get_engine
from api.models.base import Base
from api.models import (  # noqa: F401 — ensure all models are registered
    Pipeline, PipelineRun, IdempotencyLog,
    QualityRule, QualityResult, QuarantineRecord,
    DataContract, ContractValidation,
    DataLineage,
)
from api.routers.pipelines import router as pipelines_router
from api.routers.quality import router as quality_router
from api.routers.contracts import router as contracts_router
from api.routers.lineage import router as lineage_router
from api.routers.variance import router as variance_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    # Create all tables on startup
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="Data Quality Platform",
    description="Enterprise-grade ETL pipeline platform with idempotency, data quality rules, and API-driven governance.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS – allow Vite dev server and production origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus metrics
if settings.prometheus_enabled:
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")

# Routers
app.include_router(pipelines_router, prefix="/api/v1")
app.include_router(quality_router, prefix="/api/v1")
app.include_router(contracts_router, prefix="/api/v1")
app.include_router(lineage_router, prefix="/api/v1")
app.include_router(variance_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}
