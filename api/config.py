import secrets

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://admin:secret@localhost:5432/data_quality"
    database_pool_size: int = 20
    database_max_overflow: int = 40

    # Redis
    redis_url: str = "redis://localhost:6379"
    redis_db: int = 0

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    api_debug: bool = True

    # Alerting
    slack_webhook_url: str = ""
    pagerduty_api_key: str = ""

    # Data Quality
    dq_alert_threshold: float = 0.1
    quarantine_retention_days: int = 30
    idempotency_table: str = "idempotency_log"

    # Logging
    log_level: str = "INFO"
    log_file: str = "api/logs/app.log"

    # Monitoring
    prometheus_enabled: bool = True
    prometheus_port: int = 9090

    model_config = {"env_file": ["api/.env", ".env"], "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
