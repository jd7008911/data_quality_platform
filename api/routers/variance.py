from fastapi import APIRouter

from api.schemas.variance import SchemaDriftRequest, SchemaDriftResponse, VolumeAnomalyRequest, VolumeAnomalyResponse
from api.services.variance import VarianceDetector

router = APIRouter(prefix="/variance", tags=["variance"])
detector = VarianceDetector()


@router.post("/schema-drift", response_model=SchemaDriftResponse)
async def check_schema_drift(payload: SchemaDriftRequest):
    result = detector.detect_schema_drift(
        payload.previous_schema, payload.current_schema
    )
    return result


@router.post("/volume-anomaly", response_model=VolumeAnomalyResponse)
async def check_volume_anomaly(payload: VolumeAnomalyRequest):
    result = detector.detect_volume_anomaly(
        payload.current_count, payload.historical_counts, payload.threshold
    )
    return result
