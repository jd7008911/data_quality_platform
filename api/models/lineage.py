import uuid
from typing import Optional
from sqlalchemy import String, Text, ForeignKey, Index, JSON
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID

from api.models.base import Base, TimestampMixin, UUIDMixin


class DataLineage(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "data_lineage"

    pipeline_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pipelines.id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pipeline_runs.id", ondelete="SET NULL"), nullable=True
    )
    source_table: Mapped[str] = mapped_column(String(255), nullable=False)
    source_column: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    destination_table: Mapped[str] = mapped_column(String(255), nullable=False)
    destination_column: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    transformation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    transformation_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_lineage_pipeline_id", "pipeline_id"),
        Index("ix_lineage_source", "source_table", "source_column"),
        Index("ix_lineage_destination", "destination_table", "destination_column"),
    )
