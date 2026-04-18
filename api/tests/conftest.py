import os
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# Override DATABASE_URL before any api imports so the lazy engine
# never tries to connect to PostgreSQL during tests.
_TEST_DIR = os.path.dirname(os.path.abspath(__file__))
_TEST_DB_PATH = os.path.join(_TEST_DIR, "test.db")
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TEST_DB_PATH}"

from api.config import get_settings  # noqa: E402
from api.models.base import Base  # noqa: E402
from api.models import (  # noqa: F401, E402
    Pipeline, PipelineRun, IdempotencyLog,
    QualityRule, QualityResult, QuarantineRecord,
    DataContract, ContractValidation,
    DataLineage,
)
from api.main import app  # noqa: E402
from api.utils.database import get_db  # noqa: E402

# Clear cached settings so the env override takes effect
get_settings.cache_clear()

TEST_DATABASE_URL = f"sqlite+aiosqlite:///{_TEST_DB_PATH}"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
test_session_factory = async_sessionmaker(test_engine, expire_on_commit=False)


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with test_session_factory() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
