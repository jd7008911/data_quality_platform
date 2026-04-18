from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas.pipelines import (
    PipelineCreate,
    PipelineUpdate,
    PipelineResponse,
    PipelineRunResponse,
    PipelineExecuteRequest,
)
from api.models.pipeline import Pipeline, PipelineRun, PipelineStatus, RunStatus
from api.services.pipeline_runner import PipelineRunner
from api.utils.database import get_db

router = APIRouter(prefix="/pipelines", tags=["pipelines"])


@router.get("", response_model=list[PipelineResponse])
async def list_pipelines(
    status: PipelineStatus | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = select(Pipeline)
    if status:
        query = query.where(Pipeline.status == status)
    query = query.offset(skip).limit(limit).order_by(Pipeline.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.post("", response_model=PipelineResponse, status_code=201)
async def create_pipeline(
    payload: PipelineCreate, db: AsyncSession = Depends(get_db)
):
    pipeline = Pipeline(**payload.model_dump())
    db.add(pipeline)
    await db.flush()
    await db.refresh(pipeline)
    return pipeline


@router.get("/{pipeline_id}", response_model=PipelineResponse)
async def get_pipeline(pipeline_id: UUID, db: AsyncSession = Depends(get_db)):
    pipeline = await db.get(Pipeline, pipeline_id)
    if not pipeline:
        raise HTTPException(404, "Pipeline not found")
    return pipeline


@router.patch("/{pipeline_id}", response_model=PipelineResponse)
async def update_pipeline(
    pipeline_id: UUID, payload: PipelineUpdate, db: AsyncSession = Depends(get_db)
):
    pipeline = await db.get(Pipeline, pipeline_id)
    if not pipeline:
        raise HTTPException(404, "Pipeline not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(pipeline, field, value)
    await db.flush()
    await db.refresh(pipeline)
    return pipeline


@router.delete("/{pipeline_id}", status_code=204)
async def delete_pipeline(pipeline_id: UUID, db: AsyncSession = Depends(get_db)):
    pipeline = await db.get(Pipeline, pipeline_id)
    if not pipeline:
        raise HTTPException(404, "Pipeline not found")
    await db.delete(pipeline)


@router.post("/{pipeline_id}/execute", response_model=PipelineRunResponse)
async def execute_pipeline(
    pipeline_id: UUID,
    payload: PipelineExecuteRequest,
    db: AsyncSession = Depends(get_db),
):
    runner = PipelineRunner(db)
    run = await runner.execute(
        pipeline_id,
        data=payload.data,
        idempotency_key=payload.idempotency_key,
    )
    return run


@router.get("/{pipeline_id}/runs", response_model=list[PipelineRunResponse])
async def list_runs(
    pipeline_id: UUID,
    status: RunStatus | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = select(PipelineRun).where(PipelineRun.pipeline_id == pipeline_id)
    if status:
        query = query.where(PipelineRun.status == status)
    query = query.offset(skip).limit(limit).order_by(PipelineRun.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{pipeline_id}/runs/{run_id}", response_model=PipelineRunResponse)
async def get_run(
    pipeline_id: UUID, run_id: UUID, db: AsyncSession = Depends(get_db)
):
    run = await db.get(PipelineRun, run_id)
    if not run or run.pipeline_id != pipeline_id:
        raise HTTPException(404, "Run not found")
    return run
