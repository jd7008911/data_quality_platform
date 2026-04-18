import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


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
