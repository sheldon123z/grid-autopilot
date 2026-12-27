"""ISDP Chat Service - Main Entry Point."""

import os
import signal
import sys
from contextlib import asynccontextmanager
from pathlib import Path

# Clear proxy environment variables that interfere with database connections
for key in ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"]:
    os.environ.pop(key, None)

# ==============================================================================
# Path Configuration (Backward Compatibility Shim)
# ==============================================================================
# In production (Docker), PYTHONPATH is set via environment variable.
# This shim provides backward compatibility for local development without Docker.
if not os.environ.get("PYTHONPATH"):
    _service_dir = Path(__file__).parent.resolve()
    _shared_dir = _service_dir.parents[2] / "shared"
    if str(_shared_dir) not in sys.path:
        sys.path.insert(0, str(_shared_dir))
# ==============================================================================

from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Optional, Union

import uvicorn
from auth.integration_template import setup_service_auth
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .agent import ChatAgentOrchestrator, create_chat_agent_graph
from .api.v1.agent_routes import router as agent_router
from .api.v1.agent_routes import (set_execution_store, set_orchestrator,
                                  stop_orchestrator)
from .api.v1.feedback_routes import router as feedback_router
from .api.v1.file_routes import file_router
from .api.v1.llm_routes import router as llm_router
from .api.v1.metrics_routes import router as metrics_router
from .api.v1.multi_agent_routes import router as multi_agent_router
from .api.v1.multi_agent_routes import set_agent_repo
from .api.v1.project_routes import router as project_router
from .api.v1.ragflow_routes import router as ragflow_router
from .api.v1.routes import router as chat_router
from .api.v1.websocket_routes import router as websocket_router
from .api.v1.websocket_routes import set_notification_manager
from .config import get_settings
from .database.connection import (apply_schema, close_pool, get_pool,
                                  init_pool, pool_stats)
from .executions import PostgresExecutionStore, get_execution_config
from .repositories.agent_repository import AgentRepository
from .repositories.message_repository import MessageRepository
from .repositories.session_repository import SessionRepository
from .services.chat_service import ChatService
from .services.cleanup_scheduler import CleanupScheduler
from .services.dependencies import (set_chat_service, set_feedback_service,
                                    set_llm_client)
from .services.feedback_service import FeedbackService, FeedbackServiceConfig
from .services.llm_client import (LLMEngineClient, UnifiedLLMClient,
                                  create_llm_client)
from .services.notification_manager import NotificationManager
from .services.ragflow_service import close_ragflow_service

