import os
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from api.config import get_settings

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None

_API_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def _resolve_database_url(url: str) -> str:
    """For SQLite URLs with relative paths, resolve them into api/data/."""
    if url.startswith("sqlite") and ":///" in url and not url.startswith("sqlite+aiosqlite:////"):
        prefix, path = url.rsplit("///", 1)
        if not os.path.isabs(path):
            os.makedirs(_API_DATA_DIR, exist_ok=True)
            path = os.path.join(_API_DATA_DIR, os.path.basename(path))
        return f"{prefix}///{path}"
    return url


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        settings = get_settings()
        db_url = _resolve_database_url(settings.database_url)
        kwargs: dict = {"echo": settings.api_debug}
        # SQLite doesn't support pool_size / max_overflow
        if not db_url.startswith("sqlite"):
            kwargs["pool_size"] = settings.database_pool_size
            kwargs["max_overflow"] = settings.database_max_overflow
        _engine = create_async_engine(db_url, **kwargs)
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(get_engine(), expire_on_commit=False)
    return _session_factory


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
