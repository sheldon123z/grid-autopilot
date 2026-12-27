"""
Tests for user management service.
"""

from uuid import uuid4

import pytest
from models.schemas import UserCreate, UserUpdate

from services.user_service import UserService


@pytest.mark.asyncio
async def test_create_user(db_session, test_organization, test_role):
    """Test user creation."""
    user_service = UserService(db_session)

    user_create = UserCreate(
        username="newuser",
        email="newuser@example.com",
        full_name="New User",
        password="TestPassword123!",
        organization_id=test_organization.id,
        role_ids=[test_role.id],
    )

    result = await user_service.create_user(
        user_create=user_create,
        current_user_id=uuid4(),
    )

    assert result.username == "newuser"
    assert result.email == "newuser@example.com"
    assert result.organization_id == test_organization.id
    assert len(result.roles) > 0


@pytest.mark.asyncio
async def test_create_user_duplicate_username(db_session, test_user, test_organization):
    """Test user creation with duplicate username."""
    user_service = UserService(db_session)

    user_create = UserCreate(
        username=test_user.username,  # Duplicate
        email="different@example.com",
        password="TestPassword123!",
        organization_id=test_organization.id,
    )

    with pytest.raises(Exception) as exc_info:
        await user_service.create_user(
            user_create=user_create,
            current_user_id=uuid4(),
        )

    assert "already exists" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_get_users_paginated(db_session, test_user):
    """Test getting paginated users."""
    user_service = UserService(db_session)

    result = await user_service.get_users(
        page=1,
        size=20,
        organization_id=test_user.organization_id,
    )

    assert result["total"] >= 1
    assert len(result["items"]) >= 1
    assert result["page"] == 1


@pytest.mark.asyncio
async def test_get_user_by_id(db_session, test_user):
    """Test getting user by ID."""
    user_service = UserService(db_session)

    result = await user_service.get_user_by_id(test_user.id)

    assert result is not None
    assert result.id == test_user.id
    assert result.username == test_user.username


@pytest.mark.asyncio
async def test_update_user(db_session, test_user):
    """Test user update."""
    user_service = UserService(db_session)

    user_update = UserUpdate(
        email="updated@example.com",
        full_name="Updated Name",
    )

    result = await user_service.update_user(
        user_id=test_user.id,
        user_update=user_update,
        current_user_id=uuid4(),
    )

    assert result.email == "updated@example.com"
    assert result.full_name == "Updated Name"


@pytest.mark.asyncio
async def test_activate_user(db_session, test_user):
    """Test user activation."""
    # First deactivate
    test_user.is_active = False
    await db_session.commit()

    user_service = UserService(db_session)

    result = await user_service.activate_user(
        user_id=test_user.id,
        current_user_id=uuid4(),
    )

    assert result["message"] == "User activated successfully"

    # Verify
    user = await user_service.get_user_by_id(test_user.id)
    assert user.is_active is True


@pytest.mark.asyncio
async def test_deactivate_user(db_session, test_user):
    """Test user deactivation."""
    user_service = UserService(db_session)

    result = await user_service.deactivate_user(
        user_id=test_user.id,
        current_user_id=uuid4(),
    )

    assert result["message"] == "User deactivated successfully"

    # Verify
    user = await user_service.get_user_by_id(test_user.id)
    assert user.is_active is False


@pytest.mark.asyncio
async def test_delete_user(db_session, test_user):
    """Test user deletion."""
    user_service = UserService(db_session)

    result = await user_service.delete_user(
        user_id=test_user.id,
        current_user_id=uuid4(),
        organization_id=test_user.organization_id,
    )

    assert result["message"] == "User deleted successfully"

    # Verify
    user = await user_service.get_user_by_id(test_user.id)
    assert user is None


@pytest.mark.asyncio
async def test_assign_roles(db_session, test_user, test_role):
    """Test assigning roles to user."""
    user_service = UserService(db_session)

    result = await user_service.assign_roles_to_user(
        user_id=test_user.id,
        role_ids=[test_role.id],
        organization_id=test_user.organization_id,
        current_user_id=uuid4(),
    )

    assert result["message"] == "Roles assigned successfully"
