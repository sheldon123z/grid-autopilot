"""
JWT token utilities for authentication.

Provides secure token creation, verification, and revocation support.
"""
from datetime import datetime, timedelta
from typing import Any, Optional, Tuple
from uuid import UUID, uuid4

from jose import JWTError, jwt

from config import settings


def create_access_token(
    user_id: UUID,
    username: str,
    email: str,
    roles: list[str],
    permissions: list[str],
    organization_id: int,
) -> Tuple[str, str]:
    """
    Create JWT access token with JTI for revocation support.

    Args:
        user_id: User UUID
        username: Username
        email: User email
        roles: List of role slugs
        permissions: List of permissions (e.g., ["read:data", "write:users"])
        organization_id: Organization ID

    Returns:
        Tuple of (JWT access token string, JTI for blacklisting)
    """
    expire = datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    jti = str(uuid4())  # Unique token ID for revocation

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
        "jti": jti,  # JWT ID for token revocation
    }

    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt, jti


def create_access_token_simple(
    user_id: UUID,
    username: str,
    email: str,
    roles: list[str],
    permissions: list[str],
    organization_id: int,
) -> str:
    """
    Create JWT access token (simplified version for backward compatibility).

    Args:
        user_id: User UUID
        username: Username
        email: User email
        roles: List of role slugs
        permissions: List of permissions
        organization_id: Organization ID

    Returns:
        JWT access token string
    """
    token, _ = create_access_token(
        user_id=user_id,
        username=username,
        email=email,
        roles=roles,
        permissions=permissions,
        organization_id=organization_id,
    )
    return token


def create_refresh_token(user_id: UUID, organization_id: int) -> Tuple[str, str]:
    """
    Create JWT refresh token with JTI for revocation support.

    Args:
        user_id: User UUID
        organization_id: Organization ID

    Returns:
        Tuple of (JWT refresh token string, JTI for blacklisting)
    """
    expire = datetime.utcnow() + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    jti = str(uuid4())

    to_encode = {
        "sub": str(user_id),
        "organization_id": organization_id,
        "type": "refresh",
        "exp": expire,
        "iat": datetime.utcnow(),
        "jti": jti,
    }

    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt, jti


def create_refresh_token_simple(user_id: UUID, organization_id: int) -> str:
    """
    Create JWT refresh token (simplified version for backward compatibility).

    Args:
        user_id: User UUID
        organization_id: Organization ID

    Returns:
        JWT refresh token string
    """
    token, _ = create_refresh_token(user_id=user_id, organization_id=organization_id)
    return token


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
    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM]
    )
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


def get_token_jti(payload: dict[str, Any]) -> Optional[str]:
    """
    Extract JTI (JWT ID) from token payload.

    Args:
        payload: Token payload

    Returns:
        JTI string or None if not present
    """
    return payload.get("jti")


def get_token_expiration(payload: dict[str, Any]) -> Optional[datetime]:
    """
    Extract expiration time from token payload.

    Args:
        payload: Token payload

    Returns:
        Expiration datetime or None if not present
    """
    exp = payload.get("exp")
    if exp:
        return datetime.fromtimestamp(exp)
    return None
