"""Application configuration using pydantic-settings."""

from functools import lru_cache
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "staging", "sandbox", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]

_CERT_REQS_TRANSLATION = {
    "CERT_NONE": "none",
    "CERT_OPTIONAL": "optional",
    "CERT_REQUIRED": "required",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        populate_by_name=True,
    )

    # Application
    environment: Environment = Field(
        default="development", validation_alias="ENVIRONMENT"
    )
    log_level: LogLevel = Field(default="INFO", validation_alias="LOG_LEVEL")
    base_url: str = Field(
        default="http://localhost:8002",
        validation_alias="BASE_URL",
    )

    # MongoDB — default points at the local compose Mongo published on 27019.
    mongodb_url: str = Field(
        default=(
            "mongodb://root:rootpassword@localhost:27019/"
            "fastapi_service_template?authSource=admin"
        ),
        validation_alias="MONGODB_URL",
    )
    mongodb_db_name: str = Field(
        default="fastapi_service_template",
        validation_alias="MONGODB_DB_NAME",
    )

    # Redis — local compose Redis on host port 6381
    redis_url: str = Field(
        default="redis://localhost:6381/0",
        validation_alias="REDIS_URL",
    )

    @field_validator("redis_url", mode="after")
    @classmethod
    def _normalize_redis_url(cls, value: str) -> str:
        """Translate ``ssl_cert_reqs=CERT_*`` to lowercase forms redis-py accepts."""
        parsed = urlparse(value)
        if not parsed.query:
            return value
        params = parse_qsl(parsed.query, keep_blank_values=True)
        changed = False
        for i, (k, v) in enumerate(params):
            if k == "ssl_cert_reqs" and v in _CERT_REQS_TRANSLATION:
                params[i] = (k, _CERT_REQS_TRANSLATION[v])
                changed = True
        if not changed:
            return value
        return urlunparse(parsed._replace(query=urlencode(params)))

    # RabbitMQ (Celery broker) — local compose RabbitMQ on host port 5673
    rabbitmq_url: str = Field(
        default="amqp://guest:guest@localhost:5673/",
        validation_alias="RABBITMQ_URL",
    )

    # CORS
    cors_allowed_origins: list[str] = Field(
        default=[],
        validation_alias="CORS_ALLOWED_ORIGINS",
    )

    # JWT (local auth)
    jwt_secret: str = Field(default="", validation_alias="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", validation_alias="JWT_ALGORITHM")
    jwt_expire_minutes: int = Field(default=1440, validation_alias="JWT_EXPIRE_MINUTES")

    # Sentry
    sentry_dsn: str | None = Field(default=None, validation_alias="SENTRY_DSN")

    # Rate limiting
    rate_limit_enabled: bool = Field(
        default=False, validation_alias="RATE_LIMIT_ENABLED"
    )
    rate_limit_redis_url: str = Field(
        default="", validation_alias="RATE_LIMIT_REDIS_URL"
    )
    rate_limit_authenticated_read_per_minute: int = Field(
        default=300,
        validation_alias="RATE_LIMIT_AUTHENTICATED_READ_PER_MINUTE",
    )
    rate_limit_authenticated_write_per_minute: int = Field(
        default=60,
        validation_alias="RATE_LIMIT_AUTHENTICATED_WRITE_PER_MINUTE",
    )
    rate_limit_per_ip_per_minute: int = Field(
        default=600,
        validation_alias="RATE_LIMIT_PER_IP_PER_MINUTE",
    )

    # Celery Beat
    beat_sample_interval_seconds: int = Field(
        default=60,
        validation_alias="BEAT_SAMPLE_INTERVAL_SECONDS",
    )

    @property
    def is_development(self) -> bool:
        return self.environment == "development"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def is_internal_env(self) -> bool:
        return self.environment in ("development", "staging")

    @property
    def is_test(self) -> bool:
        """True when running under pytest (set via PYTEST_CURRENT_TEST)."""
        import os

        return bool(os.environ.get("PYTEST_CURRENT_TEST")) or bool(
            os.environ.get("TESTING")
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
