from fastapi import APIRouter

from src.api.schemas import SchemaDriftRequest, VolumeAnomalyRequest
from src.etl.variance import VarianceDetector

router = APIRouter(prefix="/variance", tags=["variance"])
detector = VarianceDetector()


@router.post("/schema-drift")
async def check_schema_drift(payload: SchemaDriftRequest):
    result = detector.detect_schema_drift(
        payload.previous_schema, payload.current_schema
    )
    return result


@router.post("/volume-anomaly")
async def check_volume_anomaly(payload: VolumeAnomalyRequest):
    result = detector.detect_volume_anomaly(
        payload.current_count, payload.historical_counts, payload.threshold
    )
    return result
