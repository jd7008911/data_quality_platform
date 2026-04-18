from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas.lineage import LineageCreate, LineageResponse
from api.models.lineage import DataLineage
from api.utils.database import get_db

router = APIRouter(prefix="/lineage", tags=["lineage"])


@router.get("", response_model=list[LineageResponse])
async def list_lineage(
    pipeline_id: UUID | None = None,
    source_table: str | None = None,
    destination_table: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    query = select(DataLineage)
    if pipeline_id:
        query = query.where(DataLineage.pipeline_id == pipeline_id)
    if source_table:
        query = query.where(DataLineage.source_table == source_table)
    if destination_table:
        query = query.where(DataLineage.destination_table == destination_table)
    query = query.offset(skip).limit(limit).order_by(DataLineage.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.post("", response_model=LineageResponse, status_code=201)
async def create_lineage(
    payload: LineageCreate, db: AsyncSession = Depends(get_db)
):
    lineage = DataLineage(**payload.model_dump())
    db.add(lineage)
    await db.flush()
    await db.refresh(lineage)
    return lineage


@router.get("/upstream/{table_name}", response_model=list[LineageResponse])
async def get_upstream(
    table_name: str,
    column_name: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(DataLineage).where(DataLineage.destination_table == table_name)
    if column_name:
        query = query.where(DataLineage.destination_column == column_name)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/downstream/{table_name}", response_model=list[LineageResponse])
async def get_downstream(
    table_name: str,
    column_name: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(DataLineage).where(DataLineage.source_table == table_name)
    if column_name:
        query = query.where(DataLineage.source_column == column_name)
    result = await db.execute(query)
    return result.scalars().all()
