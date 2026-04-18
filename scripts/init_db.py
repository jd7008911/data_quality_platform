"""Initialize the database schema."""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.ext.asyncio import create_async_engine
from src.config import get_settings
from src.models.base import Base
from src.models import (  # noqa: F401 — ensure all models are registered
    Pipeline, PipelineRun, IdempotencyLog,
    QualityRule, QualityResult, QuarantineRecord,
    DataContract, ContractValidation,
    DataLineage,
)


async def init_db():
    settings = get_settings()
    engine = create_async_engine(settings.database_url, echo=True)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    print("Database tables created successfully.")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(init_db())
