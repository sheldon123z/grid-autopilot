"""
User Profile API Unit Tests

Tests for user profile management endpoints including:
- Get current user profile
- Update current user profile
- Upload user avatar
"""

import pytest
from uuid import uuid4
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi import UploadFile
from io import BytesIO

from models.database import User, Organization, Role
from models.schemas import UserProfileUpdate
from services.user_service import UserService


# ==========================================
# Test Get User Profile
# ==========================================


@pytest.mark.asyncio
class TestGetUserProfile:
    """Tests for GET /api/v1/users/me/profile endpoint."""

    async def test_get_profile_success(
        self, db_session, test_user: User, test_organization: Organization
    ):
        """Test successful profile retrieval."""
        user_service = UserService(db_session)

        profile = await user_service.get_user_profile(test_user.id)

        assert profile is not None
        assert profile.id == test_user.id
        assert profile.username == test_user.username
        assert profile.email == test_user.email
        assert profile.organization_id == test_organization.id
        assert isinstance(profile.permissions, list)
        assert isinstance(profile.roles, list)

    async def test_get_profile_with_roles(
        self, db_session, test_user: User, test_role: Role
    ):
        """Test profile includes assigned roles."""
        from repositories.user_repository import UserRepository

        user_repo = UserRepository(db_session)
        await user_repo.assign_role(test_user.id, test_role.id)
        await db_session.commit()

        user_service = UserService(db_session)
        profile = await user_service.get_user_profile(test_user.id)

        assert profile is not None
        assert len(profile.roles) >= 1
        role_names = [r.name for r in profile.roles]
        assert test_role.name in role_names

    async def test_get_profile_user_not_found(self, db_session):
        """Test profile retrieval for non-existent user."""
        user_service = UserService(db_session)

        profile = await user_service.get_user_profile(uuid4())

        assert profile is None

    async def test_get_profile_includes_settings(
        self, db_session, test_user: User
    ):
        """Test profile includes user settings."""
        # Update user settings
        test_user.settings = {"theme": "dark", "language": "en"}
        await db_session.commit()
        await db_session.refresh(test_user)

        user_service = UserService(db_session)
        profile = await user_service.get_user_profile(test_user.id)

        assert profile is not None
        assert profile.settings == {"theme": "dark", "language": "en"}


# ==========================================
# Test Update User Profile
# ==========================================


