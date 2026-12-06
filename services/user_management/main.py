"""
User Management Service - Main Application Entry Point
"""

import logging
import uuid
from contextlib import asynccontextmanager
from contextvars import ContextVar
from datetime import datetime

from api import (
    audit_routes,
    auth_routes,
    backup_routes,
    data_catalog_routes,
    data_quality_routes,
    database_routes,
    dataflow_routes,
    metrics_routes,
    org_routes,
    role_routes,
    user_routes,
)
from config import settings
from exceptions import UserManagementException
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from models.schemas import ErrorResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Context variable for correlation ID tracking
correlation_id_var: ContextVar[str] = ContextVar("correlation_id", default="")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    logger.info(f"Starting {settings.SERVICE_NAME} v{settings.VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")

    # SECURITY: Validate configuration for production environment
    # OWASP Reference: A05:2021 - Security Misconfiguration
    # OWASP Reference: A07:2021 - Identification and Authentication Failures
    if settings.is_production:
        # In production, all security checks must pass
        security_errors = settings.validate_production_security()
        if security_errors:
            for error in security_errors:
                logger.critical(f"SECURITY CRITICAL: {error}")
            raise RuntimeError(
                "SECURITY CRITICAL: Production security validation failed. "
                f"Errors: {'; '.join(security_errors)}"
            )
        logger.info("Production security validation passed")
    else:
        # In development/staging, warn about insecure settings but allow startup
        if not settings.is_jwt_secret_secure:
            logger.warning(
                "SECURITY WARNING: JWT_SECRET_KEY is using an insecure default value! "
                "This is acceptable for development but MUST be changed for production. "
                'Generate with: python -c "import secrets; print(secrets.token_urlsafe(64))"'
            )
        if not settings.is_database_url_secure:
            logger.warning(
                "SECURITY WARNING: DATABASE_URL contains a development password! "
                "This is acceptable for local development but MUST be changed for production."
            )

    yield
    # Shutdown
    logger.info(f"Shutting down {settings.SERVICE_NAME}")


# Create FastAPI application
app = FastAPI(
    title="User Management Service",
    description="User management and authentication service with multi-tenant support",
    version=settings.VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan,
)

# Configure CORS - Restricted to specific methods and headers for security
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Accept",
        "Origin",
        "X-Requested-With",
    ],
)


# Correlation ID middleware
@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    """Add correlation ID to all requests for tracking."""
    correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
    correlation_id_var.set(correlation_id)

    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id
    return response


# Security headers middleware (OWASP recommended)
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Add security headers to all responses."""
    response = await call_next(request)

    # Prevent MIME type sniffing
    response.headers["X-Content-Type-Options"] = "nosniff"

    # Prevent clickjacking
    response.headers["X-Frame-Options"] = "DENY"

    # Enable XSS filter
    response.headers["X-XSS-Protection"] = "1; mode=block"

    # Referrer policy
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

    # Content Security Policy
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "font-src 'self'; "
        "frame-ancestors 'none';"
    )

    # Permissions Policy
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

    return response


# Global exception handlers
@app.exception_handler(UserManagementException)
async def user_management_exception_handler(request: Request, exc: UserManagementException):
    """Handle custom user management exceptions."""
    logger.warning(
        f"User management exception: {exc.error_code} - {exc.message}",
        extra={
            "correlation_id": correlation_id_var.get(),
            "error_code": exc.error_code,
            "details": exc.details,
        },
    )
    error_response = ErrorResponse(
        error_code=exc.error_code,
        message=exc.message,
        details=exc.details,
        correlation_id=correlation_id_var.get(),
        timestamp=datetime.utcnow(),
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response.model_dump(mode="json"),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors."""
    logger.error(
        f"Validation error: {exc.errors()}",
        extra={"correlation_id": correlation_id_var.get()},
    )

    # Serialize validation errors safely (convert non-serializable objects to strings)
    serialized_errors = []
    for error in exc.errors():
        safe_error = {
            "type": error.get("type", "unknown"),
            "loc": error.get("loc", []),
            "msg": error.get("msg", "Validation error"),
        }
        # Safely serialize input (may contain non-JSON objects)
        if "input" in error:
            try:
                import json

                json.dumps(error["input"])
                safe_error["input"] = error["input"]
            except (TypeError, ValueError):
                safe_error["input"] = str(error["input"])
        # Safely serialize ctx (may contain exceptions)
        if "ctx" in error:
            ctx = error["ctx"]
            safe_ctx = {}
            for k, v in ctx.items():
                if isinstance(v, Exception):
                    safe_ctx[k] = str(v)
                else:
                    try:
                        import json

                        json.dumps(v)
                        safe_ctx[k] = v
                    except (TypeError, ValueError):
                        safe_ctx[k] = str(v)
            safe_error["ctx"] = safe_ctx
        serialized_errors.append(safe_error)

    error_response = ErrorResponse(
        error_code="VALIDATION_ERROR",
        message="Request validation failed",
        details={"errors": serialized_errors},
        correlation_id=correlation_id_var.get(),
        timestamp=datetime.utcnow(),
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=error_response.model_dump(mode="json"),
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle all unhandled exceptions."""
    logger.error(
        f"Unhandled exception: {str(exc)}",
        exc_info=True,
        extra={"correlation_id": correlation_id_var.get()},
    )
    error_response = ErrorResponse(
        error_code="INTERNAL_ERROR",
        message="Internal server error",
        details={"detail": str(exc) if settings.DEBUG else "An error occurred"},
        correlation_id=correlation_id_var.get(),
        timestamp=datetime.utcnow(),
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response.model_dump(mode="json"),
    )


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all incoming requests."""
    logger.info(f"{request.method} {request.url.path}")
    response = await call_next(request)
    logger.info(f"{request.method} {request.url.path} - {response.status_code}")
    return response


# Register routers
app.include_router(auth_routes.router)
app.include_router(user_routes.router)
app.include_router(role_routes.router)
app.include_router(org_routes.router)
app.include_router(audit_routes.router)
app.include_router(database_routes.router)
app.include_router(metrics_routes.router)
app.include_router(data_catalog_routes.router)
app.include_router(data_quality_routes.router)
app.include_router(backup_routes.router)
app.include_router(dataflow_routes.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": settings.SERVICE_NAME,
        "version": settings.VERSION,
        "status": "healthy",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": settings.SERVICE_NAME,
        "version": settings.VERSION,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info",
    )
