from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.pipeline import Pipeline, PipelineRun, RunStatus
from src.etl.idempotency import check_idempotency, register_idempotency, compute_checksum
from src.utils.logging import get_logger
from src.utils.alerting import send_slack_alert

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

    async def _extract_database(self, config: dict) -> list[dict]:
        query = config.get("query", "")
        if not query:
            raise ValueError("Database source requires a 'query' in config")
        result = await self.session.execute(query)
        return [dict(row._mapping) for row in result]

    async def _extract_api(self, config: dict) -> list[dict]:
        import httpx

        url = config.get("url", "")
        if not url:
            raise ValueError("API source requires a 'url' in config")
        headers = config.get("headers", {})
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=headers, timeout=30.0)
            resp.raise_for_status()
            return resp.json() if isinstance(resp.json(), list) else [resp.json()]

    async def _extract_file(self, config: dict) -> list[dict]:
        import pandas as pd

        path = config.get("path", "")
        if not path:
            raise ValueError("File source requires a 'path' in config")
        file_format = config.get("format", "csv")
        if file_format == "csv":
            df = pd.read_csv(path)
        elif file_format == "json":
            df = pd.read_json(path)
        elif file_format == "parquet":
            df = pd.read_parquet(path)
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
        columns = records[0].keys()
        for record in records:
            cols = ", ".join(columns)
            vals = ", ".join(f":{k}" for k in columns)
            await self.session.execute(
                f"INSERT INTO {table} ({cols}) VALUES ({vals})", record  # noqa: S608
            )
        return len(records)

    async def _load_file(self, config: dict, records: list[dict]) -> int:
        import pandas as pd

        path = config.get("path", "")
        file_format = config.get("format", "csv")
        if not path or not records:
            return 0
        df = pd.DataFrame(records)
        if file_format == "csv":
            df.to_csv(path, index=False)
        elif file_format == "json":
            df.to_json(path, orient="records")
        elif file_format == "parquet":
            df.to_parquet(path, index=False)
        return len(records)