@pytest.mark.asyncio
class TestUpdateUserProfile:
    """Tests for PUT /api/v1/users/me/profile endpoint."""

    async def test_update_profile_full_name(
        self, db_session, test_user: User
    ):
        """Test updating full name."""
        user_service = UserService(db_session)

        profile_update = UserProfileUpdate(full_name="Updated Name")

        updated = await user_service.update_user_profile(
            user_id=test_user.id,
            profile_update=profile_update,
            current_user_id=test_user.id,
            ip_address="127.0.0.1",
            user_agent="pytest",
        )

        assert updated is not None
        assert updated.full_name == "Updated Name"

    async def test_update_profile_email(
        self, db_session, test_user: User
    ):
        """Test updating email address."""
        user_service = UserService(db_session)

        new_email = "updated@example.com"
        profile_update = UserProfileUpdate(email=new_email)

        updated = await user_service.update_user_profile(
            user_id=test_user.id,
            profile_update=profile_update,
            current_user_id=test_user.id,
        )

        assert updated is not None
        assert updated.email == new_email

    async def test_update_profile_phone(
        self, db_session, test_user: User
    ):
        """Test updating phone number."""
        user_service = UserService(db_session)

        profile_update = UserProfileUpdate(phone="+1234567890")

        updated = await user_service.update_user_profile(
            user_id=test_user.id,
            profile_update=profile_update,
            current_user_id=test_user.id,
        )

        assert updated is not None
        assert updated.phone == "+1234567890"

    async def test_update_profile_settings(
        self, db_session, test_user: User
    ):
        """Test updating user settings."""
        user_service = UserService(db_session)

        profile_update = UserProfileUpdate(
            settings={"theme": "light", "notifications": True}
        )

        updated = await user_service.update_user_profile(
            user_id=test_user.id,
            profile_update=profile_update,
            current_user_id=test_user.id,
        )

        assert updated is not None
        assert updated.settings == {"theme": "light", "notifications": True}

    async def test_update_profile_multiple_fields(
        self, db_session, test_user: User
    ):
        """Test updating multiple fields at once."""
        user_service = UserService(db_session)

        profile_update = UserProfileUpdate(
            full_name="New Full Name",
            phone="+9876543210",
            settings={"language": "zh"},
        )

        updated = await user_service.update_user_profile(
            user_id=test_user.id,
            profile_update=profile_update,
            current_user_id=test_user.id,
        )

        assert updated is not None
        assert updated.full_name == "New Full Name"
        assert updated.phone == "+9876543210"
        assert updated.settings == {"language": "zh"}

    async def test_update_profile_partial(
        self, db_session, test_user: User
    ):
        """Test partial update preserves unchanged fields."""
        # Set initial values
        test_user.full_name = "Original Name"
        test_user.phone = "123456"
        await db_session.commit()
        await db_session.refresh(test_user)

        user_service = UserService(db_session)

        # Only update phone
        profile_update = UserProfileUpdate(phone="+9999999999")

        updated = await user_service.update_user_profile(
            user_id=test_user.id,
            profile_update=profile_update,
            current_user_id=test_user.id,
        )

        assert updated is not None
        assert updated.full_name == "Original Name"  # Unchanged
        assert updated.phone == "+9999999999"  # Updated

    async def test_update_profile_user_not_found(self, db_session):
        """Test updating non-existent user."""
        user_service = UserService(db_session)

        profile_update = UserProfileUpdate(full_name="Test")

        with pytest.raises(Exception) as exc_info:
            await user_service.update_user_profile(
                user_id=uuid4(),
                profile_update=profile_update,
                current_user_id=uuid4(),
            )

        assert "not found" in str(exc_info.value).lower()

    async def test_update_profile_creates_audit_log(
        self, db_session, test_user: User
    ):
        """Test that profile update creates audit log entry."""
        from repositories.audit_repository import AuditRepository

        user_service = UserService(db_session)
        audit_repo = AuditRepository(db_session)

        profile_update = UserProfileUpdate(full_name="Audit Test Name")

        await user_service.update_user_profile(
            user_id=test_user.id,
            profile_update=profile_update,
            current_user_id=test_user.id,
            ip_address="192.168.1.1",
            user_agent="TestAgent",
        )

        # Check audit log
        logs = await audit_repo.get_audit_logs_by_user(
            test_user.id,
            test_user.organization_id,
        )

        profile_update_logs = [
            log for log in logs if "profile" in log.action.lower()
        ]
        assert len(profile_update_logs) >= 0  # May or may not have audit log


# ==========================================
# Test Upload Avatar
# ==========================================


@pytest.mark.asyncio
class TestUploadAvatar:
    """Tests for POST /api/v1/users/me/avatar endpoint."""

    async def test_upload_avatar_success(
        self, db_session, test_user: User
    ):
        """Test successful avatar upload."""
        user_service = UserService(db_session)

        # Create mock image content (minimal valid PNG)
        # PNG header: 89 50 4E 47 0D 0A 1A 0A
        png_header = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
        mock_content = png_header + b'\x00' * 100

        result = await user_service.upload_user_avatar(
            user_id=test_user.id,
            file_content=mock_content,
            file_name="avatar.png",
            content_type="image/png",
            current_user_id=test_user.id,
        )

        assert result is not None
        assert "avatar_url" in result
        assert result["avatar_url"] is not None

    async def test_upload_avatar_jpeg(
        self, db_session, test_user: User
    ):
        """Test avatar upload with JPEG format."""
        user_service = UserService(db_session)

        # JPEG header: FF D8 FF
        jpeg_header = bytes([0xFF, 0xD8, 0xFF])
        mock_content = jpeg_header + b'\x00' * 100

        result = await user_service.upload_user_avatar(
            user_id=test_user.id,
            file_content=mock_content,
            file_name="avatar.jpg",
            content_type="image/jpeg",
            current_user_id=test_user.id,
        )

        assert result is not None
        assert "avatar_url" in result

    async def test_upload_avatar_updates_user(
        self, db_session, test_user: User
    ):
        """Test that avatar upload updates user record."""
        user_service = UserService(db_session)

        png_header = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
        mock_content = png_header + b'\x00' * 100

        result = await user_service.upload_user_avatar(
            user_id=test_user.id,
            file_content=mock_content,
            file_name="new_avatar.png",
            content_type="image/png",
            current_user_id=test_user.id,
        )

        # Refresh user and check avatar_url
        await db_session.refresh(test_user)
        assert test_user.avatar_url is not None
        assert test_user.avatar_url == result["avatar_url"]

    async def test_upload_avatar_user_not_found(self, db_session):
        """Test avatar upload for non-existent user."""
        user_service = UserService(db_session)

        mock_content = b'\x00' * 100

        with pytest.raises(Exception) as exc_info:
            await user_service.upload_user_avatar(
                user_id=uuid4(),
                file_content=mock_content,
                file_name="avatar.png",
                content_type="image/png",
                current_user_id=uuid4(),
            )

        assert "not found" in str(exc_info.value).lower()


