"""ISDP Task Graph Service - Configuration.

Configuration management for the task graph service.
"""

import os
from dataclasses import dataclass
from functools import lru_cache


def _convert_database_url(url: str) -> str:
    """Convert database URL to use asyncpg driver."""
    if not url:
        return url
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgresql://") and "+asyncpg" not in url:
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


def _get_database_url() -> str:
    """Get DATABASE_URL from environment with asyncpg conversion."""
    # Check DATABASE_URL first (12-factor standard), then service-specific
    env_url = os.environ.get("DATABASE_URL") or os.environ.get("TASK_GRAPH_DB_URL")
    if env_url:
        return _convert_database_url(env_url)
    return "postgresql+asyncpg://grid_user:DEV_ONLY_PASSWORD@localhost:5432/grid_autopilot"


@dataclass
class ServiceConfig:
    """Service configuration.

    Attributes:
        host: Service host address.
        port: Service port number.
        debug: Enable debug mode.
        max_task_depth: Maximum depth of task hierarchy.
        max_concurrent_tasks: Maximum concurrent task executions.
        task_timeout_seconds: Default task execution timeout.
        db_url: Database connection URL (supports DATABASE_URL env var).
        jwt_secret_key: JWT secret key for token verification.
    """

    host: str = "0.0.0.0"
    port: int = 8015
    debug: bool = False
    max_task_depth: int = 10
    max_concurrent_tasks: int = 50
    task_timeout_seconds: int = 3600
    db_url: str = "postgresql+asyncpg://grid_user:DEV_ONLY_PASSWORD@localhost:5432/grid_autopilot"
    jwt_secret_key: str = "DEV_ONLY_INSECURE_KEY_DO_NOT_USE_IN_PRODUCTION"


@lru_cache
def get_config() -> ServiceConfig:
    """Get service configuration from environment.

    Returns:
        ServiceConfig instance populated from environment variables.
    """
    return ServiceConfig(
        host=os.getenv("TASK_GRAPH_HOST", "0.0.0.0"),
        port=int(os.getenv("TASK_GRAPH_PORT", "8015")),
        debug=os.getenv("TASK_GRAPH_DEBUG", "false").lower() == "true",
        max_task_depth=int(os.getenv("TASK_GRAPH_MAX_DEPTH", "10")),
        max_concurrent_tasks=int(os.getenv("TASK_GRAPH_MAX_CONCURRENT", "50")),
        task_timeout_seconds=int(os.getenv("TASK_GRAPH_TIMEOUT", "3600")),
        db_url=_get_database_url(),
        jwt_secret_key=os.getenv(
            "JWT_SECRET_KEY", "DEV_ONLY_INSECURE_KEY_DO_NOT_USE_IN_PRODUCTION"
        ),
    )
