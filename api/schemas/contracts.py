import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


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
    table_name: Optional[str] = None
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