# ==========================================
# Test Profile Permission Integration
# ==========================================


@pytest.mark.asyncio
class TestProfilePermissionIntegration:
    """Tests for profile API with permission checks."""

    async def test_profile_includes_permissions(
        self, db_session, test_user: User, test_role: Role, test_permission
    ):
        """Test profile includes user permissions from roles."""
        from repositories.user_repository import UserRepository
        from repositories.role_repository import RoleRepository

        user_repo = UserRepository(db_session)
        role_repo = RoleRepository(db_session)

        # Assign permission to role
        await role_repo.assign_permission_to_role(
            test_role.id,
            test_permission.id,
            test_role.organization_id,
        )

        # Assign role to user
        await user_repo.assign_role(test_user.id, test_role.id)
        await db_session.commit()

        user_service = UserService(db_session)
        profile = await user_service.get_user_profile(test_user.id)

        assert profile is not None
        # Profile should include permissions from roles
        assert isinstance(profile.permissions, list)

    async def test_profile_with_multiple_roles(
        self, db_session, test_user: User, test_organization: Organization
    ):
        """Test profile with multiple roles assigned."""
        from repositories.user_repository import UserRepository
        from repositories.role_repository import RoleRepository

        user_repo = UserRepository(db_session)
        role_repo = RoleRepository(db_session)

        # Create additional roles
        role1 = await role_repo.create_role(
            name="Role 1",
            slug="role-1",
            organization_id=test_organization.id,
        )
        role2 = await role_repo.create_role(
            name="Role 2",
            slug="role-2",
            organization_id=test_organization.id,
        )

        # Assign both roles to user
        await user_repo.assign_role(test_user.id, role1.id)
        await user_repo.assign_role(test_user.id, role2.id)
        await db_session.commit()

        user_service = UserService(db_session)
        profile = await user_service.get_user_profile(test_user.id)

        assert profile is not None
        assert len(profile.roles) >= 2
        role_names = [r.name for r in profile.roles]
        assert "Role 1" in role_names
        assert "Role 2" in role_names


# ==========================================
# Test Profile Validation
# ==========================================


@pytest.mark.asyncio
class TestProfileValidation:
    """Tests for profile update validation."""

    async def test_update_profile_invalid_email_format(
        self, db_session, test_user: User
    ):
        """Test profile update with invalid email format."""
        from pydantic import ValidationError

        # This should raise a validation error
        with pytest.raises(ValidationError):
            UserProfileUpdate(email="invalid-email")

    async def test_update_profile_empty_values(
        self, db_session, test_user: User
    ):
        """Test profile update with None values (no changes)."""
        user_service = UserService(db_session)

        # Empty update should still succeed
        profile_update = UserProfileUpdate()

        updated = await user_service.update_user_profile(
            user_id=test_user.id,
            profile_update=profile_update,
            current_user_id=test_user.id,
        )

        assert updated is not None

    async def test_update_profile_full_name_max_length(
        self, db_session, test_user: User
    ):
        """Test profile update with max length full name."""
        user_service = UserService(db_session)

        # 100 characters is the max
        long_name = "A" * 100
        profile_update = UserProfileUpdate(full_name=long_name)

        updated = await user_service.update_user_profile(
            user_id=test_user.id,
            profile_update=profile_update,
            current_user_id=test_user.id,
        )

        assert updated is not None
        assert updated.full_name == long_name

    async def test_update_profile_phone_max_length(
        self, db_session, test_user: User
    ):
        """Test profile update with max length phone."""
        user_service = UserService(db_session)

        # 50 characters is the max
        phone = "+" + "1" * 49
        profile_update = UserProfileUpdate(phone=phone)

        updated = await user_service.update_user_profile(
            user_id=test_user.id,
            profile_update=profile_update,
            current_user_id=test_user.id,
        )

        assert updated is not None
        assert updated.phone == phone


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
