"""
Authentication middleware for JWT verification.
"""

from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError

from utils.jwt import decode_token, verify_token_type, get_token_jti
from utils.token_blacklist import token_blacklist


security = HTTPBearer()


class CurrentUser:
    """Current authenticated user information."""

    def __init__(
        self,
        user_id: UUID,
        username: str,
        email: str,
        roles: list[str],
        permissions: list[str],
        organization_id: int,
    ):
        self.user_id = user_id
        self.username = username
        self.email = email
        self.roles = roles
        self.permissions = permissions
        self.organization_id = organization_id

    def has_permission(self, permission: str) -> bool:
        """
        Check if user has a specific permission.

        Args:
            permission: Permission string (e.g., "users:read", "users:write")

        Returns:
            True if user has permission
        """
        # Check wildcard permissions (e.g., "*:*", "users:*")
        if "*:*" in self.permissions:
            return True

        # Validate permission format (must be "resource:action")
        if ":" not in permission:
            return permission in self.permissions

        resource, action = permission.split(":", 1)
        wildcard = f"{resource}:*"
        if wildcard in self.permissions:
            return True

        return permission in self.permissions

    def has_role(self, role: str) -> bool:
        """Check if user has a specific role."""
        return role in self.roles


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> CurrentUser:
    """
    Extract and validate JWT token from request.

    Args:
        credentials: HTTP authorization credentials

    Returns:
        CurrentUser object

    Raises:
        HTTPException: If token is invalid or expired
    """
    token = credentials.credentials

    try:
        payload = decode_token(token)

        # Verify token type
        if not verify_token_type(payload, "access"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Check if token has been revoked (blacklisted)
        jti = get_token_jti(payload)
        if jti and token_blacklist.is_blacklisted(jti):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has been revoked",
                headers={"WWW-Authenticate": "Bearer"},
            )

        user_id = UUID(payload.get("sub"))
        username = payload.get("username")
        email = payload.get("email")
        roles = payload.get("roles", [])
        permissions = payload.get("permissions", [])
        organization_id = payload.get("organization_id")

        if not user_id or not username or not organization_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return CurrentUser(
            user_id=user_id,
            username=username,
            email=email,
            roles=roles,
            permissions=permissions,
            organization_id=organization_id,
        )

    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token validation failed",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_permission(permission: str):
    """
    Dependency to check if user has specific permission.

    Args:
        permission: Required permission (e.g., "users:read")

    Returns:
        Dependency function
    """

    async def check_permission(current_user: CurrentUser = Depends(get_current_user)):
        if not current_user.has_permission(permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission '{permission}' required",
            )
        return current_user

    return check_permission


def require_role(role: str):
    """
    Dependency to check if user has specific role.

    Args:
        role: Required role (e.g., "admin")

    Returns:
        Dependency function
    """

    async def check_role(current_user: CurrentUser = Depends(get_current_user)):
        if not current_user.has_role(role):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role}' required",
            )
        return current_user

    return check_role
