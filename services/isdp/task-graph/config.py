"""ISDP Task Graph Service - Configuration.

Configuration management for the task graph service.
"""

import os
from dataclasses import dataclass, field
from functools import lru_cache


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
        db_url: Database connection URL.
        jwt_secret_key: JWT secret key for token verification.
    """

    host: str = "0.0.0.0"
    port: int = 8015
    debug: bool = False
    max_task_depth: int = 10
    max_concurrent_tasks: int = 50
    task_timeout_seconds: int = 3600
    db_url: str = "postgresql://localhost:5432/task_graph"
    jwt_secret_key: str = "dev-secret-key-change-in-production"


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
        db_url=os.getenv(
            "TASK_GRAPH_DB_URL",
            "postgresql://localhost:5432/task_graph"
        ),
        jwt_secret_key=os.getenv("JWT_SECRET_KEY", "dev-secret-key-change-in-production"),
    )
