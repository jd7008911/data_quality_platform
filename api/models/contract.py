import uuid
from typing import Optional
from sqlalchemy import String, Text, Boolean, ForeignKey, Index, Enum as SAEnum, JSON
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID
import enum

from api.models.base import Base, TimestampMixin, UUIDMixin


class ContractStatus(str, enum.Enum):
    ACTIVE = "active"
    VIOLATED = "violated"
    DEPRECATED = "deprecated"


class DataContract(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "data_contracts"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    table_name: Mapped[str] = mapped_column(String(255), nullable=False)
    schema_definition: Mapped[dict] = mapped_column(JSON, nullable=False)
    volume_min: Mapped[Optional[int]] = mapped_column(nullable=True)
    volume_max: Mapped[Optional[int]] = mapped_column(nullable=True)
    freshness_sla_minutes: Mapped[Optional[int]] = mapped_column(nullable=True)
    owner: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[ContractStatus] = mapped_column(
        SAEnum(ContractStatus), default=ContractStatus.ACTIVE, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        Index("ix_data_contracts_table", "table_name"),
        Index("ix_data_contracts_status", "status"),
    )


class ContractValidation(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "contract_validations"

    contract_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_contracts.id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pipeline_runs.id", ondelete="SET NULL"), nullable=True
    )
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    schema_valid: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    volume_valid: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    freshness_valid: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    violations: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_contract_validations_contract_id", "contract_id"),
        Index("ix_contract_validations_passed", "passed"),
    )
