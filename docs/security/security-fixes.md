# Security Fixes and Recommendations

**Document Version**: 1.0
**Date**: 2026-01-23
**Related Audit**: [Security Audit Report](./security-audit-report.md)

---

## Summary of Findings

This document provides actionable fix recommendations for security issues identified in the user-management service. Issues are prioritized by severity and include code examples for remediation.

### Issue Status Overview

| ID | Severity | Issue | Status | Priority |
|----|----------|-------|--------|----------|
| H1 | HIGH | Insecure Default JWT Secret | Partial Mitigation | P0 |
| M1 | MEDIUM | In-Memory Rate Limiter Fallback | Open | P1 |
| M2 | MEDIUM | Order By Column Not Whitelisted | Open | P2 |
| L1 | LOW | Debug Info in Errors | Mitigated | P3 |
| L2 | LOW | CORS Origins Hardcoded | Open | P3 |

---

## HIGH Severity Fixes

### H1: Insecure Default JWT Secret

**File**: `/services/user-management/config.py`

**Current Issue**:
The JWT_SECRET_KEY has a default insecure value. While a warning is logged and `is_jwt_secret_secure` property exists, the service still starts with the insecure default.

**Current Code**:
```python
JWT_SECRET_KEY: str = "CHANGE_THIS_IN_PRODUCTION_GENERATE_SECURE_KEY"
```

**Recommended Fix**:

Option 1 - Fail startup in non-DEBUG mode:

```python
from pydantic import validator

class Settings(BaseSettings):
    # ... other fields ...

    JWT_SECRET_KEY: str = "CHANGE_THIS_IN_PRODUCTION_GENERATE_SECURE_KEY"
    DEBUG: bool = False

    @validator('JWT_SECRET_KEY')
    def validate_jwt_secret(cls, v, values):
        insecure_defaults = [
            "your-secret-key-change-this-in-production",
            "CHANGE_THIS_IN_PRODUCTION_GENERATE_SECURE_KEY",
            "secret",
            "changeme",
        ]

        # Allow insecure defaults only in DEBUG mode
        debug_mode = values.get('DEBUG', False)

        if v in insecure_defaults:
            if not debug_mode:
                raise ValueError(
                    "CRITICAL: JWT_SECRET_KEY must be set via environment variable in production. "
                    "Generate with: python -c \"import secrets; print(secrets.token_urlsafe(64))\""
                )

        if len(v) < 32:
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters long")

        return v
```

Option 2 - Remove default entirely:

```python
class Settings(BaseSettings):
    # No default - must be provided via environment
    JWT_SECRET_KEY: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )
```

**Deployment Checklist**:
```bash
# Generate secure key
export JWT_SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(64))")

# Add to .env file (DO NOT commit to git)
echo "JWT_SECRET_KEY=$JWT_SECRET_KEY" >> .env

# Verify .env is in .gitignore
grep -q "^\.env$" .gitignore || echo ".env" >> .gitignore
```

---

## MEDIUM Severity Fixes

### M1: In-Memory Rate Limiter Fallback

**File**: `/services/user-management/utils/rate_limit.py`

**Current Issue**:
The rate limiter silently falls back to in-memory implementation when Redis is unavailable, which doesn't work in distributed deployments.

**Current Code**:
```python
def create_rate_limiter() -> BaseRateLimiter:
    redis_url = os.getenv("REDIS_URL")
    if redis_url:
        try:
            return RedisRateLimiter(redis_url)
        except Exception as e:
            logger.error(f"Failed to initialize Redis rate limiter: {e}.")
            return InMemoryRateLimiter()  # Silent fallback
    return InMemoryRateLimiter()
```

**Recommended Fix**:

```python
import os
import logging

logger = logging.getLogger(__name__)

# Environment flag to require Redis in production
REQUIRE_REDIS_RATE_LIMITER = os.getenv("REQUIRE_REDIS_RATE_LIMITER", "false").lower() == "true"


def create_rate_limiter() -> BaseRateLimiter:
    """
    Create appropriate rate limiter based on environment.

    In production, set REQUIRE_REDIS_RATE_LIMITER=true to fail if Redis unavailable.
    """
    redis_url = os.getenv("REDIS_URL")

    if redis_url:
        try:
            limiter = RedisRateLimiter(redis_url)
            logger.info("Redis rate limiter initialized successfully")
            return limiter
        except Exception as e:
            error_msg = f"Failed to initialize Redis rate limiter: {e}"

            if REQUIRE_REDIS_RATE_LIMITER:
                logger.critical(error_msg)
                raise RuntimeError(
                    "Redis is required for rate limiting in production. "
                    "Set REDIS_URL or disable REQUIRE_REDIS_RATE_LIMITER."
                ) from e

            logger.error(f"{error_msg}. Falling back to in-memory rate limiter.")
            return InMemoryRateLimiter()

    # No Redis URL provided
    if REQUIRE_REDIS_RATE_LIMITER:
        raise RuntimeError(
            "REDIS_URL is required when REQUIRE_REDIS_RATE_LIMITER is enabled."
        )

    logger.warning(
        "SECURITY WARNING: Using in-memory rate limiter. "
        "This is NOT suitable for production deployments with multiple instances."
    )
    return InMemoryRateLimiter()


# Add health check method
def get_rate_limiter_status() -> dict:
    """Get rate limiter status for health checks."""
    limiter = rate_limiter
    return {
        "type": "redis" if isinstance(limiter, RedisRateLimiter) else "memory",
        "distributed": isinstance(limiter, RedisRateLimiter),
        "warning": None if isinstance(limiter, RedisRateLimiter)
                   else "In-memory rate limiting is not distributed"
    }
```

