"""
Tests for role service.
"""
import pytest
from uuid import uuid4

from services.role_service import RoleService
from models.schemas import RoleCreate, RoleUpdate


@pytest.mark.asyncio
async def test_create_role_success(db_session, test_organization):
    """Test successful role creation."""
    role_service = RoleService(db_session)

    role_create = RoleCreate(
        name="Custom Role",
        slug="custom-role",
        description="A custom role",
        organization_id=test_organization.id,
        permissions=["users:read", "users:write"],
    )

    result = await role_service.create_role(
        role_create=role_create,
        current_user_id=uuid4(),
        ip_address="127.0.0.1",
        user_agent="pytest",
    )

    assert result.name == "Custom Role"
    assert result.slug == "custom-role"
    assert result.description == "A custom role"
    assert result.organization_id == test_organization.id
    assert result.permissions == ["users:read", "users:write"]
    assert result.is_system is False


@pytest.mark.asyncio
async def test_create_role_duplicate_slug(db_session, test_organization, test_role):
    """Test creating role with duplicate slug in same organization."""
    role_service = RoleService(db_session)

    role_create = RoleCreate(
        name="Another Role",
        slug=test_role.slug,  # Use existing slug
        organization_id=test_organization.id,
    )

    with pytest.raises(Exception) as exc_info:
        await role_service.create_role(
            role_create=role_create,
            current_user_id=uuid4(),
        )

    assert "slug already exists" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_create_role_minimal_fields(db_session, test_organization):
    """Test creating role with minimal required fields."""
    role_service = RoleService(db_session)

    role_create = RoleCreate(
        name="Minimal Role",
        slug="minimal-role",
        organization_id=test_organization.id,
    )

    result = await role_service.create_role(
        role_create=role_create,
        current_user_id=uuid4(),
    )

    assert result.name == "Minimal Role"
    assert result.slug == "minimal-role"
    assert result.organization_id == test_organization.id
    assert result.permissions == []


@pytest.mark.asyncio
async def test_get_roles_paginated(db_session, test_organization):
    """Test getting paginated list of roles."""
    role_service = RoleService(db_session)

    # Create multiple roles
    for i in range(5):
        role_create = RoleCreate(
            name=f"Role {i}",
            slug=f"role-{i}",
            organization_id=test_organization.id,
        )
        await role_service.create_role(
            role_create=role_create,
            current_user_id=uuid4(),
        )

    # Get first page
    result = await role_service.get_roles(
        page=1,
        size=3,
        organization_id=test_organization.id,
    )

    assert "items" in result
    assert "total" in result
    assert result["total"] >= 5
    assert len(result["items"]) <= 3


@pytest.mark.asyncio
async def test_get_roles_organization_isolation(db_session, test_organization):
    """Test that roles are isolated by organization."""
    role_service = RoleService(db_session)

    # Create role in test organization
    role_create = RoleCreate(
        name="Org Role",
        slug="org-role",
        organization_id=test_organization.id,
    )
    await role_service.create_role(
        role_create=role_create,
        current_user_id=uuid4(),
    )

    # Get roles for specific organization
    result = await role_service.get_roles(organization_id=test_organization.id)

    # All roles should belong to the organization
    for role in result["items"]:
        assert role.organization_id == test_organization.id


@pytest.mark.asyncio
async def test_get_role_by_id_success(db_session, test_role):
    """Test getting role by ID."""
    role_service = RoleService(db_session)

    result = await role_service.get_role_by_id(test_role.id)

    assert result is not None
    assert result.id == test_role.id
    assert result.name == test_role.name
    assert result.slug == test_role.slug


@pytest.mark.asyncio
async def test_get_role_by_id_not_found(db_session):
    """Test getting non-existent role."""
    role_service = RoleService(db_session)

    result = await role_service.get_role_by_id(99999)

    assert result is None


@pytest.mark.asyncio
async def test_update_role_success(db_session, test_role):
    """Test successful role update."""
    role_service = RoleService(db_session)

    role_update = RoleUpdate(
        name="Updated Role",
        description="Updated description",
        permissions=["users:read"],
    )

    result = await role_service.update_role(
        role_id=test_role.id,
        role_update=role_update,
        current_user_id=uuid4(),
        ip_address="127.0.0.1",
        user_agent="pytest",
    )

    assert result.name == "Updated Role"
    assert result.description == "Updated description"
    assert result.permissions == ["users:read"]


@pytest.mark.asyncio
async def test_update_role_not_found(db_session):
    """Test updating non-existent role."""
    role_service = RoleService(db_session)

    role_update = RoleUpdate(name="Updated")

    with pytest.raises(Exception) as exc_info:
        await role_service.update_role(
            role_id=99999,
            role_update=role_update,
            current_user_id=uuid4(),
        )

    assert "not found" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_update_system_role_forbidden(db_session, test_organization):
    """Test that system roles cannot be updated."""
    role_service = RoleService(db_session)

    # Create a system role
    role_create = RoleCreate(
        name="System Role",
        slug="system-role",
        organization_id=test_organization.id,
    )
    system_role = await role_service.create_role(
        role_create=role_create,
        current_user_id=uuid4(),
    )

    # Mark as system role
    from repositories.role_repository import RoleRepository
    role_repo = RoleRepository(db_session)
    await role_repo.update(system_role.id, {"is_system": True})

    # Try to update system role
    role_update = RoleUpdate(name="Updated System Role")

    with pytest.raises(Exception) as exc_info:
        await role_service.update_role(
            role_id=system_role.id,
            role_update=role_update,
            current_user_id=uuid4(),
        )

    assert "system role" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_update_role_partial(db_session, test_role):
    """Test partial role update."""
    role_service = RoleService(db_session)

    original_name = test_role.name
    role_update = RoleUpdate(description="Only description updated")

    result = await role_service.update_role(
        role_id=test_role.id,
        role_update=role_update,
        current_user_id=uuid4(),
    )

    assert result.name == original_name  # Name unchanged
    assert result.description == "Only description updated"


