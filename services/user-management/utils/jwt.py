"""
JWT token utilities for authentication.
"""
from datetime import datetime, timedelta
from typing import Any, Optional
from uuid import UUID

from jose import JWTError, jwt

from ..config import settings


def create_access_token(
    user_id: UUID,
    username: str,
    email: str,
    roles: list[str],
    permissions: list[str],
    organization_id: int,
) -> str:
    """
    Create JWT access token.

    Args:
        user_id: User UUID
        username: Username
        email: User email
        roles: List of role slugs
        permissions: List of permissions (e.g., ["read:data", "write:users"])
        organization_id: Organization ID

    Returns:
        JWT access token string
    """
    expire = datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {
        "sub": str(user_id),
        "username": username,
        "email": email,
        "roles": roles,
        "permissions": permissions,
        "organization_id": organization_id,
        "type": "access",
        "exp": expire,
        "iat": datetime.utcnow(),
    }

    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def create_refresh_token(user_id: UUID, organization_id: int) -> str:
    """
    Create JWT refresh token.

    Args:
        user_id: User UUID
        organization_id: Organization ID

    Returns:
        JWT refresh token string
    """
    expire = datetime.utcnow() + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)

    to_encode = {
        "sub": str(user_id),
        "organization_id": organization_id,
        "type": "refresh",
        "exp": expire,
        "iat": datetime.utcnow(),
    }

    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> dict[str, Any]:
    """
    Decode and verify JWT token.

    Args:
        token: JWT token string

    Returns:
        Token payload dictionary

    Raises:
        JWTError: If token is invalid or expired
    """
    payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    return payload


def verify_token_type(payload: dict[str, Any], expected_type: str) -> bool:
    """
    Verify token type matches expected type.

    Args:
        payload: Token payload
        expected_type: Expected type ("access" or "refresh")

    Returns:
        True if type matches, False otherwise
    """
    return payload.get("type") == expected_type
