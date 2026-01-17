"""
Tests for authentication service.
"""
import pytest
from datetime import datetime
from uuid import uuid4

from services.auth_service import AuthService
from models.schemas import LoginRequest, ChangePasswordRequest
from utils.password import hash_password


@pytest.mark.asyncio
async def test_login_success(db_session, test_user, test_organization):
    """Test successful login."""
    auth_service = AuthService(db_session)

    login_req = LoginRequest(
        username=test_user.username,
        password="TestPassword123!",  # Plain password used in fixture
    )

    result = await auth_service.login(
        request=login_req,
        ip_address="127.0.0.1",
        user_agent="pytest",
    )

    assert result.access_token is not None
    assert result.refresh_token is not None
    assert result.token_type == "bearer"
    assert result.user.username == test_user.username
    assert result.user.email == test_user.email


@pytest.mark.asyncio
async def test_login_invalid_username(db_session):
    """Test login with invalid username."""
    auth_service = AuthService(db_session)

    login_req = LoginRequest(
        username="nonexistent",
        password="TestPassword123!",
    )

    with pytest.raises(Exception) as exc_info:
        await auth_service.login(request=login_req)

    assert "Invalid username or password" in str(exc_info.value)


@pytest.mark.asyncio
async def test_login_invalid_password(db_session, test_user):
    """Test login with invalid password."""
    auth_service = AuthService(db_session)

    login_req = LoginRequest(
        username=test_user.username,
        password="WrongPassword123!",
    )

    with pytest.raises(Exception) as exc_info:
        await auth_service.login(request=login_req)

    assert "Invalid username or password" in str(exc_info.value)


@pytest.mark.asyncio
async def test_login_locked_account(db_session, test_user):
    """Test login with locked account."""
    # Lock the account
    test_user.is_locked = True
    await db_session.commit()

    auth_service = AuthService(db_session)

    login_req = LoginRequest(
        username=test_user.username,
        password="TestPassword123!",
    )

    with pytest.raises(Exception) as exc_info:
        await auth_service.login(request=login_req)

    assert "locked" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_login_inactive_account(db_session, test_user):
    """Test login with inactive account."""
    # Deactivate the account
    test_user.is_active = False
    await db_session.commit()

    auth_service = AuthService(db_session)

    login_req = LoginRequest(
        username=test_user.username,
        password="TestPassword123!",
    )

    with pytest.raises(Exception) as exc_info:
        await auth_service.login(request=login_req)

    assert "inactive" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_refresh_token(db_session, test_user):
    """Test token refresh."""
    auth_service = AuthService(db_session)

    # First login to get tokens
    login_req = LoginRequest(
        username=test_user.username,
        password="TestPassword123!",
    )

    login_result = await auth_service.login(request=login_req)
    refresh_token = login_result.refresh_token

    # Refresh tokens
    result = await auth_service.refresh_tokens(refresh_token)

    assert result.access_token is not None
    assert result.refresh_token is not None
    assert result.token_type == "bearer"


@pytest.mark.asyncio
async def test_change_password_success(db_session, test_user):
    """Test successful password change."""
    auth_service = AuthService(db_session)

    result = await auth_service.change_password(
        user_id=test_user.id,
        old_password="TestPassword123!",
        new_password="NewPassword456!",
    )

    assert result["message"] == "Password changed successfully"


@pytest.mark.asyncio
async def test_change_password_invalid_old(db_session, test_user):
    """Test password change with invalid old password."""
    auth_service = AuthService(db_session)

    with pytest.raises(Exception) as exc_info:
        await auth_service.change_password(
            user_id=test_user.id,
            old_password="WrongPassword123!",
            new_password="NewPassword456!",
        )

    assert "Invalid old password" in str(exc_info.value)


@pytest.mark.asyncio
async def test_change_password_weak_new(db_session, test_user):
    """Test password change with weak new password."""
    auth_service = AuthService(db_session)

    with pytest.raises(Exception) as exc_info:
        await auth_service.change_password(
            user_id=test_user.id,
            old_password="TestPassword123!",
            new_password="weak",
        )

    assert "requirements" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_logout(db_session, test_user):
    """Test logout."""
    auth_service = AuthService(db_session)

    result = await auth_service.logout(
        user_id=test_user.id,
        organization_id=test_user.organization_id,
    )

    assert result["message"] == "Logged out successfully"