_start_time: datetime | None = None
_llm_client: LLMEngineClient | UnifiedLLMClient | None = None
_notification_manager: NotificationManager | None = None
_postgres_execution_store: PostgresExecutionStore | None = None
_cleanup_scheduler: CleanupScheduler | None = None
_orchestrator: ChatAgentOrchestrator | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    global _start_time, _llm_client, _notification_manager, _postgres_execution_store, _cleanup_scheduler, _orchestrator
    settings = get_settings()
    _start_time = datetime.now()

    # SECURITY: Validate configuration for production environment
    # OWASP Reference: A05:2021 - Security Misconfiguration
    print(f"Starting {settings.service_name} in {settings.environment} environment")

    if settings.is_production:
        security_errors = settings.validate_production_security()
        if security_errors:
            for error in security_errors:
                print(f"SECURITY CRITICAL: {error}", file=sys.stderr)
            raise RuntimeError(
                f"SECURITY CRITICAL: Production security validation failed. "
                f"Errors: {'; '.join(security_errors)}"
            )
        print("Production security validation passed")
    else:
        # In development, warn but allow startup
        if not settings.is_jwt_secret_secure:
            print(
                "SECURITY WARNING: JWT_SECRET_KEY is using an insecure default! "
                "This is OK for development but MUST be changed for production.",
                file=sys.stderr,
            )

    # Initialize authentication
    setup_service_auth(app, jwt_secret_key=settings.jwt_secret_key, service_name="isdp-chat")

    pool = await init_pool(settings)
    await apply_schema(settings)

    session_repo = SessionRepository(pool)
    message_repo = MessageRepository(pool)
    agent_repo = AgentRepository(pool)
    set_agent_repo(agent_repo)
    print("AgentRepository configured for multi-agent routes")

    feedback_service = FeedbackService(
        config=FeedbackServiceConfig(
            enabled=settings.feedback.enabled,
            storage_path=settings.feedback.storage_path,
        )
    )

    # Initialize PostgresExecutionStore for durable execution persistence
    exec_config = get_execution_config()
    _postgres_execution_store = PostgresExecutionStore(
        pool=pool,
        config=exec_config,
        retention_days=getattr(settings, "execution_retention_days", 30),
    )

    # Recover stale executions from previous service instance
    recovered = await _postgres_execution_store.recover_stale_executions()
    if recovered > 0:
        print(f"Recovered {recovered} stale executions on startup")

    # Set the execution store for agent routes
    set_execution_store(_postgres_execution_store)
    print("PostgresExecutionStore configured for agent routes")

    # FIX (P0-4): Initialize ChatAgentOrchestrator with proper lifecycle management
    # This enables memory cleanup of stale execution entries
    _orchestrator = create_chat_agent_graph(execution_store=_postgres_execution_store)
    set_orchestrator(_orchestrator)
    await _orchestrator.start()
    print("ChatAgentOrchestrator started with memory cleanup task")

    # Initialize NotificationManager for WebSocket broadcasting
    _notification_manager = NotificationManager(
        pool=pool,
        max_connections_per_user=5,
        channel="execution_updates",
    )
    set_notification_manager(_notification_manager)
    await _notification_manager.start_listening()
    print("WebSocket notification manager started")

    # Initialize cleanup scheduler for expired executions.
    # On startup, recover any stale executions left from a previous crash.
    _cleanup_scheduler = CleanupScheduler(
        cleanup_func=_postgres_execution_store.cleanup_expired_executions,
        interval_hours=24,
        run_at_hour=3,  # Run at 3 AM
        run_immediately=False,
        startup_recovery_func=_postgres_execution_store.recover_stale_executions,
        stale_threshold_minutes=10,
    )
    await _cleanup_scheduler.start()
    print("Execution cleanup scheduler started (daily at 3 AM, stale recovery done)")

    # Create LLM client based on configuration
    # use_unified_llm=True uses the multi-provider UnifiedLLMClient
    # use_unified_llm=False uses the legacy HTTP-based LLMEngineClient
    if settings.use_unified_llm:
        _llm_client = create_llm_client(
            use_unified=True,
            unified_config=settings.llm,
        )
        print(f"Using unified LLM client with provider: {settings.llm.provider.value}")
    else:
        _llm_client = create_llm_client(
            use_unified=False,
            legacy_config=settings.llm_engine,
        )
        print(f"Using legacy LLM client at: {settings.llm_engine.base_url}")

    set_chat_service(ChatService(settings, session_repo, message_repo, _llm_client))
    set_llm_client(_llm_client)
    set_feedback_service(feedback_service)

    yield

    # Shutdown
    # FIX (P0-4): Stop orchestrator cleanup task first
    if _orchestrator:
        await _orchestrator.stop()
        print("ChatAgentOrchestrator stopped")

    if _cleanup_scheduler:
        await _cleanup_scheduler.stop()
        print("Execution cleanup scheduler stopped")

    if _notification_manager:
        await _notification_manager.stop_listening()
        print("WebSocket notification manager stopped")

    if _llm_client:
        await _llm_client.close()

    # Close RAGFlow service
    await close_ragflow_service()
    print("RAGFlow service closed")

    await close_pool()


app = FastAPI(
    title="ISDP Chat Service",
    description="LLM chat orchestration and session management",
    version="1.0.0",
    lifespan=lifespan,
)

# SECURITY FIX (P0-1): Configure CORS with explicit origins instead of wildcard
# OWASP Reference: A05:2021 - Security Misconfiguration
# Wildcard (*) with credentials=True is a security vulnerability
_cors_origins = os.environ.get(
    "CORS_ALLOWED_ORIGINS",
    "http://localhost:3000,http://localhost:5173,http://127.0.0.1:3000,http://127.0.0.1:5173",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in _cors_origins if origin.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)

app.include_router(chat_router)
app.include_router(llm_router)
app.include_router(agent_router, prefix="/api/v1/agent")
app.include_router(multi_agent_router, prefix="/api/v1")
app.include_router(feedback_router)
app.include_router(project_router, prefix="/api/v1")
app.include_router(file_router, prefix="/api/v1")
app.include_router(websocket_router)
app.include_router(ragflow_router, prefix="/api/v1")
app.include_router(metrics_router, prefix="/api/v1")


@app.get("/health")
async def health_check() -> dict:
    result: dict = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "uptime_seconds": (datetime.now() - _start_time).total_seconds() if _start_time else 0,
    }
    db_stats = pool_stats()
    if db_stats:
        result["database"] = db_stats
    if _cleanup_scheduler is not None:
        result["cleanup_scheduler"] = _cleanup_scheduler.get_stats()
    return result


@app.get("/ready")
async def readiness_check() -> dict:
    if _llm_client is None:
        raise HTTPException(status_code=503, detail="Service not ready")
    return {"ready": True}


@app.get("/metrics")
async def metrics() -> dict:
    return {"status": "ok"}


def handle_shutdown(signum: int, frame) -> None:
    print(f"Received signal {signum}, initiating shutdown...")


def main() -> None:
    signal.signal(signal.SIGTERM, handle_shutdown)
    signal.signal(signal.SIGINT, handle_shutdown)

    settings = get_settings()

    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
