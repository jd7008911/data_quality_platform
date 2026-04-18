import re
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.quality import QualityRule, QualityResult, QuarantineRecord, RuleType
from api.utils.logging import get_logger
from api.utils.alerting import send_slack_alert

logger = get_logger(__name__)

_IDENTIFIER_RE = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]{0,62}$')


def _validate_identifier(name: str) -> str:
    """Validate that a string is a safe SQL identifier."""
    if not _IDENTIFIER_RE.match(name):
        raise ValueError(f"Invalid SQL identifier: {name!r}")
    return name


def _validate_expression(expr: str) -> str:
    """Basic validation of SQL expressions — block dangerous statements."""
    normalized = expr.strip().upper()
    forbidden = ['DROP', 'DELETE', 'INSERT', 'UPDATE', 'ALTER', 'CREATE', 'TRUNCATE', 'EXEC', 'EXECUTE', '--', ';']
    for token in forbidden:
        if token in normalized:
            raise ValueError(f"Forbidden SQL token in expression: {token!r}")
    return expr


class RuleEngine:
    """Execute data quality rules against tables and record results."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def evaluate_rule(
        self, rule: QualityRule, run_id: Optional[UUID] = None
    ) -> QualityResult:
        logger.info("Evaluating rule", rule_id=str(rule.id), rule_name=rule.name)

        evaluator = self._get_evaluator(rule.rule_type)
        total, failed = await evaluator(rule)
        failure_rate = failed / total if total > 0 else 0.0
        passed = failure_rate <= rule.threshold

        result = QualityResult(
            rule_id=rule.id,
            run_id=run_id,
            passed=passed,
            total_records=total,
            failed_records=failed,
            failure_rate=round(failure_rate, 6),
            executed_at=datetime.now(timezone.utc),
            details={
                "rule_name": rule.name,
                "rule_type": rule.rule_type.value,
                "threshold": rule.threshold,
            },
        )
        self.session.add(result)

        if not passed:
            logger.warning(
                "Quality rule failed",
                rule_id=str(rule.id),
                failure_rate=failure_rate,
            )
            if rule.alert_on_failure:
                await send_slack_alert(
                    f"Quality rule '{rule.name}' failed: "
                    f"{failed}/{total} records ({failure_rate:.1%}) on table '{rule.table_name}'"
                )
            if rule.quarantine_on_failure:
                await self._quarantine_failures(rule, run_id)

        return result

    async def evaluate_all(
        self, table_name: Optional[str] = None, run_id: Optional[UUID] = None
    ) -> list[QualityResult]:
        query = select(QualityRule).where(QualityRule.is_active.is_(True))
        if table_name:
            query = query.where(QualityRule.table_name == table_name)

        stmt_result = await self.session.execute(query)
        rules = stmt_result.scalars().all()

        results = []
        for rule in rules:
            result = await self.evaluate_rule(rule, run_id)
            results.append(result)

        return results

    def _get_evaluator(self, rule_type: RuleType):
        evaluators = {
            RuleType.COMPLETENESS: self._eval_completeness,
            RuleType.UNIQUENESS: self._eval_uniqueness,
            RuleType.VALIDITY: self._eval_validity,
            RuleType.CONSISTENCY: self._eval_consistency,
            RuleType.TIMELINESS: self._eval_timeliness,
            RuleType.ACCURACY: self._eval_accuracy,
            RuleType.CUSTOM: self._eval_custom,
        }
        return evaluators[rule_type]

    async def _eval_completeness(self, rule: QualityRule) -> tuple[int, int]:
        """Check for null/missing values in a column."""
        table = _validate_identifier(rule.table_name)
        column = _validate_identifier(rule.column_name)
        total_q = text(f"SELECT COUNT(*) FROM {table}")  # noqa: S608
        null_q = text(f"SELECT COUNT(*) FROM {table} WHERE {column} IS NULL")  # noqa: S608
        total = (await self.session.execute(total_q)).scalar() or 0
        nulls = (await self.session.execute(null_q)).scalar() or 0
        return total, nulls

    async def _eval_uniqueness(self, rule: QualityRule) -> tuple[int, int]:
        """Check for duplicate values in a column."""
        table = _validate_identifier(rule.table_name)
        column = _validate_identifier(rule.column_name)
        total_q = text(f"SELECT COUNT(*) FROM {table}")  # noqa: S608
        distinct_q = text(f"SELECT COUNT(DISTINCT {column}) FROM {table}")  # noqa: S608
        total = (await self.session.execute(total_q)).scalar() or 0
        distinct = (await self.session.execute(distinct_q)).scalar() or 0
        return total, total - distinct

    async def _eval_validity(self, rule: QualityRule) -> tuple[int, int]:
        """Check values against a custom expression."""
        table = _validate_identifier(rule.table_name)
        expr = _validate_expression(rule.expression)
        total_q = text(f"SELECT COUNT(*) FROM {table}")  # noqa: S608
        invalid_q = text(f"SELECT COUNT(*) FROM {table} WHERE NOT ({expr})")  # noqa: S608
        total = (await self.session.execute(total_q)).scalar() or 0
        invalid = (await self.session.execute(invalid_q)).scalar() or 0
        return total, invalid

    async def _eval_consistency(self, rule: QualityRule) -> tuple[int, int]:
        """Check cross-column or cross-table consistency."""
        table = _validate_identifier(rule.table_name)
        expr = _validate_expression(rule.expression)
        total_q = text(f"SELECT COUNT(*) FROM {table}")  # noqa: S608
        fail_q = text(f"SELECT COUNT(*) FROM {table} WHERE NOT ({expr})")  # noqa: S608
        total = (await self.session.execute(total_q)).scalar() or 0
        failed = (await self.session.execute(fail_q)).scalar() or 0
        return total, failed

    async def _eval_timeliness(self, rule: QualityRule) -> tuple[int, int]:
        """Check data freshness via a timestamp column."""
        table = _validate_identifier(rule.table_name)
        column = _validate_identifier(rule.column_name)
        params = rule.parameters or {}
        max_age_hours = params.get("max_age_hours", 24)
        total_q = text(f"SELECT COUNT(*) FROM {table}")  # noqa: S608
        stale_q = text(
            f"SELECT COUNT(*) FROM {table} "  # noqa: S608
            f"WHERE {column} < NOW() - INTERVAL '{int(max_age_hours)} hours'"
        )
        total = (await self.session.execute(total_q)).scalar() or 0
        stale = (await self.session.execute(stale_q)).scalar() or 0
        return total, stale

    async def _eval_accuracy(self, rule: QualityRule) -> tuple[int, int]:
        """Evaluate accuracy using a custom expression."""
        return await self._eval_validity(rule)

    async def _eval_custom(self, rule: QualityRule) -> tuple[int, int]:
        """Execute an arbitrary SQL expression."""
        expr = _validate_expression(rule.expression)
        result = await self.session.execute(text(expr))
        row = result.one()
        return int(row[0]), int(row[1])

    async def _quarantine_failures(
        self, rule: QualityRule, run_id: Optional[UUID]
    ) -> None:
        """Move failing records to the quarantine table."""
        table = _validate_identifier(rule.table_name)
        expr = _validate_expression(rule.expression)
        q = text(f"SELECT * FROM {table} WHERE NOT ({expr}) LIMIT 1000")  # noqa: S608
        result = await self.session.execute(q)
        rows = result.mappings().all()

        for row in rows:
            record = QuarantineRecord(
                rule_id=rule.id,
                run_id=run_id,
                source_table=table,
                record_data=dict(row),
                failure_reason=f"Failed rule: {rule.name} ({rule.rule_type.value})",
            )
            self.session.add(record)

        logger.info(
            "Quarantined records",
            rule_id=str(rule.id),
            count=len(rows),
        )
