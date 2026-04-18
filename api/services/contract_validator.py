import re
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.contract import DataContract, ContractValidation, ContractStatus
from api.utils.logging import get_logger
from api.utils.alerting import send_slack_alert

logger = get_logger(__name__)

_IDENTIFIER_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]{0,62}$")


def _validate_identifier(name: str) -> str:
    if not _IDENTIFIER_RE.match(name):
        raise ValueError(f"Invalid SQL identifier: {name!r}")
    return name


class ContractValidator:
    """Validate data contracts against actual table state."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def validate(
        self, contract: DataContract, run_id: Optional[UUID] = None
    ) -> ContractValidation:
        logger.info("Validating contract", contract_id=str(contract.id), table=contract.table_name)

        violations = {}
        schema_valid = await self._validate_schema(contract, violations)
        volume_valid = await self._validate_volume(contract, violations)
        freshness_valid = await self._validate_freshness(contract, violations)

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

        # Update contract status based on validation result
        if not passed:
            contract.status = ContractStatus.VIOLATED
            logger.warning(
                "Contract violated",
                contract_id=str(contract.id),
                violations=violations,
            )
            await send_slack_alert(
                f"Contract '{contract.name}' violated on table '{contract.table_name}': "
                f"{', '.join(violations.keys())}"
            )
        elif contract.status == ContractStatus.VIOLATED:
            contract.status = ContractStatus.ACTIVE

        return validation

    async def _validate_schema(self, contract: DataContract, violations: dict) -> bool:
        """Validate current table columns match the contract schema definition."""
        table = _validate_identifier(contract.table_name)
        schema_def = contract.schema_definition
        expected_columns = schema_def.get("columns", {})
        required_columns = schema_def.get("required", [])

        if not expected_columns:
            return True

        try:
            # Use PRAGMA for SQLite, information_schema for PostgreSQL
            try:
                result = await self.session.execute(text(f"PRAGMA table_info({table})"))
                rows = result.fetchall()
                actual_columns = {row[1]: row[2].lower() for row in rows}
            except Exception:
                result = await self.session.execute(
                    text(
                        "SELECT column_name, data_type FROM information_schema.columns "
                        "WHERE table_name = :table"
                    ),
                    {"table": table},
                )
                rows = result.fetchall()
                actual_columns = {row[0]: row[1].lower() for row in rows}
        except Exception as e:
            violations["schema"] = f"Could not inspect table: {e}"
            return False

        schema_issues = []

        # Check required columns exist
        for col in required_columns:
            if col not in actual_columns:
                schema_issues.append(f"Required column '{col}' missing")

        # Check expected columns exist and types match
        for col_name, expected_type in expected_columns.items():
            if col_name not in actual_columns:
                schema_issues.append(f"Expected column '{col_name}' not found")
            elif expected_type and expected_type.lower() not in actual_columns[col_name]:
                schema_issues.append(
                    f"Column '{col_name}' type mismatch: expected '{expected_type}', "
                    f"got '{actual_columns[col_name]}'"
                )

        if schema_issues:
            violations["schema"] = schema_issues
            return False
        return True

    async def _validate_volume(self, contract: DataContract, violations: dict) -> bool:
        """Validate row count is within volume SLA bounds."""
        if contract.volume_min is None and contract.volume_max is None:
            return True

        table = _validate_identifier(contract.table_name)
        try:
            result = await self.session.execute(text(f"SELECT COUNT(*) FROM {table}"))
            count = result.scalar() or 0
        except Exception as e:
            violations["volume"] = f"Could not count rows: {e}"
            return False

        volume_issues = []
        if contract.volume_min is not None and count < contract.volume_min:
            volume_issues.append(
                f"Row count {count} below minimum {contract.volume_min}"
            )
        if contract.volume_max is not None and count > contract.volume_max:
            volume_issues.append(
                f"Row count {count} above maximum {contract.volume_max}"
            )

        if volume_issues:
            violations["volume"] = volume_issues
            return False
        return True

    async def _validate_freshness(self, contract: DataContract, violations: dict) -> bool:
        """Validate data freshness via the most recent updated_at timestamp."""
        if not contract.freshness_sla_minutes:
            return True

        table = _validate_identifier(contract.table_name)
        try:
            result = await self.session.execute(
                text(f"SELECT MAX(updated_at) FROM {table}")
            )
            latest = result.scalar()
        except Exception:
            # Table may not have updated_at — skip freshness check
            violations["freshness"] = "Table has no 'updated_at' column"
            return False

        if latest is None:
            violations["freshness"] = "No rows in table"
            return False

        if isinstance(latest, str):
            latest = datetime.fromisoformat(latest)

        now = datetime.now(timezone.utc)
        if latest.tzinfo is None:
            latest = latest.replace(tzinfo=timezone.utc)

        age_minutes = (now - latest).total_seconds() / 60
        if age_minutes > contract.freshness_sla_minutes:
            violations["freshness"] = (
                f"Data is {age_minutes:.0f} min old, SLA is {contract.freshness_sla_minutes} min"
            )
            return False
        return True
