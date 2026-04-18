from pydantic import BaseModel


class SchemaDriftRequest(BaseModel):
    previous_schema: dict
    current_schema: dict


class VolumeAnomalyRequest(BaseModel):
    current_count: int
    historical_counts: list[int]
    threshold: float = 0.5
