"""
Authentication and authorization system for Grid AutoPilot.

Features:
- JWT-based authentication
- OAuth2 password flow support
- Role-based access control (RBAC)
- Permission-based access control
- FastAPI integration

Example:
    ```python
    from shared.auth import setup_authentication
    from fastapi import FastAPI, Depends

    app = FastAPI()

    # Setup authentication
    auth = setup_authentication(
        app,
        secret_key="your-secret-key",
        access_token_expire_minutes=30
    )

    # Protected endpoint
    @app.get("/protected")
    def protected(user = Depends(auth.get_current_user())):
        return {"user": user.username}

    # Role-protected endpoint
    @app.get("/admin")
    def admin_only(user = Depends(auth.require_roles("admin"))):
        return {"message": "Admin access"}

    # Permission-protected endpoint
    @app.post("/data")
    def write_data(user = Depends(auth.require_permissions("write:data"))):
        return {"message": "Data written"}
    ```

Authentication flow:
    1. POST /auth/login with username and password
    2. Receive access_token and refresh_token
    3. Include access_token in Authorization header: "Bearer {token}"
    4. When access_token expires, use refresh_token to get new tokens
"""

from .fastapi_auth import (FastAPIAuthIntegration, LoginRequest,
                           RegisterRequest, UserResponse, setup_authentication)
from .jwt_auth import (JWTAuth, JWTConfig, TokenData, TokenPair, User,
                       get_current_user, get_current_user_with_org,
                       get_jwt_auth, require_permission, require_permissions,
                       require_roles)

__all__ = [
    # JWT Auth
    "JWTAuth",
    "JWTConfig",
    "TokenData",
    "TokenPair",
    "User",
    "get_jwt_auth",
    "get_current_user",
    "get_current_user_with_org",
    "require_roles",
    "require_permissions",
    "require_permission",
    # FastAPI Integration
    "FastAPIAuthIntegration",
    "setup_authentication",
    "LoginRequest",
    "RegisterRequest",
    "UserResponse",
]
