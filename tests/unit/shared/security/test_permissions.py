"""
Tests for permissions module.
"""

import pytest

from shared.security.permissions import (ROLE_PERMISSIONS, Permission,
                                         PermissionChecker,
                                         PermissionDeniedError, Role,
                                         UserContext, require_permission)


class TestPermissionEnum:
    """Tests for Permission enum."""

    def test_permission_values(self):
        """Test permission enum values."""
        assert Permission.ALARM_READ.value == "alarm:read"
        assert Permission.DISPOSAL_EXECUTE.value == "disposal:execute"
        assert Permission.SYSTEM_ADMIN.value == "system:admin"

    def test_permission_categories(self):
        """Test that permissions cover all categories."""
        # Data source permissions
        assert Permission.ALARM_READ is not None
        assert Permission.TOPOLOGY_READ is not None
        assert Permission.TIMESERIES_READ is not None

        # Disposal permissions
        assert Permission.DISPOSAL_RECOMMEND is not None
        assert Permission.DISPOSAL_EXECUTE is not None

        # Admin permissions
        assert Permission.SYSTEM_ADMIN is not None


class TestRoleEnum:
    """Tests for Role enum."""

    def test_role_values(self):
        """Test role enum values."""
        assert Role.OPERATOR.value == "operator"
        assert Role.ENGINEER.value == "engineer"
        assert Role.SENIOR_ENGINEER.value == "senior_engineer"
        assert Role.ADMIN.value == "admin"

    def test_role_count(self):
        """Test expected number of roles."""
        assert len(Role) == 4


class TestRolePermissions:
    """Tests for role to permission mappings."""

    def test_operator_permissions(self):
        """Test operator role permissions."""
        perms = ROLE_PERMISSIONS[Role.OPERATOR]

        # Should have read permissions
        assert Permission.ALARM_READ in perms
        assert Permission.TOPOLOGY_READ in perms
        assert Permission.TIMESERIES_READ in perms

        # Should not have write permissions
        assert Permission.ALARM_WRITE not in perms
        assert Permission.DISPOSAL_EXECUTE not in perms

    def test_engineer_permissions(self):
        """Test engineer role permissions."""
        perms = ROLE_PERMISSIONS[Role.ENGINEER]

        # Should have read and some write permissions
        assert Permission.ALARM_READ in perms
        assert Permission.ALARM_WRITE in perms
        assert Permission.TICKET_CREATE in perms
        assert Permission.DISPOSAL_RECOMMEND in perms

        # Should not have execute permissions
        assert Permission.DISPOSAL_EXECUTE not in perms

    def test_senior_engineer_permissions(self):
        """Test senior engineer role permissions."""
        perms = ROLE_PERMISSIONS[Role.SENIOR_ENGINEER]

        # Should have execute permissions
        assert Permission.DISPOSAL_EXECUTE in perms
        assert Permission.TICKET_SUBMIT in perms

    def test_admin_permissions(self):
        """Test admin role has all permissions."""
        perms = ROLE_PERMISSIONS[Role.ADMIN]

        # Admin should have all permissions
        for perm in Permission:
            assert perm in perms


class TestUserContext:
    """Tests for UserContext model."""

    def test_create_user_context(self):
        """Test creating a user context."""
        context = UserContext(
            user_id="user-001",
            username="testuser",
        )

        assert context.user_id == "user-001"
        assert context.username == "testuser"
        assert context.roles == []
        assert len(context.permissions) == 0

    def test_user_context_with_roles(self):
        """Test user context with roles."""
        context = UserContext(
            user_id="user-001",
            username="testuser",
            roles=[Role.ENGINEER],
        )

        assert Role.ENGINEER in context.roles

    def test_user_context_with_direct_permissions(self):
        """Test user context with direct permissions."""
        context = UserContext(
            user_id="user-001",
            username="testuser",
            permissions={Permission.ALARM_READ, Permission.ALARM_WRITE},
        )

        assert Permission.ALARM_READ in context.permissions
        assert Permission.ALARM_WRITE in context.permissions

    def test_has_permission_direct(self):
        """Test checking direct permission."""
        context = UserContext(
            user_id="user-001",
            username="testuser",
            permissions={Permission.ALARM_READ},
        )

        assert context.has_permission(Permission.ALARM_READ) is True
        assert context.has_permission(Permission.ALARM_WRITE) is False

    def test_has_permission_through_role(self):
        """Test checking permission through role."""
        context = UserContext(
            user_id="user-001",
            username="testuser",
            roles=[Role.ENGINEER],
        )

        assert context.has_permission(Permission.ALARM_READ) is True
        assert context.has_permission(Permission.TICKET_CREATE) is True
        assert context.has_permission(Permission.DISPOSAL_EXECUTE) is False

    def test_has_any_permission(self):
        """Test checking any of multiple permissions."""
        context = UserContext(
            user_id="user-001",
            username="testuser",
            roles=[Role.OPERATOR],
        )

        # Operator has ALARM_READ but not ALARM_WRITE
        assert (
            context.has_any_permission(
                [
                    Permission.ALARM_READ,
                    Permission.ALARM_WRITE,
                ]
            )
            is True
        )

        assert (
            context.has_any_permission(
                [
                    Permission.DISPOSAL_EXECUTE,
                    Permission.SYSTEM_ADMIN,
                ]
            )
            is False
        )

    def test_has_all_permissions(self):
        """Test checking all permissions."""
        context = UserContext(
            user_id="user-001",
            username="testuser",
            roles=[Role.OPERATOR],
        )

        assert (
            context.has_all_permissions(
                [
                    Permission.ALARM_READ,
                    Permission.TOPOLOGY_READ,
                ]
            )
            is True
        )

        assert (
            context.has_all_permissions(
                [
                    Permission.ALARM_READ,
                    Permission.ALARM_WRITE,
                ]
            )
            is False
        )


