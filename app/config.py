from __future__ import annotations

import os
from dataclasses import dataclass


def _csv(name: str, default: str) -> tuple[str, ...]:
    return tuple(item.strip() for item in os.getenv(name, default).split(",") if item.strip())


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "Enterprise MCP Gateway and AI Tool Registry")
    environment: str = os.getenv("ENVIRONMENT", "development")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./gateway.db")
    jwt_secret: str = os.getenv("JWT_SECRET", "change-this-demo-secret")
    jwt_exp_minutes: int = int(os.getenv("JWT_EXP_MINUTES", "60"))
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    redis_enabled: bool = os.getenv("REDIS_ENABLED", "false").lower() == "true"
    otel_enabled: bool = os.getenv("OTEL_ENABLED", "false").lower() == "true"
    otel_exporter_endpoint: str = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
    external_http_allowlist: tuple[str, ...] = _csv(
        "EXTERNAL_HTTP_ALLOWLIST", "jsonplaceholder.typicode.com,httpbin.org"
    )


settings = Settings()
