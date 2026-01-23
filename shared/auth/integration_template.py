"""
Authentication Integration Template for Grid AutoPilot Services.

This module provides a standardized way to integrate authentication and
multi-tenant support into microservices.

Usage:
    ```python
    from shared.auth.integration_template import setup_service_auth
    from fastapi import FastAPI, Depends
    from shared.auth import get_current_user_with_org, require_permission, TokenData

    app = FastAPI()

    # Setup authentication
    setup_service_auth(app, jwt_secret_key="your-secret-key")

    # Use authentication in routes
    @app.get("/api/v1/protected")
    async def protected_route(
        current_user: TokenData = Depends(get_current_user_with_org)
    ):
        # current_user.organization_id is guaranteed to be set
        return {"user": current_user.username, "org": current_user.organization_id}

    # Use permission-based access control
    @app.post("/api/v1/admin-only")
    async def admin_route(
        current_user: TokenData = Depends(require_permission("admin", "write:admin"))
    ):
        return {"message": "Admin access granted"}
    ```
"""

import logging
from typing import Optional

from fastapi import FastAPI

from .jwt_auth import JWTConfig, get_jwt_auth

logger = logging.getLogger(__name__)


def setup_service_auth(
    app: FastAPI,
    jwt_secret_key: str,
    access_token_expire_minutes: int = 30,
    refresh_token_expire_days: int = 7,
    service_name: Optional[str] = None,
) -> None:
    """
    Setup JWT authentication for a FastAPI service.

    This function initializes the global JWT authentication instance that will
    be used by all authentication dependencies (get_current_user, require_permission, etc.)

    Args:
        app: FastAPI application instance
        jwt_secret_key: Secret key for JWT signing (MUST be same across all services)
        access_token_expire_minutes: Access token expiration time
        refresh_token_expire_days: Refresh token expiration time
        service_name: Service name for logging

    Example:
        ```python
        from fastapi import FastAPI
        from shared.auth.integration_template import setup_service_auth

        app = FastAPI()

        # Initialize authentication
        setup_service_auth(
            app,
            jwt_secret_key="production-secret-key",
            service_name="gmcp-data-ingestion"
        )
        ```
    """
    service_name = service_name or app.title

    # Create JWT config
    config = JWTConfig(
        secret_key=jwt_secret_key,
        access_token_expire_minutes=access_token_expire_minutes,
        refresh_token_expire_days=refresh_token_expire_days,
    )

    # Initialize global JWT auth instance
    get_jwt_auth(config)

    logger.info(
        f"Authentication configured for {service_name} "
        f"(token_expiry={access_token_expire_minutes}min)"
    )


# Authentication Integration Checklist
"""
To integrate authentication into a service:

1. Add JWT secret key to service configuration:
   ```python
   # config.py
   class ServiceSettings(BaseSettings):
       jwt_secret_key: str = Field(
           default="dev-secret-key-change-in-production",
           env="JWT_SECRET_KEY"
       )
   ```

2. Initialize authentication in lifespan:
   ```python
   from shared.auth.integration_template import setup_service_auth

   @asynccontextmanager
   async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
       settings = get_settings()

       # Initialize authentication
       setup_service_auth(
           app,
           jwt_secret_key=settings.jwt_secret_key,
           service_name="your-service-name"
       )

       yield
       # cleanup
   ```

3. Add authentication to API routes:
   ```python
   from fastapi import Depends
   from shared.auth import get_current_user_with_org, require_permission, TokenData

   # Require authentication only
   @app.get("/api/v1/data")
   async def get_data(current_user: TokenData = Depends(get_current_user_with_org)):
       # Use current_user.organization_id for multi-tenant filtering
       data = await repository.get_all(organization_id=current_user.organization_id)
       return data

   # Require specific permissions
   @app.post("/api/v1/data")
   async def create_data(
       data: DataCreate,
       current_user: TokenData = Depends(require_permission("write:data"))
   ):
       return await repository.create(data, current_user.organization_id)

   # Require admin role
   @app.delete("/api/v1/data/{id}")
   async def delete_data(
       id: str,
       current_user: TokenData = Depends(require_permission("admin"))
   ):
       return await repository.delete(id, current_user.organization_id)
   ```

4. Add multi-tenant filtering in repositories:
   ```python
   # In repository methods
   async def get_all(self, organization_id: int | None = None):
       # BaseRepository automatically adds organization_id filter
       return await super().get_all(organization_id=organization_id)
   ```

5. Add tracing/audit logging:
   ```python
   from telemetry import add_span_attribute, add_span_event

   @app.post("/api/v1/critical-operation")
   async def critical_operation(
       current_user: TokenData = Depends(require_permission("admin"))
   ):
       # Add audit context to traces
       add_span_attribute("user_id", current_user.user_id)
       add_span_attribute("organization_id", str(current_user.organization_id))
       add_span_event("critical_operation_executed")

       # perform operation
       return {"status": "success"}
   ```

6. Exclude health/metrics endpoints from authentication:
   ```python
   # Health endpoints should NOT require authentication
   @app.get("/health")
   async def health_check():
       return {"status": "healthy"}

   @app.get("/metrics")
   async def metrics():
       return {"metrics": "..."}
   ```

7. Test authentication integration:
   ```python
   # Test unauthenticated access is rejected
   response = client.get("/api/v1/data")
   assert response.status_code == 401

   # Test authenticated access works
   headers = {"Authorization": f"Bearer {valid_token}"}
   response = client.get("/api/v1/data", headers=headers)
   assert response.status_code == 200

   # Test organization isolation
   response = client.get("/api/v1/data", headers=headers)
   data = response.json()
   # Verify all data belongs to user's organization
   ```

Permission Naming Conventions:
- Format: "action:resource"
- Examples:
  - "read:data" - Read access to data
  - "write:data" - Write access to data
  - "delete:data" - Delete access to data
  - "admin" - Full administrative access
  - "*" - Wildcard (all permissions)

Common Permissions by Service:
- GMCP Services: "read:sensors", "write:sensors", "read:topology", "write:topology"
- ISDP Services: "read:schedules", "write:schedules", "execute:operations"
- FCDS Services: "read:alarms", "write:alarms", "execute:diagnosis"
"""