class TestPermissionChecker:
    """Tests for PermissionChecker service."""

    @pytest.fixture
    def operator_context(self):
        """Create an operator user context."""
        return UserContext(
            user_id="user-001",
            username="operator",
            roles=[Role.OPERATOR],
        )

    @pytest.fixture
    def admin_context(self):
        """Create an admin user context."""
        return UserContext(
            user_id="admin-001",
            username="admin",
            roles=[Role.ADMIN],
        )

    @pytest.fixture
    def checker(self):
        """Create a permission checker."""
        return PermissionChecker()

    def test_create_checker(self, checker):
        """Test creating a permission checker."""
        assert checker is not None

    def test_set_user_context(self, checker, operator_context):
        """Test setting user context."""
        checker.set_user_context(operator_context)
        assert checker._user_context is operator_context

    def test_get_user_permissions(self, checker, operator_context):
        """Test getting all effective permissions."""
        perms = checker.get_user_permissions(operator_context)

        assert Permission.ALARM_READ in perms
        assert Permission.TOPOLOGY_READ in perms

    def test_check_permission_success(self, checker, operator_context):
        """Test successful permission check."""
        result = checker.check_permission(
            Permission.ALARM_READ,
            operator_context,
            raise_exception=False,
        )
        assert result is True

    def test_check_permission_failure(self, checker, operator_context):
        """Test failed permission check."""
        result = checker.check_permission(
            Permission.DISPOSAL_EXECUTE,
            operator_context,
            raise_exception=False,
        )
        assert result is False

    def test_check_permission_raises(self, checker, operator_context):
        """Test permission check raises exception."""
        with pytest.raises(PermissionDeniedError) as exc_info:
            checker.check_permission(
                Permission.DISPOSAL_EXECUTE,
                operator_context,
                raise_exception=True,
            )

        assert exc_info.value.user_id == "user-001"
        assert exc_info.value.required_permission == Permission.DISPOSAL_EXECUTE

    def test_check_permission_no_context(self, checker):
        """Test permission check without context."""
        with pytest.raises(PermissionDeniedError):
            checker.check_permission(Permission.ALARM_READ)

    def test_check_any_permission(self, checker, operator_context):
        """Test checking any of multiple permissions."""
        result = checker.check_any_permission(
            [Permission.ALARM_READ, Permission.ALARM_WRITE],
            operator_context,
            raise_exception=False,
        )
        assert result is True

        result = checker.check_any_permission(
            [Permission.DISPOSAL_EXECUTE, Permission.SYSTEM_ADMIN],
            operator_context,
            raise_exception=False,
        )
        assert result is False


class TestPermissionDeniedError:
    """Tests for PermissionDeniedError."""

    def test_create_error(self):
        """Test creating permission denied error."""
        error = PermissionDeniedError(
            user_id="user-001",
            required_permission=Permission.ALARM_WRITE,
        )

        assert error.user_id == "user-001"
        assert error.required_permission == Permission.ALARM_WRITE
        assert "user-001" in str(error)
        assert "alarm:write" in str(error)

    def test_custom_message(self):
        """Test error with custom message."""
        error = PermissionDeniedError(
            user_id="user-001",
            required_permission=Permission.ALARM_WRITE,
            message="Custom error message",
        )

        assert error.message == "Custom error message"


class TestRequirePermissionDecorator:
    """Tests for require_permission decorator."""

    def test_sync_function_success(self):
        """Test decorator on sync function with permission."""

        @require_permission(Permission.ALARM_READ)
        def test_func(user_context: UserContext):
            return "success"

        context = UserContext(
            user_id="user-001",
            username="test",
            roles=[Role.OPERATOR],
        )

        result = test_func(user_context=context)
        assert result == "success"

    def test_sync_function_denied(self):
        """Test decorator on sync function without permission."""

        @require_permission(Permission.DISPOSAL_EXECUTE)
        def test_func(user_context: UserContext):
            return "success"

        context = UserContext(
            user_id="user-001",
            username="test",
            roles=[Role.OPERATOR],
        )

        with pytest.raises(PermissionDeniedError):
            test_func(user_context=context)

    @pytest.mark.asyncio
    async def test_async_function_success(self):
        """Test decorator on async function with permission."""

        @require_permission(Permission.ALARM_READ)
        async def test_func(user_context: UserContext):
            return "success"

        context = UserContext(
            user_id="user-001",
            username="test",
            roles=[Role.OPERATOR],
        )

        result = await test_func(user_context=context)
        assert result == "success"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
