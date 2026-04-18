from api.utils.logging import get_logger

logger = get_logger(__name__)


class VarianceDetector:
    """Detect schema drift and data anomalies between runs."""

    def detect_schema_drift(
        self, previous_schema: dict, current_schema: dict
    ) -> dict:
        added = set(current_schema.keys()) - set(previous_schema.keys())
        removed = set(previous_schema.keys()) - set(current_schema.keys())

        type_changes = {}
        for col in set(current_schema.keys()) & set(previous_schema.keys()):
            if current_schema[col] != previous_schema[col]:
                type_changes[col] = {
                    "previous": previous_schema[col],
                    "current": current_schema[col],
                }

        drift = {
            "has_drift": bool(added or removed or type_changes),
            "columns_added": list(added),
            "columns_removed": list(removed),
            "type_changes": type_changes,
        }

        if drift["has_drift"]:
            logger.warning("Schema drift detected", drift=drift)

        return drift

    def detect_volume_anomaly(
        self,
        current_count: int,
        historical_counts: list[int],
        threshold: float = 0.5,
    ) -> dict:
        if not historical_counts:
            return {
                "is_anomaly": False,
                "current_count": current_count,
                "historical_average": 0,
                "deviation_pct": 0,
                "threshold_pct": round(threshold * 100, 2),
                "reason": "No historical data",
            }

        avg = sum(historical_counts) / len(historical_counts)
        if avg == 0:
            return {
                "is_anomaly": current_count > 0,
                "current_count": current_count,
                "historical_average": 0,
                "deviation_pct": 100.0 if current_count > 0 else 0,
                "threshold_pct": round(threshold * 100, 2),
                "reason": "Historical average is 0",
            }

        deviation = abs(current_count - avg) / avg

        result = {
            "is_anomaly": deviation > threshold,
            "current_count": current_count,
            "historical_average": round(avg, 2),
            "deviation_pct": round(deviation * 100, 2),
            "threshold_pct": round(threshold * 100, 2),
        }

        if result["is_anomaly"]:
            logger.warning("Volume anomaly detected", **result)

        return result

    def detect_value_anomalies(
        self,
        column_name: str,
        current_stats: dict,
        historical_stats: dict,
        threshold: float = 3.0,
    ) -> dict:
        anomalies = []
        for metric in ["mean", "min", "max", "null_pct"]:
            curr = current_stats.get(metric)
            hist = historical_stats.get(metric)
            hist_std = historical_stats.get(f"{metric}_std", 0)
            if curr is not None and hist is not None and hist_std > 0:
                z_score = abs(curr - hist) / hist_std
                if z_score > threshold:
                    anomalies.append({
                        "metric": metric,
                        "current": curr,
                        "historical": hist,
                        "z_score": round(z_score, 2),
                    })

        result = {
            "column": column_name,
            "has_anomalies": len(anomalies) > 0,
            "anomalies": anomalies,
        }

        if result["has_anomalies"]:
            logger.warning("Value anomalies detected", **result)

        return result
