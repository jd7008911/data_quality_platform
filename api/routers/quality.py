from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas.quality import (
    QualityRuleCreate,
    QualityRuleUpdate,
    QualityRuleResponse,
    QualityResultResponse,
    QuarantineResponse,
    RuleTemplateResponse,
    QualityReportResponse,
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


# --- Rule Templates ---
RULE_TEMPLATES = [
    {
        "name": "not_null",
        "description": "Ensure a column contains no NULL values",
        "rule_type": "completeness",
        "severity": "high",
        "expression": "N/A",
        "parameters": {},
        "threshold": 0.0,
        "requires_column": True,
    },
    {
        "name": "unique_values",
        "description": "Ensure all values in a column are unique (no duplicates)",
        "rule_type": "uniqueness",
        "severity": "high",
        "expression": "N/A",
        "parameters": {},
        "threshold": 0.0,
        "requires_column": True,
    },
    {
        "name": "positive_values",
        "description": "Ensure numeric column values are greater than zero",
        "rule_type": "validity",
        "severity": "medium",
        "expression": "{column} > 0",
        "parameters": {},
        "threshold": 0.0,
        "requires_column": True,
    },
    {
        "name": "date_not_future",
        "description": "Ensure date/timestamp column is not in the future",
        "rule_type": "validity",
        "severity": "medium",
        "expression": "{column} <= CURRENT_TIMESTAMP",
        "parameters": {},
        "threshold": 0.0,
        "requires_column": True,
    },
    {
        "name": "referential_integrity",
        "description": "Ensure foreign key column values exist in referenced table",
        "rule_type": "consistency",
        "severity": "critical",
        "expression": "{column} IN (SELECT {ref_column} FROM {ref_table})",
        "parameters": {"ref_table": "", "ref_column": ""},
        "threshold": 0.0,
        "requires_column": True,
    },
    {
        "name": "freshness_24h",
        "description": "Ensure data has been updated within the last 24 hours",
        "rule_type": "timeliness",
        "severity": "high",
        "expression": "N/A",
        "parameters": {"max_age_hours": 24},
        "threshold": 0.0,
        "requires_column": True,
    },
    {
        "name": "row_count_minimum",
        "description": "Ensure table has at least N rows (custom SQL template)",
        "rule_type": "custom",
        "severity": "medium",
        "expression": "SELECT COUNT(*) as total, CASE WHEN COUNT(*) < {min_rows} THEN COUNT(*) ELSE 0 END as failed FROM {table}",
        "parameters": {"min_rows": 1},
        "threshold": 0.0,
        "requires_column": False,
    },
    {
        "name": "value_in_set",
        "description": "Ensure column values are within an allowed set",
        "rule_type": "validity",
        "severity": "medium",
        "expression": "{column} IN ({allowed_values})",
        "parameters": {"allowed_values": "'A','B','C'"},
        "threshold": 0.0,
        "requires_column": True,
    },
    {
        "name": "string_length_range",
        "description": "Ensure string column length is within min/max bounds",
        "rule_type": "validity",
        "severity": "low",
        "expression": "LENGTH({column}) BETWEEN {min_length} AND {max_length}",
        "parameters": {"min_length": 1, "max_length": 255},
        "threshold": 0.0,
        "requires_column": True,
    },
    {
        "name": "cross_column_order",
        "description": "Ensure one column value is less than or equal to another",
        "rule_type": "consistency",
        "severity": "medium",
        "expression": "{column} <= {other_column}",
        "parameters": {"other_column": ""},
        "threshold": 0.0,
        "requires_column": True,
    },
]


@router.get("/templates", response_model=list[RuleTemplateResponse])
async def list_rule_templates():
    """Return available rule templates for creating standardized quality rules."""
    return RULE_TEMPLATES


@router.post("/templates/{template_name}/apply", response_model=QualityRuleResponse, status_code=201)
async def apply_rule_template(
    template_name: str,
    table_name: str = Query(...),
    column_name: str | None = None,
    parameters: dict | None = None,
    threshold: float = 0.0,
    db: AsyncSession = Depends(get_db),
):
    """Create a quality rule from a template with table/column/params substitution."""
    template = next((t for t in RULE_TEMPLATES if t["name"] == template_name), None)
    if not template:
        raise HTTPException(404, f"Template '{template_name}' not found")
    if template["requires_column"] and not column_name:
        raise HTTPException(400, "This template requires a column_name")

    merged_params = {**template.get("parameters", {}), **(parameters or {})}

    expression = template["expression"]
    subs = {"column": column_name or "", "table": table_name, **merged_params}
    for key, val in subs.items():
        expression = expression.replace(f"{{{key}}}", str(val))

    rule = QualityRule(
        name=f"{template_name}_{table_name}_{column_name or 'table'}",
        description=template["description"],
        rule_type=template["rule_type"],
        severity=template["severity"],
        table_name=table_name,
        column_name=column_name,
        expression=expression,
        parameters=merged_params,
        threshold=threshold,
    )
    db.add(rule)
    await db.flush()
    await db.refresh(rule)
    return rule


# --- Reports ---
@router.get("/reports/summary", response_model=list[QualityReportResponse])
async def quality_report_summary(
    table_name: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """
    Standardized quality report with aggregations and window functions.
    Returns per-rule pass/fail trends, running failure rates, and rankings.
    """
    table_filter = ""
    if table_name:
        # Validate identifier to prevent injection
        from api.services.rule_engine import _validate_identifier
        _validate_identifier(table_name)
        table_filter = f"AND qr.table_name = '{table_name}'"

    sql = f"""
        SELECT
            qr.id                                           AS rule_id,
            qr.name                                         AS rule_name,
            qr.rule_type                                    AS rule_type,
            qr.table_name                                   AS table_name,
            qr.severity                                     AS severity,
            COUNT(res.id)                                   AS total_evaluations,
            SUM(CASE WHEN res.passed = 1 THEN 1 ELSE 0 END) AS passed_count,
            SUM(CASE WHEN res.passed = 0 THEN 1 ELSE 0 END) AS failed_count,
            ROUND(
                CAST(SUM(CASE WHEN res.passed = 1 THEN 1 ELSE 0 END) AS FLOAT)
                / NULLIF(COUNT(res.id), 0) * 100, 2
            )                                               AS pass_rate_pct,
            ROUND(AVG(res.failure_rate) * 100, 4)           AS avg_failure_rate_pct,
            MAX(res.failed_records)                         AS worst_failed_records,
            MAX(res.executed_at)                             AS last_evaluated,
            ROW_NUMBER() OVER (
                ORDER BY ROUND(
                    CAST(SUM(CASE WHEN res.passed = 0 THEN 1 ELSE 0 END) AS FLOAT)
                    / NULLIF(COUNT(res.id), 0) * 100, 2
                ) DESC
            )                                               AS failure_rank
        FROM quality_rules qr
        LEFT JOIN quality_results res ON res.rule_id = qr.id
        WHERE qr.is_active = 1 {table_filter}
        GROUP BY qr.id, qr.name, qr.rule_type, qr.table_name, qr.severity
        ORDER BY failure_rank ASC
        LIMIT :limit
    """

    result = await db.execute(text(sql), {"limit": limit})
    rows = result.mappings().all()
    return [dict(r) for r in rows]
