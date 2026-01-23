"""
Tests for authentication middleware.
"""
import pytest
from uuid import uuid4
from unittest.mock import Mock, patch
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from middleware.auth import (
    CurrentUser,
    get_current_user,
    require_permission,
    require_role,
)
from utils.jwt import create_access_token


@pytest.mark.asyncio
async def test_current_user_has_permission():
    """Test CurrentUser has_permission method."""
    user = CurrentUser(
        user_id=uuid4(),
        username="testuser",
        email="test@example.com",
        roles=["admin"],
        permissions=["users:read", "users:write"],
        organization_id=1,
    )

    assert user.has_permission("users:read") is True
    assert user.has_permission("users:write") is True
    assert user.has_permission("users:delete") is False


@pytest.mark.asyncio
async def test_current_user_has_wildcard_permission():
    """Test CurrentUser with wildcard permissions."""
    user = CurrentUser(
        user_id=uuid4(),
        username="testuser",
        email="test@example.com",
        roles=["admin"],
        permissions=["users:*"],
        organization_id=1,
    )

    assert user.has_permission("users:read") is True
    assert user.has_permission("users:write") is True
    assert user.has_permission("users:delete") is True
    assert user.has_permission("roles:read") is False


@pytest.mark.asyncio
async def test_current_user_has_global_wildcard():
    """Test CurrentUser with global wildcard permission."""
    user = CurrentUser(
        user_id=uuid4(),
        username="testuser",
        email="test@example.com",
        roles=["superadmin"],
        permissions=["*:*"],
        organization_id=1,
    )

    assert user.has_permission("users:read") is True
    assert user.has_permission("users:write") is True
    assert user.has_permission("roles:delete") is True
    assert user.has_permission("anything:anything") is True


@pytest.mark.asyncio
async def test_current_user_has_role():
    """Test CurrentUser has_role method."""
    user = CurrentUser(
        user_id=uuid4(),
        username="testuser",
        email="test@example.com",
        roles=["admin", "editor"],
        permissions=["users:read"],
        organization_id=1,
    )

    assert user.has_role("admin") is True
    assert user.has_role("editor") is True
    assert user.has_role("viewer") is False


@pytest.mark.asyncio
async def test_get_current_user_success():
    """Test successful token validation."""
    user_id = uuid4()
    token = create_access_token(
        data={
            "sub": str(user_id),
            "username": "testuser",
            "email": "test@example.com",
            "roles": ["admin"],
            "permissions": ["users:read"],
            "organization_id": 1,
        }
    )

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token,
    )

    result = await get_current_user(credentials)

    assert result.user_id == user_id
    assert result.username == "testuser"
    assert result.email == "test@example.com"
    assert result.roles == ["admin"]
    assert result.permissions == ["users:read"]
    assert result.organization_id == 1


@pytest.mark.asyncio
async def test_get_current_user_invalid_token():
    """Test with invalid token."""
    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials="invalid_token",
    )

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(credentials)

    assert exc_info.value.status_code == 401
    assert "invalid" in str(exc_info.value.detail).lower()


@pytest.mark.asyncio
async def test_get_current_user_expired_token():
    """Test with expired token."""
    from utils.jwt import create_token
    from datetime import timedelta

    # Create expired token
    token = create_token(
        data={"sub": str(uuid4()), "username": "test"},
        token_type="access",
        expires_delta=timedelta(seconds=-1),  # Already expired
    )

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token,
    )

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(credentials)

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user_wrong_token_type():
    """Test with refresh token instead of access token."""
    from utils.jwt import create_refresh_token

    token = create_refresh_token(
        data={
            "sub": str(uuid4()),
            "username": "testuser",
        }
    )

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token,
    )

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(credentials)

    assert exc_info.value.status_code == 401
    assert "token type" in str(exc_info.value.detail).lower()


@pytest.mark.asyncio
async def test_get_current_user_blacklisted_token():
    """Test with blacklisted token."""
    from utils.token_blacklist import token_blacklist

    user_id = uuid4()
    token = create_access_token(
        data={
            "sub": str(user_id),
            "username": "testuser",
            "email": "test@example.com",
            "organization_id": 1,
        }
    )

    # Blacklist the token
    from utils.jwt import decode_token, get_token_jti
    payload = decode_token(token)
    jti = get_token_jti(payload)
    if jti:
        token_blacklist.add(jti, ttl=3600)

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token,
    )

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(credentials)

    assert exc_info.value.status_code == 401
    assert "revoked" in str(exc_info.value.detail).lower()


