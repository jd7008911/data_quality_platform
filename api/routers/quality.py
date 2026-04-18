from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas.quality import (
    QualityRuleCreate,
    QualityRuleUpdate,
    QualityRuleResponse,
    QualityResultResponse,
    QuarantineResponse,
)
from api.models.quality import QualityRule, QualityResult, QuarantineRecord, RuleType, Severity
from api.services.rule_engine import RuleEngine
from api.utils.database import get_db

router = APIRouter(prefix="/quality", tags=["quality"])


# --- Rules ---
@router.get("/rules", response_model=list[QualityRuleResponse])
async def list_rules(
    table_name: str | None = None,
    rule_type: RuleType | None = None,
    is_active: bool | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = select(QualityRule)
    if table_name:
        query = query.where(QualityRule.table_name == table_name)
    if rule_type:
        query = query.where(QualityRule.rule_type == rule_type)
    if is_active is not None:
        query = query.where(QualityRule.is_active == is_active)
    query = query.offset(skip).limit(limit).order_by(QualityRule.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.post("/rules", response_model=QualityRuleResponse, status_code=201)
async def create_rule(
    payload: QualityRuleCreate, db: AsyncSession = Depends(get_db)
):
    rule = QualityRule(**payload.model_dump())
    db.add(rule)
    await db.flush()
    await db.refresh(rule)
    return rule


@router.get("/rules/{rule_id}", response_model=QualityRuleResponse)
async def get_rule(rule_id: UUID, db: AsyncSession = Depends(get_db)):
    rule = await db.get(QualityRule, rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    return rule


@router.patch("/rules/{rule_id}", response_model=QualityRuleResponse)
async def update_rule(
    rule_id: UUID, payload: QualityRuleUpdate, db: AsyncSession = Depends(get_db)
):
    rule = await db.get(QualityRule, rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(rule, field, value)
    await db.flush()
    await db.refresh(rule)
    return rule


@router.delete("/rules/{rule_id}", status_code=204)
async def delete_rule(rule_id: UUID, db: AsyncSession = Depends(get_db)):
    rule = await db.get(QualityRule, rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    await db.delete(rule)


@router.post("/rules/{rule_id}/evaluate", response_model=QualityResultResponse)
async def evaluate_rule(
    rule_id: UUID,
    run_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
):
    rule = await db.get(QualityRule, rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    engine = RuleEngine(db)
    result = await engine.evaluate_rule(rule, run_id)
    return result


@router.post("/evaluate", response_model=list[QualityResultResponse])
async def evaluate_all(
    table_name: str | None = None,
    run_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
):
    engine = RuleEngine(db)
    results = await engine.evaluate_all(table_name, run_id)
    return results


# --- Results ---
@router.get("/results", response_model=list[QualityResultResponse])
async def list_results(
    rule_id: UUID | None = None,
    passed: bool | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = select(QualityResult)
    if rule_id:
        query = query.where(QualityResult.rule_id == rule_id)
    if passed is not None:
        query = query.where(QualityResult.passed == passed)
    query = query.offset(skip).limit(limit).order_by(QualityResult.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


# --- Quarantine ---
@router.get("/quarantine", response_model=list[QuarantineResponse])
async def list_quarantine(
    source_table: str | None = None,
    is_resolved: bool | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = select(QuarantineRecord)
    if source_table:
        query = query.where(QuarantineRecord.source_table == source_table)
    if is_resolved is not None:
        query = query.where(QuarantineRecord.is_resolved == is_resolved)
    query = query.offset(skip).limit(limit).order_by(QuarantineRecord.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.patch("/quarantine/{record_id}/resolve", response_model=QuarantineResponse)
async def resolve_quarantine(record_id: UUID, db: AsyncSession = Depends(get_db)):
    record = await db.get(QuarantineRecord, record_id)
    if not record:
        raise HTTPException(404, "Quarantine record not found")
    record.is_resolved = True
    record.resolved_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(record)
    return record