**Add to Health Endpoint** (`/main.py`):

```python
from utils.rate_limit import get_rate_limiter_status

@app.get("/health")
async def health_check():
    """Health check endpoint with security status."""
    return {
        "status": "healthy",
        "service": settings.SERVICE_NAME,
        "version": settings.VERSION,
        "security": {
            "jwt_secret_secure": settings.is_jwt_secret_secure,
            "rate_limiter": get_rate_limiter_status(),
        }
    }
```

---

### M2: Order By Column Not Whitelisted

**File**: `/services/user-management/repositories/user_repository.py`

**Current Issue**:
The `order_by` parameter is validated with `hasattr()` which allows ordering by any model attribute, potentially exposing internal fields.

**Current Code**:
```python
if hasattr(User, order_by):
    order_column = getattr(User, order_by)
    query = query.order_by(order_column.desc() if order_desc else order_column.asc())
```

**Recommended Fix**:

```python
# Define allowed columns at class level
ALLOWED_ORDER_COLUMNS = frozenset([
    'created_at',
    'updated_at',
    'username',
    'email',
    'full_name',
    'last_login_at',
])

DEFAULT_ORDER_COLUMN = 'created_at'


async def get_users_paginated(
    self,
    page: int = 1,
    size: int = 20,
    organization_id: int | None = None,
    search: str | None = None,
    is_active: bool | None = None,
    is_locked: bool | None = None,
    order_by: str = "created_at",
    order_desc: bool = True,
) -> tuple[list[User], int]:
    """Get users with pagination and filtering."""
    try:
        # Validate and sanitize order_by parameter
        if order_by not in ALLOWED_ORDER_COLUMNS:
            logger.warning(
                f"Invalid order_by column requested: {order_by}. "
                f"Using default: {DEFAULT_ORDER_COLUMN}"
            )
            order_by = DEFAULT_ORDER_COLUMN

        # Build query...
        query = select(User)

        # ... (existing filter logic) ...

        # Safe ordering with validated column
        order_column = getattr(User, order_by)
        query = query.order_by(
            order_column.desc() if order_desc else order_column.asc()
        )

        # ... (rest of implementation) ...
```

**Also update the API route** (`/api/user_routes.py`):

```python
from typing import Literal

ALLOWED_ORDER_BY = Literal['created_at', 'updated_at', 'username', 'email', 'full_name', 'last_login_at']

@router.get("/cursor", response_model=dict)
async def get_users_cursor(
    cursor: Optional[str] = Query(None, description="Cursor for pagination"),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    order_by: ALLOWED_ORDER_BY = Query("created_at", description="Column to order by"),
    order_desc: bool = Query(True, description="Order descending"),
    current_user: CurrentUser = Depends(require_permission("users:read")),
    db: AsyncSession = Depends(get_db),
):
    """Get users with cursor-based pagination."""
    # FastAPI will validate order_by against the Literal type
    ...
```

---

## LOW Severity Fixes

### L1: Debug Information in Error Responses

**File**: `/services/user-management/main.py`

**Status**: Already mitigated - ensure `DEBUG=False` in production.

**Verification**:
```bash
# Check production deployment
curl http://production-api/nonexistent-endpoint

# Should return:
# {"message": "Internal server error", "detail": "An error occurred"}

# NOT:
# {"message": "Internal server error", "detail": "KeyError: 'some_internal_key'"}
```

---

### L2: CORS Origins Not Environment-Configurable

**File**: `/services/user-management/config.py`

**Current Code**:
```python
CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]
```

**Recommended Fix**:

