import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.pipeline import Pipeline, PipelineRun, RunStatus
from api.services.idempotency import check_idempotency, register_idempotency, compute_checksum
from api.utils.logging import get_logger
from api.utils.alerting import send_slack_alert

logger = get_logger(__name__)


class PipelineRunner:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def execute(
        self,
        pipeline_id: UUID,
        data: Any = None,
        idempotency_key: Optional[str] = None,
    ) -> PipelineRun:
        pipeline = await self.session.get(Pipeline, pipeline_id)
        if not pipeline:
            raise ValueError(f"Pipeline {pipeline_id} not found")

        # Idempotency check
        if pipeline.is_idempotent and idempotency_key:
            existing = await check_idempotency(self.session, pipeline_id, idempotency_key)
            if existing and existing.status == RunStatus.SUCCESS:
                logger.info(
                    "Skipping duplicate run",
                    pipeline_id=str(pipeline_id),
                    key=idempotency_key,
                )
                run = await self.session.get(PipelineRun, existing.run_id)
                return run

        # Create pipeline run
        run = PipelineRun(
            pipeline_id=pipeline_id,
            status=RunStatus.RUNNING,
            started_at=datetime.now(timezone.utc),
            idempotency_key=idempotency_key,
        )
        self.session.add(run)
        await self.session.flush()

        try:
            rows_processed = await self._process(pipeline, data)

            run.status = RunStatus.SUCCESS
            run.rows_processed = rows_processed
            run.completed_at = datetime.now(timezone.utc)

            if pipeline.is_idempotent and idempotency_key:
                checksum = compute_checksum(data) if data else None
                await register_idempotency(
                    self.session,
                    pipeline_id,
                    run.id,
                    idempotency_key,
                    RunStatus.SUCCESS,
                    checksum,
                )

            logger.info(
                "Pipeline run completed",
                pipeline_id=str(pipeline_id),
                run_id=str(run.id),
                rows=rows_processed,
            )

        except Exception as e:
            run.status = RunStatus.FAILED
            run.error_message = str(e)
            run.completed_at = datetime.now(timezone.utc)

            if pipeline.is_idempotent and idempotency_key:
                await register_idempotency(
                    self.session,
                    pipeline_id,
                    run.id,
                    idempotency_key,
                    RunStatus.FAILED,
                )

            await send_slack_alert(
                f"Pipeline '{pipeline.name}' failed: {e}"
            )
            logger.error(
                "Pipeline run failed",
                pipeline_id=str(pipeline_id),
                run_id=str(run.id),
                error=str(e),
            )

        return run

    async def _process(self, pipeline: Pipeline, data: Any) -> int:
        """Execute the pipeline extract-transform-load steps."""
        extracted = await self._extract(pipeline)
        transformed = await self._transform(pipeline, extracted, data)
        count = await self._load(pipeline, transformed)
        return count

    async def _extract(self, pipeline: Pipeline) -> list[dict]:
        """Extract data from the configured source."""
        source_type = pipeline.source_type
        config = pipeline.source_config

        if source_type == "database":
            return await self._extract_database(config)
        elif source_type == "api":
            return await self._extract_api(config)
        elif source_type == "file":
            return await self._extract_file(config)
        else:
            raise ValueError(f"Unsupported source type: {source_type}")

    @staticmethod
    def _validate_identifier(name: str) -> str:
        """Validate that a string is a safe SQL identifier (table/column name)."""
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]{0,62}$', name):
            raise ValueError(f"Invalid SQL identifier: {name!r}")
        return name

    async def _extract_database(self, config: dict) -> list[dict]:
        table = config.get("table", "")
        columns = config.get("columns", "*")
        if not table:
            raise ValueError("Database source requires a 'table' in config")
        table = self._validate_identifier(table)
        if columns != "*":
            columns = ", ".join(self._validate_identifier(c.strip()) for c in columns.split(","))
        result = await self.session.execute(text(f"SELECT {columns} FROM {table}"))  # noqa: S608
        return [dict(row._mapping) for row in result]

    @staticmethod
    def _validate_url(url: str) -> str:
        """Validate URL to prevent SSRF — only allow https."""
        parsed = urlparse(url)
        if parsed.scheme not in ("https",):
            raise ValueError(f"Only HTTPS URLs are allowed, got: {parsed.scheme!r}")
        if not parsed.hostname:
            raise ValueError("URL must include a hostname")
        # Block private/internal IPs
        import ipaddress
        try:
            ip = ipaddress.ip_address(parsed.hostname)
            if ip.is_private or ip.is_loopback or ip.is_reserved:
                raise ValueError("URLs pointing to private/internal addresses are not allowed")
        except ValueError:
            pass  # hostname is a domain, not an IP — that's fine
        return url

    async def _extract_api(self, config: dict) -> list[dict]:
        import httpx

        url = config.get("url", "")
        if not url:
            raise ValueError("API source requires a 'url' in config")
        url = self._validate_url(url)
        headers = config.get("headers", {})
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=headers, timeout=30.0)
            resp.raise_for_status()
            return resp.json() if isinstance(resp.json(), list) else [resp.json()]

    @staticmethod
    def _validate_path(path_str: str, base_dir: str = "data") -> Path:
        """Validate file path to prevent path traversal."""
        base = Path(base_dir).resolve()
        resolved = (base / path_str).resolve()
        if not str(resolved).startswith(str(base)):
            raise ValueError(f"Path traversal detected: {path_str!r}")
        return resolved

    async def _extract_file(self, config: dict) -> list[dict]:
        import pandas as pd

        path = config.get("path", "")
        if not path:
            raise ValueError("File source requires a 'path' in config")
        resolved = self._validate_path(path)
        file_format = config.get("format", "csv")
        if file_format == "csv":
            df = pd.read_csv(resolved)
        elif file_format == "json":
            df = pd.read_json(resolved)
        elif file_format == "parquet":
            df = pd.read_parquet(resolved)
        else:
            raise ValueError(f"Unsupported file format: {file_format}")
        return df.to_dict(orient="records")

    async def _transform(
        self, pipeline: Pipeline, extracted: list[dict], data: Any
    ) -> list[dict]:
        """Apply transformations. Override in subclasses for custom logic."""
        return extracted

    async def _load(self, pipeline: Pipeline, records: list[dict]) -> int:
        """Load data to the configured destination."""
        dest_type = pipeline.destination_type
        config = pipeline.destination_config

        if dest_type == "database":
            return await self._load_database(config, records)
        elif dest_type == "file":
            return await self._load_file(config, records)
        else:
            raise ValueError(f"Unsupported destination type: {dest_type}")

    async def _load_database(self, config: dict, records: list[dict]) -> int:
        table = config.get("table", "")
        if not table or not records:
            return 0
        table = self._validate_identifier(table)
        columns = [self._validate_identifier(k) for k in records[0].keys()]
        cols = ", ".join(columns)
        vals = ", ".join(f":{k}" for k in columns)
        stmt = text(f"INSERT INTO {table} ({cols}) VALUES ({vals})")  # noqa: S608
        for record in records:
            await self.session.execute(stmt, record)
        return len(records)

    async def _load_file(self, config: dict, records: list[dict]) -> int:
        import pandas as pd

        path = config.get("path", "")
        file_format = config.get("format", "csv")
        if not path or not records:
            return 0
        resolved = self._validate_path(path)
        df = pd.DataFrame(records)
        if file_format == "csv":
            df.to_csv(resolved, index=False)
        elif file_format == "json":
            df.to_json(resolved, orient="records")
        elif file_format == "parquet":
            df.to_parquet(resolved, index=False)
        return len(records)
