"""
Tests for repository layer.
"""
import pytest
from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from ..models.database import User, Role, Organization, AuditLog, Permission, RolePermission
from ..repositories import (
    UserRepository,
    RoleRepository,
    OrganizationRepository,
    AuditRepository,
)


# ==========================================
# Test OrganizationRepository
# ==========================================


@pytest.mark.asyncio
class TestOrganizationRepository:
    """Tests for OrganizationRepository."""

    async def test_create_organization(self, db_session: AsyncSession):
        """Test creating an organization."""
        repo = OrganizationRepository(db_session)

        org = await repo.create_organization(
            name="Test Organization",
            slug="test-org",
            description="Test description",
        )

        assert org.id is not None
        assert org.name == "Test Organization"
        assert org.slug == "test-org"
        assert org.is_active is True

    async def test_create_organization_duplicate_slug(
        self, db_session: AsyncSession, test_organization: Organization
    ):
        """Test creating organization with duplicate slug."""
        repo = OrganizationRepository(db_session)

        with pytest.raises(ValueError, match="already exists"):
            await repo.create_organization(
                name="Another Org",
                slug=test_organization.slug,
            )

    async def test_get_organization_by_slug(
        self, db_session: AsyncSession, test_organization: Organization
    ):
        """Test getting organization by slug."""
        repo = OrganizationRepository(db_session)

        org = await repo.get_organization_by_slug(test_organization.slug)

        assert org is not None
        assert org.id == test_organization.id
        assert org.slug == test_organization.slug

    async def test_get_organization_with_user_count(
        self, db_session: AsyncSession, test_organization: Organization, test_user: User
    ):
        """Test getting organization with user count."""
        repo = OrganizationRepository(db_session)

        result = await repo.get_organization_with_user_count(test_organization.id)

        assert result is not None
        org, user_count = result
        assert org.id == test_organization.id
        assert user_count >= 1

    async def test_update_organization(
        self, db_session: AsyncSession, test_organization: Organization
    ):
        """Test updating organization."""
        repo = OrganizationRepository(db_session)

        updated = await repo.update_organization(
            test_organization.id,
            name="Updated Name",
            description="Updated description",
        )

        assert updated is not None
        assert updated.name == "Updated Name"
        assert updated.description == "Updated description"

    async def test_deactivate_organization(
        self, db_session: AsyncSession, test_organization: Organization
    ):
        """Test deactivating organization."""
        repo = OrganizationRepository(db_session)

        updated = await repo.deactivate_organization(test_organization.id)

        assert updated is not None
        assert updated.is_active is False


# ==========================================
# Test UserRepository
# ==========================================


