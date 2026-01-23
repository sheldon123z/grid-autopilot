"""
JWT Authentication system for Grid AutoPilot services.

Provides token-based authentication using JWT (JSON Web Tokens).
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import jwt
from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext
from pydantic import BaseModel

logger = logging.getLogger(__name__)

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Security scheme for FastAPI
security = HTTPBearer()


class TokenData(BaseModel):
    """JWT token data model."""

    user_id: str
    username: str
    organization_id: Optional[int] = None
    roles: List[str] = []
    permissions: List[str] = []
    exp: Optional[datetime] = None


class User(BaseModel):
    """User model."""

    user_id: str
    username: str
    email: str
    full_name: Optional[str] = None
    roles: List[str] = []
    permissions: List[str] = []
    disabled: bool = False
    hashed_password: Optional[str] = None


class TokenPair(BaseModel):
    """Access and refresh token pair."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


@dataclass
class JWTConfig:
    """JWT configuration."""

    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7


class JWTAuth:
    """
    JWT authentication manager.

    Features:
    - Generate access and refresh tokens
    - Validate and decode tokens
    - Password hashing and verification
    - Token refresh mechanism
    - Role-based permissions

    Example:
        ```python
        from shared.auth import JWTAuth, JWTConfig

        # Initialize
        config = JWTConfig(
            secret_key="your-secret-key",
            access_token_expire_minutes=30
        )
        auth = JWTAuth(config)

        # Create tokens
        token_pair = auth.create_token_pair(
            user_id="user-123",
            username="john.doe",
            roles=["operator"],
            permissions=["read:data", "write:reports"]
        )

        # Verify token
        token_data = auth.verify_token(token_pair.access_token)
        print(f"User: {token_data.username}, Roles: {token_data.roles}")
        ```
    """

    def __init__(self, config: JWTConfig):
        """
        Initialize JWT authentication.

        Args:
            config: JWT configuration
        """
        self.config = config

    def create_access_token(
        self,
        user_id: str,
        username: str,
        roles: List[str] = None,
        permissions: List[str] = None,
        organization_id: Optional[int] = None,
        extra_claims: Dict[str, Any] = None
    ) -> str:
        """
        Create JWT access token.

        Args:
            user_id: Unique user identifier
            username: Username
            roles: User roles
            permissions: User permissions
            organization_id: Organization ID for multi-tenant support
            extra_claims: Additional claims to include in token

        Returns:
            Encoded JWT token
        """
        roles = roles or []
        permissions = permissions or []
        extra_claims = extra_claims or {}

        # Token expiration
        expire = datetime.utcnow() + timedelta(minutes=self.config.access_token_expire_minutes)

        # Create claims
        claims = {
            "sub": user_id,  # Subject (user ID)
            "username": username,
            "roles": roles,
            "permissions": permissions,
            "exp": expire,
            "iat": datetime.utcnow(),  # Issued at
            "type": "access",
            **extra_claims
        }

        # Add organization_id if provided
        if organization_id is not None:
            claims["organization_id"] = organization_id

        # Encode token
        token = jwt.encode(
            claims,
            self.config.secret_key,
            algorithm=self.config.algorithm
        )

        logger.debug(f"Created access token for user: {username}")
        return token

    def create_refresh_token(
        self,
        user_id: str,
        username: str
    ) -> str:
        """
        Create JWT refresh token.

        Args:
            user_id: Unique user identifier
            username: Username

        Returns:
            Encoded JWT refresh token
        """
        # Longer expiration for refresh tokens
        expire = datetime.utcnow() + timedelta(days=self.config.refresh_token_expire_days)

        claims = {
            "sub": user_id,
            "username": username,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "refresh"
        }

        token = jwt.encode(
            claims,
            self.config.secret_key,
            algorithm=self.config.algorithm
        )

        logger.debug(f"Created refresh token for user: {username}")
        return token

    def create_token_pair(
        self,
        user_id: str,
        username: str,
        roles: List[str] = None,
        permissions: List[str] = None,
        organization_id: Optional[int] = None
    ) -> TokenPair:
        """
        Create access and refresh token pair.

        Args:
            user_id: Unique user identifier
            username: Username
            roles: User roles
            permissions: User permissions
            organization_id: Organization ID for multi-tenant support

        Returns:
            Token pair with access and refresh tokens
        """
        access_token = self.create_access_token(user_id, username, roles, permissions, organization_id)
        refresh_token = self.create_refresh_token(user_id, username)

        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=self.config.access_token_expire_minutes * 60
        )

    def verify_token(self, token: str, expected_type: str = "access") -> TokenData:
        """
        Verify and decode JWT token.

        Args:
            token: JWT token to verify
            expected_type: Expected token type ("access" or "refresh")

        Returns:
            Decoded token data

        Raises:
            HTTPException: If token is invalid or expired
        """
        try:
            # Decode token
            payload = jwt.decode(
                token,
                self.config.secret_key,
                algorithms=[self.config.algorithm]
            )

            # Verify token type
            token_type = payload.get("type")
            if token_type != expected_type:
                raise HTTPException(
                    status_code=401,
                    detail=f"Invalid token type. Expected {expected_type}, got {token_type}"
                )

            # Extract data
            token_data = TokenData(
                user_id=payload.get("sub"),
                username=payload.get("username"),
                organization_id=payload.get("organization_id"),
                roles=payload.get("roles", []),
                permissions=payload.get("permissions", []),
                exp=datetime.fromtimestamp(payload.get("exp")) if payload.get("exp") else None
            )

            logger.debug(f"Verified {expected_type} token for user: {token_data.username}")
            return token_data

        except jwt.ExpiredSignatureError:
            logger.warning("Token expired")
            raise HTTPException(
                status_code=401,
                detail="Token has expired"
            )
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {e}")
            raise HTTPException(
                status_code=401,
                detail="Could not validate credentials"
            )

    def refresh_access_token(self, refresh_token: str) -> TokenPair:
        """
        Refresh access token using refresh token.

        Args:
            refresh_token: Valid refresh token

        Returns:
            New token pair

        Raises:
            HTTPException: If refresh token is invalid
        """
        # Verify refresh token
        token_data = self.verify_token(refresh_token, expected_type="refresh")

        # Create new token pair
        # Note: In production, you'd fetch user's current roles/permissions from database
        return self.create_token_pair(
            user_id=token_data.user_id,
            username=token_data.username,
            roles=token_data.roles,
            permissions=token_data.permissions
        )

    def hash_password(self, password: str) -> str:
        """
        Hash password using bcrypt.

        Args:
            password: Plain text password

        Returns:
            Hashed password
        """
        return pwd_context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        Verify password against hash.

        Args:
            plain_password: Plain text password
            hashed_password: Hashed password

        Returns:
            True if password matches, False otherwise
        """
        return pwd_context.verify(plain_password, hashed_password)


# Global JWT auth instance
_jwt_auth_instance: Optional[JWTAuth] = None


def get_jwt_auth(config: Optional[JWTConfig] = None) -> JWTAuth:
    """
    Get global JWT auth instance.

    Args:
        config: JWT configuration (required on first call)

    Returns:
        Global JWTAuth instance
    """
    global _jwt_auth_instance

    if _jwt_auth_instance is None:
        if config is None:
            raise ValueError("JWTConfig required for first initialization")
        _jwt_auth_instance = JWTAuth(config)

    return _jwt_auth_instance


# FastAPI dependency functions

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security),
    auth: JWTAuth = Depends(lambda: get_jwt_auth())
) -> TokenData:
    """
    FastAPI dependency to get current authenticated user.

    Usage:
        ```python
        from shared.auth import get_current_user

        @app.get("/protected")
        def protected_route(current_user: TokenData = Depends(get_current_user)):
            return {"user": current_user.username}
        ```
    """
    token = credentials.credentials
    return auth.verify_token(token)


def require_roles(*required_roles: str):
    """
    FastAPI dependency factory to require specific roles.

    Args:
        *required_roles: Required role names

    Returns:
        Dependency function that checks roles

    Usage:
        ```python
        from shared.auth import require_roles

        @app.get("/admin")
        def admin_route(user: TokenData = Depends(require_roles("admin"))):
            return {"message": "Admin access granted"}
        ```
    """
    def check_roles(current_user: TokenData = Depends(get_current_user)) -> TokenData:
        user_roles = set(current_user.roles)
        if not user_roles.intersection(required_roles):
            raise HTTPException(
                status_code=403,
                detail=f"Insufficient permissions. Required roles: {', '.join(required_roles)}"
            )
        return current_user

    return check_roles


def require_permissions(*required_permissions: str):
    """
    FastAPI dependency factory to require specific permissions.

    Args:
        *required_permissions: Required permission names

    Returns:
        Dependency function that checks permissions

    Usage:
        ```python
        from shared.auth import require_permissions

        @app.post("/data")
        def create_data(user: TokenData = Depends(require_permissions("write:data"))):
            return {"message": "Data created"}
        ```
    """
    def check_permissions(current_user: TokenData = Depends(get_current_user)) -> TokenData:
        user_permissions = set(current_user.permissions)
        if not user_permissions.intersection(required_permissions):
            raise HTTPException(
                status_code=403,
                detail=f"Insufficient permissions. Required: {', '.join(required_permissions)}"
            )
        return current_user

    return check_permissions


def get_current_user_with_org(
    credentials: HTTPAuthorizationCredentials = Security(security),
    auth: JWTAuth = Depends(lambda: get_jwt_auth())
) -> TokenData:
    """
    FastAPI dependency to get current authenticated user with organization context.

    This is the recommended dependency for multi-tenant services. It ensures that:
    1. User is authenticated
    2. organization_id is present in the token
    3. User context includes organization for data filtering

    Usage:
        ```python
        from shared.auth import get_current_user_with_org

        @app.get("/api/v1/data")
        async def get_data(current_user: TokenData = Depends(get_current_user_with_org)):
            # current_user.organization_id is guaranteed to be set
            # Use it for multi-tenant data filtering
            data = await repository.get_all(organization_id=current_user.organization_id)
            return data
        ```
    """
    token = credentials.credentials
    user_data = auth.verify_token(token)

    # Verify organization_id is present
    if user_data.organization_id is None:
        raise HTTPException(
            status_code=403,
            detail="Organization context required. Please re-authenticate."
        )

    return user_data


def require_permission(*required_permissions: str):
    """
    Decorator-style permission check for FastAPI routes.

    This is a convenience wrapper that can be used as a dependency.

    Args:
        *required_permissions: Required permission names

    Returns:
        Dependency function that checks permissions and returns user with org

    Usage:
        ```python
        from shared.auth import require_permission

        @app.post("/api/v1/data")
        async def create_data(
            data: DataCreate,
            current_user: TokenData = Depends(require_permission("write:data"))
        ):
            # Only users with "write:data" permission can access this
            return await service.create(data, current_user.organization_id)
        ```
    """
    def check_permission(current_user: TokenData = Depends(get_current_user_with_org)) -> TokenData:
        user_permissions = set(current_user.permissions)

        # Check for wildcard permissions (e.g., "admin" or "*")
        if "*" in user_permissions or "admin" in current_user.roles:
            return current_user

        # Check for specific permissions
        if not user_permissions.intersection(required_permissions):
            raise HTTPException(
                status_code=403,
                detail=f"Insufficient permissions. Required: {', '.join(required_permissions)}"
            )
        return current_user

    return check_permission
