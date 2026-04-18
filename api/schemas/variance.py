from typing import Optional

from pydantic import BaseModel


class SchemaDriftRequest(BaseModel):
    previous_schema: dict
    current_schema: dict


class SchemaDriftResponse(BaseModel):
    has_drift: bool
    columns_added: list[str]
    columns_removed: list[str]
    type_changes: dict


class VolumeAnomalyRequest(BaseModel):
    current_count: int
    historical_counts: list[int]
    threshold: float = 0.5


class VolumeAnomalyResponse(BaseModel):
    is_anomaly: bool
    current_count: int
    historical_average: float
    deviation_pct: float
    threshold_pct: float
    reason: Optional[str] = None
