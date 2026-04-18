import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class QualityRuleCreate(BaseModel):
    name: str = Field(..., max_length=255)
    description: Optional[str] = None
    rule_type: str
    severity: str = "medium"
    table_name: str = Field(..., max_length=255)
    column_name: Optional[str] = None
    expression: str
    parameters: Optional[dict] = None
    threshold: float = 0.0
    is_active: bool = True
    alert_on_failure: bool = True
    quarantine_on_failure: bool = False


class QualityRuleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    rule_type: Optional[str] = None
    severity: Optional[str] = None
    table_name: Optional[str] = None
    column_name: Optional[str] = None
    expression: Optional[str] = None
    parameters: Optional[dict] = None
    threshold: Optional[float] = None
    is_active: Optional[bool] = None
    alert_on_failure: Optional[bool] = None
    quarantine_on_failure: Optional[bool] = None


class QualityRuleResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str]
    rule_type: str
    severity: str
    table_name: str
    column_name: Optional[str]
    expression: str
    parameters: Optional[dict]
    threshold: float
    is_active: bool
    alert_on_failure: bool
    quarantine_on_failure: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class QualityResultResponse(BaseModel):
    id: uuid.UUID
    rule_id: uuid.UUID
    run_id: Optional[uuid.UUID]
    passed: bool
    total_records: int
    failed_records: int
    failure_rate: float
    details: Optional[dict]
    executed_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class QuarantineResponse(BaseModel):
    id: uuid.UUID
    rule_id: uuid.UUID
    run_id: Optional[uuid.UUID]
    source_table: str
    record_data: dict
    failure_reason: str
    is_resolved: bool
    resolved_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class RuleTemplateResponse(BaseModel):
    name: str
    description: str
    rule_type: str
    severity: str
    expression: str
    parameters: Optional[dict] = None
    threshold: float
    requires_column: bool


class QualityReportResponse(BaseModel):
    rule_id: uuid.UUID
    rule_name: str
    rule_type: str
    table_name: str
    severity: str
    total_evaluations: int
    passed_count: int
    failed_count: int
    pass_rate_pct: Optional[float] = None
    avg_failure_rate_pct: Optional[float] = None
    worst_failed_records: Optional[int] = None
    last_evaluated: Optional[datetime] = None
    failure_rank: int
