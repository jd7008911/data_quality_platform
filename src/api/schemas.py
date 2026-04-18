import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# --- Pipeline Schemas ---
class PipelineCreate(BaseModel):
    name: str = Field(..., max_length=255)
    description: Optional[str] = None
    source_type: str = Field(..., max_length=50)
    source_config: dict = Field(default_factory=dict)
    destination_type: str = Field(..., max_length=50)
    destination_config: dict = Field(default_factory=dict)
    schedule: Optional[str] = None
    is_idempotent: bool = True


class PipelineUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    source_config: Optional[dict] = None
    destination_config: Optional[dict] = None
    schedule: Optional[str] = None
    status: Optional[str] = None
    is_idempotent: Optional[bool] = None


class PipelineResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str]
    source_type: str
    source_config: dict
    destination_type: str
    destination_config: dict
    schedule: Optional[str]
    status: str
    is_idempotent: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PipelineRunResponse(BaseModel):
    id: uuid.UUID
    pipeline_id: uuid.UUID
    status: str
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    rows_processed: int
    rows_failed: int
    error_message: Optional[str]
    idempotency_key: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class PipelineExecuteRequest(BaseModel):
    idempotency_key: Optional[str] = None
    data: Optional[dict] = None


# --- Quality Rule Schemas ---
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
    severity: Optional[str] = None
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


# --- Data Contract Schemas ---
class DataContractCreate(BaseModel):
    name: str = Field(..., max_length=255)
    description: Optional[str] = None
    table_name: str = Field(..., max_length=255)
    schema_definition: dict
    volume_min: Optional[int] = None
    volume_max: Optional[int] = None
    freshness_sla_minutes: Optional[int] = None
    owner: Optional[str] = None


class DataContractUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    schema_definition: Optional[dict] = None
    volume_min: Optional[int] = None
    volume_max: Optional[int] = None
    freshness_sla_minutes: Optional[int] = None
    owner: Optional[str] = None
    is_active: Optional[bool] = None


class DataContractResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str]
    table_name: str
    schema_definition: dict
    volume_min: Optional[int]
    volume_max: Optional[int]
    freshness_sla_minutes: Optional[int]
    owner: Optional[str]
    status: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ContractValidationResponse(BaseModel):
    id: uuid.UUID
    contract_id: uuid.UUID
    run_id: Optional[uuid.UUID]
    passed: bool
    schema_valid: bool
    volume_valid: bool
    freshness_valid: bool
    violations: Optional[dict]
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Lineage Schemas ---
class LineageCreate(BaseModel):
    pipeline_id: uuid.UUID
    run_id: Optional[uuid.UUID] = None
    source_table: str = Field(..., max_length=255)
    source_column: Optional[str] = None
    destination_table: str = Field(..., max_length=255)
    destination_column: Optional[str] = None
    transformation: Optional[str] = None
    transformation_metadata: Optional[dict] = None


class LineageResponse(BaseModel):
    id: uuid.UUID
    pipeline_id: uuid.UUID
    run_id: Optional[uuid.UUID]
    source_table: str
    source_column: Optional[str]
    destination_table: str
    destination_column: Optional[str]
    transformation: Optional[str]
    transformation_metadata: Optional[dict]
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Variance Schemas ---
class SchemaDriftRequest(BaseModel):
    previous_schema: dict
    current_schema: dict


class VolumeAnomalyRequest(BaseModel):
    current_count: int
    historical_counts: list[int]
    threshold: float = 0.5
