"""Application settings.

Every value can be overridden with an environment variable that starts with
``RCA_`` (for example ``RCA_DATABASE_URL``) or with a ``backend/.env`` file.
All default paths are computed relative to this file, so the project works
from any working directory and on any operating system.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

from app import __version__

BACKEND_DIR = Path(__file__).resolve().parents[2]  # .../backend
REPO_ROOT = BACKEND_DIR.parent  # repository root


class Settings(BaseSettings):
    """Typed configuration with safe local-development defaults."""

    model_config = SettingsConfigDict(
        env_prefix="RCA_",
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- application ---
    app_name: str = "Intelligent RCA Platform"
    app_version: str = __version__
    environment: Literal["development", "testing", "production"] = "development"
    debug: bool = False
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"
    # JSON list when set from the environment: RCA_CORS_ORIGINS='["https://example.com"]'
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # --- storage ---
    database_url: str = f"sqlite:///{(REPO_ROOT / 'data' / 'rca.db').as_posix()}"
    seed_on_startup: bool = True
    runs_dir: Path = REPO_ROOT / "runs"

    # --- target system (OpenTelemetry Demo) ---
    # Envoy (frontend-proxy) is the single entry point: shop and /jaeger/ui, /grafana/,
    # /loadgen/, /feature/ (their own container ports are not fixed on the host).
    demo_base_url: str = "http://localhost:8080"
    prometheus_url: str = "http://localhost:9090"
    jaeger_url: str = "http://localhost:8080/jaeger/ui"  # via Envoy; Jaeger has no fixed host port
    # OpenSearch (logs) has no fixed host port: find it with `docker compose port opensearch 9200`.
    opensearch_url: str | None = None
    dependency_timeout_seconds: float = 2.0


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings object (built once)."""
    return Settings()