@pytest.mark.asyncio
async def test_get_current_user_missing_required_fields():
    """Test with token missing required fields."""
    token = create_access_token(
        data={
            "sub": str(uuid4()),
            # Missing username and organization_id
        }
    )

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token,
    )

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(credentials)

    assert exc_info.value.status_code == 401
    assert "payload" in str(exc_info.value.detail).lower()


@pytest.mark.asyncio
async def test_require_permission_success():
    """Test require_permission with valid permission."""
    user = CurrentUser(
        user_id=uuid4(),
        username="testuser",
        email="test@example.com",
        roles=["admin"],
        permissions=["users:read", "users:write"],
        organization_id=1,
    )

    check_permission = require_permission("users:read")
    result = await check_permission(current_user=user)

    assert result == user


@pytest.mark.asyncio
async def test_require_permission_forbidden():
    """Test require_permission without required permission."""
    user = CurrentUser(
        user_id=uuid4(),
        username="testuser",
        email="test@example.com",
        roles=["viewer"],
        permissions=["users:read"],
        organization_id=1,
    )

    check_permission = require_permission("users:delete")

    with pytest.raises(HTTPException) as exc_info:
        await check_permission(current_user=user)

    assert exc_info.value.status_code == 403
    assert "users:delete" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_require_permission_with_wildcard():
    """Test require_permission with wildcard permission."""
    user = CurrentUser(
        user_id=uuid4(),
        username="testuser",
        email="test@example.com",
        roles=["admin"],
        permissions=["users:*"],
        organization_id=1,
    )

    check_permission = require_permission("users:delete")
    result = await check_permission(current_user=user)

    assert result == user


@pytest.mark.asyncio
async def test_require_role_success():
    """Test require_role with valid role."""
    user = CurrentUser(
        user_id=uuid4(),
        username="testuser",
        email="test@example.com",
        roles=["admin", "editor"],
        permissions=["users:read"],
        organization_id=1,
    )

    check_role = require_role("admin")
    result = await check_role(current_user=user)

    assert result == user


@pytest.mark.asyncio
async def test_require_role_forbidden():
    """Test require_role without required role."""
    user = CurrentUser(
        user_id=uuid4(),
        username="testuser",
        email="test@example.com",
        roles=["viewer"],
        permissions=["users:read"],
        organization_id=1,
    )

    check_role = require_role("admin")

    with pytest.raises(HTTPException) as exc_info:
        await check_role(current_user=user)

    assert exc_info.value.status_code == 403
    assert "admin" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_current_user_empty_permissions():
    """Test CurrentUser with empty permissions list."""
    user = CurrentUser(
        user_id=uuid4(),
        username="testuser",
        email="test@example.com",
        roles=["viewer"],
        permissions=[],
        organization_id=1,
    )

    assert user.has_permission("users:read") is False
    assert user.has_permission("anything:anything") is False


@pytest.mark.asyncio
async def test_current_user_empty_roles():
    """Test CurrentUser with empty roles list."""
    user = CurrentUser(
        user_id=uuid4(),
        username="testuser",
        email="test@example.com",
        roles=[],
        permissions=["users:read"],
        organization_id=1,
    )

    assert user.has_role("admin") is False
    assert user.has_role("viewer") is False


@pytest.mark.asyncio
async def test_get_current_user_with_default_values():
    """Test token with default empty lists for roles and permissions."""
    user_id = uuid4()
    token = create_access_token(
        data={
            "sub": str(user_id),
            "username": "testuser",
            "email": "test@example.com",
            "organization_id": 1,
            # No roles or permissions specified
        }
    )

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token,
    )

    result = await get_current_user(credentials)

    assert result.roles == []
    assert result.permissions == []


@pytest.mark.asyncio
async def test_multiple_permission_checks():
    """Test multiple permission checks on same user."""
    user = CurrentUser(
        user_id=uuid4(),
        username="testuser",
        email="test@example.com",
        roles=["admin"],
        permissions=["users:read", "users:write", "roles:read"],
        organization_id=1,
    )

    assert user.has_permission("users:read") is True
    assert user.has_permission("users:write") is True
    assert user.has_permission("users:delete") is False
    assert user.has_permission("roles:read") is True
    assert user.has_permission("roles:write") is False


@pytest.mark.asyncio
async def test_permission_format_validation():
    """Test permission format with resource:action pattern."""
    user = CurrentUser(
        user_id=uuid4(),
        username="testuser",
        email="test@example.com",
        roles=["admin"],
        permissions=["complex-resource:complex-action"],
        organization_id=1,
    )

    assert user.has_permission("complex-resource:complex-action") is True
    assert user.has_permission("complex-resource:other-action") is False