@pytest.mark.asyncio
class TestUserRepository:
    """Tests for UserRepository."""

    async def test_create_user(self, db_session: AsyncSession, test_organization: Organization):
        """Test creating a user."""
        repo = UserRepository(db_session)

        user = await repo.create_user(
            username="testuser",
            email="test@example.com",
            password="SecurePass123!",
            organization_id=test_organization.id,
            full_name="Test User",
        )

        assert user.id is not None
        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert user.password_hash is not None
        assert user.password_hash != "SecurePass123!"
        assert user.organization_id == test_organization.id

    async def test_create_user_duplicate_username(
        self, db_session: AsyncSession, test_user: User
    ):
        """Test creating user with duplicate username."""
        repo = UserRepository(db_session)

        with pytest.raises(ValueError, match="already exists"):
            await repo.create_user(
                username=test_user.username,
                email="different@example.com",
                password="SecurePass123!",
                organization_id=test_user.organization_id,
            )

    async def test_get_user_by_username(self, db_session: AsyncSession, test_user: User):
        """Test getting user by username."""
        repo = UserRepository(db_session)

        user = await repo.get_user_by_username(test_user.username)

        assert user is not None
        assert user.id == test_user.id
        assert user.username == test_user.username

    async def test_get_user_by_email(self, db_session: AsyncSession, test_user: User):
        """Test getting user by email."""
        repo = UserRepository(db_session)

        user = await repo.get_user_by_email(test_user.email)

        assert user is not None
        assert user.id == test_user.id
        assert user.email == test_user.email

    async def test_verify_password(self, db_session: AsyncSession):
        """Test password verification."""
        repo = UserRepository(db_session)
        password = "SecurePass123!"
        password_hash = repo.hash_password(password)

        # Verify correct password
        assert repo.verify_password(password, password_hash) is True

        # Verify incorrect password
        assert repo.verify_password("WrongPassword", password_hash) is False

    async def test_update_user(self, db_session: AsyncSession, test_user: User):
        """Test updating user."""
        repo = UserRepository(db_session)

        updated = await repo.update_user(
            test_user.id,
            email="updated@example.com",
            full_name="Updated Name",
            organization_id=test_user.organization_id,
        )

        assert updated is not None
        assert updated.email == "updated@example.com"
        assert updated.full_name == "Updated Name"

    async def test_change_password(self, db_session: AsyncSession, test_user: User):
        """Test changing password."""
        repo = UserRepository(db_session)
        new_password = "NewSecurePass456!"

        updated = await repo.change_password(
            test_user.id,
            new_password,
            organization_id=test_user.organization_id,
        )

        assert updated is not None
        assert repo.verify_password(new_password, updated.password_hash) is True

    async def test_activate_deactivate_user(self, db_session: AsyncSession, test_user: User):
        """Test activating and deactivating user."""
        repo = UserRepository(db_session)

        # Deactivate
        deactivated = await repo.deactivate_user(test_user.id, test_user.organization_id)
        assert deactivated is not None
        assert deactivated.is_active is False

        # Activate
        activated = await repo.activate_user(test_user.id, test_user.organization_id)
        assert activated is not None
        assert activated.is_active is True

    async def test_increment_failed_login(self, db_session: AsyncSession, test_user: User):
        """Test incrementing failed login attempts."""
        repo = UserRepository(db_session)

        # Increment 3 times
        for i in range(3):
            updated = await repo.increment_failed_login(test_user.id)
            assert updated is not None
            assert updated.failed_login_attempts == i + 1
            assert updated.is_locked is False

        # Increment to 5 (should lock account)
        for i in range(2):
            updated = await repo.increment_failed_login(test_user.id)

        assert updated.failed_login_attempts == 5
        assert updated.is_locked is True

    async def test_lock_unlock_account(self, db_session: AsyncSession, test_user: User):
        """Test locking and unlocking account."""
        repo = UserRepository(db_session)

        # Lock
        locked = await repo.lock_account(test_user.id, test_user.organization_id)
        assert locked is not None
        assert locked.is_locked is True

        # Unlock
        unlocked = await repo.unlock_account(test_user.id, test_user.organization_id)
        assert unlocked is not None
        assert unlocked.is_locked is False
        assert unlocked.failed_login_attempts == 0

    async def test_get_users_paginated(
        self, db_session: AsyncSession, test_organization: Organization
    ):
        """Test getting users with pagination."""
        repo = UserRepository(db_session)

        # Create multiple users
        for i in range(5):
            await repo.create_user(
                username=f"user{i}",
                email=f"user{i}@example.com",
                password="SecurePass123!",
                organization_id=test_organization.id,
            )

        # Get paginated users
        users, total = await repo.get_users_paginated(
            page=1, size=3, organization_id=test_organization.id
        )

        assert len(users) <= 3
        assert total >= 5

    async def test_get_users_paginated_with_search(
        self, db_session: AsyncSession, test_user: User
    ):
        """Test getting users with search filter."""
        repo = UserRepository(db_session)

        users, total = await repo.get_users_paginated(
            page=1,
            size=10,
            organization_id=test_user.organization_id,
            search=test_user.username[:3],
        )

        assert len(users) >= 1
        assert any(user.id == test_user.id for user in users)


# ==========================================
# Test RoleRepository
# ==========================================


@pytest.mark.asyncio
class TestRoleRepository:
    """Tests for RoleRepository."""

    async def test_create_role(self, db_session: AsyncSession, test_organization: Organization):
        """Test creating a role."""
        repo = RoleRepository(db_session)

        role = await repo.create_role(
            name="Test Role",
            slug="test-role",
            organization_id=test_organization.id,
            description="Test role description",
        )

        assert role.id is not None
        assert role.name == "Test Role"
        assert role.slug == "test-role"
        assert role.organization_id == test_organization.id

    async def test_create_role_duplicate_slug(self, db_session: AsyncSession, test_role: Role):
        """Test creating role with duplicate slug."""
        repo = RoleRepository(db_session)

        with pytest.raises(ValueError, match="already exists"):
            await repo.create_role(
                name="Another Role",
                slug=test_role.slug,
                organization_id=test_role.organization_id,
            )

    async def test_get_role_by_slug(self, db_session: AsyncSession, test_role: Role):
        """Test getting role by slug."""
        repo = RoleRepository(db_session)

        role = await repo.get_role_by_slug(test_role.slug, test_role.organization_id)

        assert role is not None
        assert role.id == test_role.id
        assert role.slug == test_role.slug

    async def test_assign_permission_to_role(
        self, db_session: AsyncSession, test_role: Role, test_permission: Permission
    ):
        """Test assigning permission to role."""
        repo = RoleRepository(db_session)

        rp = await repo.assign_permission_to_role(
            test_role.id,
            test_permission.id,
            test_role.organization_id,
        )

        assert rp is not None
        assert rp.role_id == test_role.id
        assert rp.permission_id == test_permission.id

    async def test_remove_permission_from_role(
        self, db_session: AsyncSession, test_role: Role, test_permission: Permission
    ):
        """Test removing permission from role."""
        repo = RoleRepository(db_session)

        # First assign
        await repo.assign_permission_to_role(
            test_role.id,
            test_permission.id,
            test_role.organization_id,
        )

        # Then remove
        removed = await repo.remove_permission_from_role(
            test_role.id,
            test_permission.id,
            test_role.organization_id,
        )

        assert removed is True

    async def test_assign_role_to_user(
        self, db_session: AsyncSession, test_user: User, test_role: Role
    ):
        """Test assigning role to user."""
        repo = RoleRepository(db_session)

        ur = await repo.assign_role_to_user(
            test_user.id,
            test_role.id,
            test_user.organization_id,
        )

        assert ur is not None
        assert ur.user_id == test_user.id
        assert ur.role_id == test_role.id

    async def test_get_user_roles(self, db_session: AsyncSession, test_user: User, test_role: Role):
        """Test getting user roles."""
        repo = RoleRepository(db_session)

        # Assign role
        await repo.assign_role_to_user(
            test_user.id,
            test_role.id,
            test_user.organization_id,
        )

        # Get roles
        roles = await repo.get_user_roles(test_user.id, test_user.organization_id)

        assert len(roles) >= 1
        assert any(role.id == test_role.id for role in roles)

    async def test_delete_role(self, db_session: AsyncSession, test_organization: Organization):
        """Test deleting role."""
        repo = RoleRepository(db_session)

        # Create non-system role
        role = await repo.create_role(
            name="Deletable Role",
            slug="deletable",
            organization_id=test_organization.id,
            is_system=False,
        )

        # Delete
        deleted = await repo.delete_role(role.id, test_organization.id)

        assert deleted is True

        # Verify deleted
        role_after = await repo.get_by_id(role.id, test_organization.id)
        assert role_after is None