```python
from pydantic import Field, validator
import os

class Settings(BaseSettings):
    # ... other fields ...

    # CORS origins - can be set via environment variable as comma-separated list
    # Example: CORS_ORIGINS=https://app.example.com,https://admin.example.com
    CORS_ORIGINS: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"]
    )

    @validator('CORS_ORIGINS', pre=True)
    def parse_cors_origins(cls, v):
        """Parse CORS origins from environment variable."""
        if isinstance(v, str):
            # Handle comma-separated string from environment
            return [origin.strip() for origin in v.split(',') if origin.strip()]
        return v

    @validator('CORS_ORIGINS')
    def validate_cors_origins(cls, v, values):
        """Validate CORS origins configuration."""
        debug_mode = values.get('DEBUG', False)

        # Check for wildcard in production
        if '*' in v and not debug_mode:
            raise ValueError(
                "CORS wildcard (*) is not allowed in production. "
                "Specify explicit origins."
            )

        # Warn about localhost in non-debug mode
        localhost_origins = [o for o in v if 'localhost' in o or '127.0.0.1' in o]
        if localhost_origins and not debug_mode:
            import logging
            logging.getLogger(__name__).warning(
                f"CORS includes localhost origins in non-DEBUG mode: {localhost_origins}"
            )

        return v
```

**Usage**:
```bash
# Development (uses defaults)
DEBUG=true python main.py

# Production
export CORS_ORIGINS="https://app.example.com,https://admin.example.com"
export DEBUG=false
python main.py
```

---

## Additional Security Enhancements

### 1. Add HSTS Header

**File**: `/services/user-management/main.py`

```python
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Add security headers to all responses."""
    response = await call_next(request)

    # Existing headers...
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

    # CSP...
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "font-src 'self'; "
        "frame-ancestors 'none';"
    )

    # Permissions Policy...
    response.headers["Permissions-Policy"] = (
        "geolocation=(), microphone=(), camera=()"
    )

    # ADD: HSTS for HTTPS enforcement (only if behind HTTPS proxy)
    if os.getenv("ENABLE_HSTS", "false").lower() == "true":
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains; preload"
        )

    return response
```

---

### 2. Input Length Validation

**File**: `/services/user-management/models/schemas.py`

```python
from pydantic import Field, validator

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=8, max_length=128)

    @validator('username')
    def username_alphanumeric(cls, v):
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError('Username must be alphanumeric with _ or -')
        return v


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=100, regex=r'^[a-zA-Z0-9_-]+$')
    email: EmailStr = Field(..., max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(None, max_length=200)
    phone: str = Field(None, max_length=20, regex=r'^\+?[0-9\s\-()]+$')
```

---

### 3. SQL Query Logging for Security Monitoring

**File**: `/services/user-management/database/connection.py`

```python
import logging
from sqlalchemy import event

logger = logging.getLogger("sqlalchemy.security")

def configure_sql_logging(engine):
    """Configure SQL query logging for security monitoring."""

    @event.listens_for(engine.sync_engine, "before_cursor_execute")
    def log_query(conn, cursor, statement, parameters, context, executemany):
        # Log queries for security monitoring (be careful with sensitive data)
        if logger.isEnabledFor(logging.DEBUG):
            # Truncate long queries
            stmt_preview = statement[:500] + "..." if len(statement) > 500 else statement
            logger.debug(f"SQL: {stmt_preview}")

    @event.listens_for(engine.sync_engine, "handle_error")
    def log_sql_error(exception_context):
        logger.error(f"SQL Error: {exception_context.original_exception}")
```

---

## Testing Security Fixes

After implementing fixes, run the security scan:

```bash
# Run all security scans
./scripts/security-scan.sh --all

# Or individual scans
./scripts/security-scan.sh --deps      # Check dependencies
./scripts/security-scan.sh --sast      # Static analysis
./scripts/security-scan.sh --secrets   # Check for hardcoded secrets
./scripts/security-scan.sh --api       # Test running API

# Run security unit tests
cd services/user-management
pytest tests/test_security.py -v
```

---

## Deployment Checklist

Before production deployment, verify:

- [ ] `JWT_SECRET_KEY` set via environment variable (not default)
- [ ] `REDIS_URL` configured for distributed rate limiting
- [ ] `DEBUG=false` in production
- [ ] `CORS_ORIGINS` set to production domains only
- [ ] `ENABLE_HSTS=true` if behind HTTPS proxy
- [ ] All dependency vulnerability scans pass
- [ ] Security unit tests pass
- [ ] E2E authentication tests pass

---

## References

- [OWASP Top 10 2021](https://owasp.org/Top10/)
- [OWASP API Security Top 10](https://owasp.org/www-project-api-security/)
- [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/)
- [FastAPI Security Documentation](https://fastapi.tiangolo.com/tutorial/security/)
