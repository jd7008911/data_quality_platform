import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.pipeline import IdempotencyLog, PipelineRun, RunStatus
from src.utils.logging import get_logger

logger = get_logger(__name__)


def compute_checksum(data: Any) -> str:
    serialized = json.dumps(data, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode()).hexdigest()


async def check_idempotency(
    session: AsyncSession, pipeline_id: UUID, idempotency_key: str
) -> Optional[IdempotencyLog]:
    result = await session.execute(
        select(IdempotencyLog).where(
            IdempotencyLog.pipeline_id == pipeline_id,
            IdempotencyLog.idempotency_key == idempotency_key,
        )
    )
    return result.scalar_one_or_none()


async def register_idempotency(
    session: AsyncSession,
    pipeline_id: UUID,
    run_id: UUID,
    idempotency_key: str,
    status: RunStatus,
    checksum: Optional[str] = None,
) -> IdempotencyLog:
    log_entry = IdempotencyLog(
        pipeline_id=pipeline_id,
        run_id=run_id,
        idempotency_key=idempotency_key,
        status=status,
        checksum=checksum,
    )
    session.add(log_entry)
    await session.flush()
    logger.info(
        "Registered idempotency",
        pipeline_id=str(pipeline_id),
        key=idempotency_key,
        status=status.value,
    )
    return log_entry