# ==========================================
# Test AuditRepository
# ==========================================


@pytest.mark.asyncio
class TestAuditRepository:
    """Tests for AuditRepository."""

    async def test_create_audit_log(
        self, db_session: AsyncSession, test_user: User, test_organization: Organization
    ):
        """Test creating audit log."""
        repo = AuditRepository(db_session)

        log = await repo.create_audit_log(
            action="login",
            organization_id=test_organization.id,
            user_id=test_user.id,
            ip_address="192.168.1.1",
            status="success",
        )

        assert log.id is not None
        assert log.action == "login"
        assert log.user_id == test_user.id
        assert log.organization_id == test_organization.id
        assert log.status == "success"

    async def test_get_audit_logs_paginated(
        self, db_session: AsyncSession, test_user: User, test_organization: Organization
    ):
        """Test getting audit logs with pagination."""
        repo = AuditRepository(db_session)

        # Create multiple logs
        for i in range(5):
            await repo.create_audit_log(
                action=f"action_{i}",
                organization_id=test_organization.id,
                user_id=test_user.id,
                status="success",
            )

        # Get paginated logs
        logs, total = await repo.get_audit_logs_paginated(
            page=1, size=3, organization_id=test_organization.id
        )

        assert len(logs) <= 3
        assert total >= 5

    async def test_get_audit_logs_by_user(
        self, db_session: AsyncSession, test_user: User, test_organization: Organization
    ):
        """Test getting audit logs by user."""
        repo = AuditRepository(db_session)

        # Create log
        await repo.create_audit_log(
            action="test_action",
            organization_id=test_organization.id,
            user_id=test_user.id,
            status="success",
        )

        # Get logs
        logs = await repo.get_audit_logs_by_user(test_user.id, test_organization.id)

        assert len(logs) >= 1
        assert all(log.user_id == test_user.id for log in logs)

    async def test_get_audit_logs_by_action(
        self, db_session: AsyncSession, test_user: User, test_organization: Organization
    ):
        """Test getting audit logs by action."""
        repo = AuditRepository(db_session)

        action = "specific_action"

        # Create log
        await repo.create_audit_log(
            action=action,
            organization_id=test_organization.id,
            user_id=test_user.id,
            status="success",
        )

        # Get logs
        logs = await repo.get_audit_logs_by_action(action, test_organization.id)

        assert len(logs) >= 1
        assert all(log.action == action for log in logs)

    async def test_get_failed_operations(
        self, db_session: AsyncSession, test_user: User, test_organization: Organization
    ):
        """Test getting failed operations."""
        repo = AuditRepository(db_session)

        # Create failed log
        await repo.create_audit_log(
            action="failed_action",
            organization_id=test_organization.id,
            user_id=test_user.id,
            status="failure",
            error_message="Test error",
        )

        # Get failed logs
        logs = await repo.get_failed_operations(test_organization.id)

        assert len(logs) >= 1
        assert all(log.status == "failure" for log in logs)

    async def test_get_audit_statistics(
        self, db_session: AsyncSession, test_user: User, test_organization: Organization
    ):
        """Test getting audit statistics."""
        repo = AuditRepository(db_session)

        # Create multiple logs
        for i in range(10):
            await repo.create_audit_log(
                action="test_action",
                organization_id=test_organization.id,
                user_id=test_user.id,
                status="success" if i < 8 else "failure",
            )

        # Get statistics
        stats = await repo.get_audit_statistics(test_organization.id)

        assert stats["total_operations"] >= 10
        assert stats["failed_operations"] >= 2
        assert stats["success_rate"] > 0
        assert stats["unique_users"] >= 1
        assert len(stats["top_actions"]) > 0
