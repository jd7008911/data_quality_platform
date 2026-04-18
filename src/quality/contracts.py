from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.contract import DataContract, ContractValidation, ContractStatus
from src.utils.logging import get_logger
from src.utils.alerting import send_slack_alert

logger = get_logger(__name__)


class ContractValidator:
    """Validate data contracts (schema, volume, freshness SLAs)."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def validate(
        self,
        contract: DataContract,
        actual_schema: dict,
        actual_count: int,
        last_updated: Optional[datetime] = None,
        run_id: Optional[UUID] = None,
    ) -> ContractValidation:
        violations = {}

        schema_valid = self._validate_schema(
            contract.schema_definition, actual_schema, violations
        )
        volume_valid = self._validate_volume(
            contract.volume_min, contract.volume_max, actual_count, violations
        )
        freshness_valid = self._validate_freshness(
            contract.freshness_sla_minutes, last_updated, violations
        )

        passed = schema_valid and volume_valid and freshness_valid

        validation = ContractValidation(
            contract_id=contract.id,
            run_id=run_id,
            passed=passed,
            schema_valid=schema_valid,
            volume_valid=volume_valid,
            freshness_valid=freshness_valid,
            violations=violations if violations else None,
        )
        self.session.add(validation)

        if not passed:
            contract.status = ContractStatus.VIOLATED
            await send_slack_alert(
                f"Data contract '{contract.name}' violated: {violations}"
            )
            logger.warning(
                "Contract violation",
                contract_id=str(contract.id),
                violations=violations,
            )

        return validation

    async def validate_all(
        self,
        table_schemas: dict[str, dict],
        table_counts: dict[str, int],
        table_freshness: dict[str, Optional[datetime]],
        run_id: Optional[UUID] = None,
    ) -> list[ContractValidation]:
        contracts_result = await self.session.execute(
            select(DataContract).where(DataContract.is_active.is_(True))
        )
        contracts = contracts_result.scalars().all()

        results = []
        for contract in contracts:
            schema = table_schemas.get(contract.table_name, {})
            count = table_counts.get(contract.table_name, 0)
            freshness = table_freshness.get(contract.table_name)
            result = await self.validate(
                contract, schema, count, freshness, run_id
            )
            results.append(result)

        return results

    def _validate_schema(
        self, expected: dict, actual: dict, violations: dict
    ) -> bool:
        expected_cols = set(expected.get("columns", {}).keys())
        actual_cols = set(actual.keys())

        required = set(expected.get("required", []))
        missing_required = required - actual_cols
        extra_cols = actual_cols - expected_cols

        type_mismatches = {}
        for col, expected_type in expected.get("columns", {}).items():
            if col in actual and actual[col] != expected_type:
                type_mismatches[col] = {
                    "expected": expected_type,
                    "actual": actual[col],
                }

        valid = not missing_required and not type_mismatches
        if not valid:
            violations["schema"] = {
                "missing_required": list(missing_required),
                "type_mismatches": type_mismatches,
                "extra_columns": list(extra_cols),
            }
        return valid

    def _validate_volume(
        self,
        vol_min: Optional[int],
        vol_max: Optional[int],
        actual: int,
        violations: dict,
    ) -> bool:
        valid = True
        msgs = []
        if vol_min is not None and actual < vol_min:
            msgs.append(f"Count {actual} below minimum {vol_min}")
            valid = False
        if vol_max is not None and actual > vol_max:
            msgs.append(f"Count {actual} above maximum {vol_max}")
            valid = False
        if not valid:
            violations["volume"] = msgs
        return valid

    def _validate_freshness(
        self,
        sla_minutes: Optional[int],
        last_updated: Optional[datetime],
        violations: dict,
    ) -> bool:
        if sla_minutes is None or last_updated is None:
            return True
        age_minutes = (datetime.now(timezone.utc) - last_updated).total_seconds() / 60
        if age_minutes > sla_minutes:
            violations["freshness"] = {
                "sla_minutes": sla_minutes,
                "actual_minutes": round(age_minutes, 1),
            }
            return False
        return True
