import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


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
    source_type: Optional[str] = None
    source_config: Optional[dict] = None
    destination_type: Optional[str] = None
    destination_config: Optional[dict] = None
    schedule: Optional[str] = None
    status: Optional[str] = Field(None, pattern=r'^(active|paused|archived)$')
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