@pytest.mark.asyncio
async def test_delete_role_success(db_session, test_role):
    """Test successful role deletion."""
    role_service = RoleService(db_session)

    result = await role_service.delete_role(
        role_id=test_role.id,
        current_user_id=uuid4(),
        organization_id=test_role.organization_id,
        ip_address="127.0.0.1",
        user_agent="pytest",
    )

    assert "deleted successfully" in result["message"].lower()

    # Verify role is deleted
    deleted_role = await role_service.get_role_by_id(test_role.id)
    assert deleted_role is None


@pytest.mark.asyncio
async def test_delete_role_not_found(db_session, test_organization):
    """Test deleting non-existent role."""
    role_service = RoleService(db_session)

    with pytest.raises(Exception) as exc_info:
        await role_service.delete_role(
            role_id=99999,
            current_user_id=uuid4(),
            organization_id=test_organization.id,
        )

    assert "not found" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_delete_system_role_forbidden(db_session, test_organization):
    """Test that system roles cannot be deleted."""
    role_service = RoleService(db_session)

    # Create a system role
    role_create = RoleCreate(
        name="System Role",
        slug="system-role-delete",
        organization_id=test_organization.id,
    )
    system_role = await role_service.create_role(
        role_create=role_create,
        current_user_id=uuid4(),
    )

    # Mark as system role
    from repositories.role_repository import RoleRepository
    role_repo = RoleRepository(db_session)
    await role_repo.update(system_role.id, {"is_system": True})

    # Try to delete system role
    with pytest.raises(Exception) as exc_info:
        await role_service.delete_role(
            role_id=system_role.id,
            current_user_id=uuid4(),
            organization_id=test_organization.id,
        )

    assert "system role" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_get_permissions(db_session, test_permission):
    """Test getting all available permissions."""
    role_service = RoleService(db_session)

    result = await role_service.get_permissions()

    assert len(result) >= 1
    assert any(p.id == test_permission.id for p in result)


@pytest.mark.asyncio
async def test_assign_permissions_to_role(db_session, test_role, test_permission):
    """Test assigning permissions to role."""
    role_service = RoleService(db_session)

    result = await role_service.assign_permissions_to_role(
        role_id=test_role.id,
        permission_ids=[test_permission.id],
        current_user_id=uuid4(),
        ip_address="127.0.0.1",
        user_agent="pytest",
    )

    assert "assigned successfully" in result["message"].lower()


@pytest.mark.asyncio
async def test_assign_permissions_role_not_found(db_session, test_permission):
    """Test assigning permissions to non-existent role."""
    role_service = RoleService(db_session)

    with pytest.raises(Exception) as exc_info:
        await role_service.assign_permissions_to_role(
            role_id=99999,
            permission_ids=[test_permission.id],
            current_user_id=uuid4(),
        )

    assert "not found" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_assign_permissions_system_role_forbidden(db_session, test_organization, test_permission):
    """Test that permissions cannot be assigned to system roles."""
    role_service = RoleService(db_session)

    # Create a system role
    role_create = RoleCreate(
        name="System Role",
        slug="system-role-perms",
        organization_id=test_organization.id,
    )
    system_role = await role_service.create_role(
        role_create=role_create,
        current_user_id=uuid4(),
    )

    # Mark as system role
    from repositories.role_repository import RoleRepository
    role_repo = RoleRepository(db_session)
    await role_repo.update(system_role.id, {"is_system": True})

    # Try to assign permissions to system role
    with pytest.raises(Exception) as exc_info:
        await role_service.assign_permissions_to_role(
            role_id=system_role.id,
            permission_ids=[test_permission.id],
            current_user_id=uuid4(),
        )

    assert "system role" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_role_with_user_count(db_session, test_role, test_user):
    """Test getting role with user count."""
    role_service = RoleService(db_session)

    # Assign role to user
    from repositories.user_repository import UserRepository
    user_repo = UserRepository(db_session)
    await user_repo.assign_role(test_user.id, test_role.id)

    result = await role_service.get_role_by_id(test_role.id)

    assert result is not None
    assert result.user_count >= 1  # At least test_user


@pytest.mark.asyncio
async def test_create_role_with_empty_permissions(db_session, test_organization):
    """Test creating role with empty permissions list."""
    role_service = RoleService(db_session)

    role_create = RoleCreate(
        name="No Perms Role",
        slug="no-perms-role",
        organization_id=test_organization.id,
        permissions=[],
    )

    result = await role_service.create_role(
        role_create=role_create,
        current_user_id=uuid4(),
    )

    assert result.permissions == []


@pytest.mark.asyncio
async def test_update_role_permissions_list(db_session, test_role):
    """Test updating role permissions list."""
    role_service = RoleService(db_session)

    role_update = RoleUpdate(
        permissions=["users:read", "users:write", "roles:read"]
    )

    result = await role_service.update_role(
        role_id=test_role.id,
        role_update=role_update,
        current_user_id=uuid4(),
    )

    assert len(result.permissions) == 3
    assert "users:read" in result.permissions
    assert "users:write" in result.permissions
    assert "roles:read" in result.permissions
