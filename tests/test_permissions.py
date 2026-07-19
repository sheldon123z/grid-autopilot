"""
Permission System Unit Tests

Tests cover:
- Role-permission mapping completeness
- UserContext permission checks (direct, via role, any, all)
- PermissionChecker with and without user context
- require_permission decorator (sync and async)
- PermissionDeniedError formatting
- Helper functions: get_roles_for_permission, validate_permission_string
- Global checker lifecycle
"""

import asyncio
from unittest.mock import patch

import pytest

from shared.security.permissions import (ROLE_PERMISSIONS, Permission,
                                         PermissionChecker,
                                         PermissionDeniedError, Role,
                                         UserContext, get_permission_checker,
                                         get_roles_for_permission,
                                         require_permission,
                                         set_permission_checker,
                                         validate_permission_string)

# ============================================================================
# Helpers
# ============================================================================


def _make_user(
    user_id="user-1",
    username="testuser",
    roles=None,
    permissions=None,
):
    """Create a UserContext."""
    return UserContext(
        user_id=user_id,
        username=username,
        roles=roles or [],
        permissions=permissions or set(),
    )


# ============================================================================
# Role-Permission Mapping
# ============================================================================


class TestRolePermissionMapping:
    """Tests for the ROLE_PERMISSIONS configuration."""

    def test_all_roles_have_permissions(self):
        """Every Role enum value has a permissions entry."""
        for role in Role:
            assert role in ROLE_PERMISSIONS, f"Missing permissions for role: {role}"

    def test_admin_has_all_permissions(self):
        """Admin role includes all permissions."""
        admin_perms = ROLE_PERMISSIONS[Role.ADMIN]
        for perm in Permission:
            assert perm in admin_perms, f"Admin missing permission: {perm}"

    def test_operator_read_only(self):
        """Operator role only has read permissions."""
        operator_perms = ROLE_PERMISSIONS[Role.OPERATOR]
        for perm in operator_perms:
            assert "read" in perm.value.lower() or perm.value in (
                "config:read",
                "cruise_template:read",
            ), f"Operator has non-read permission: {perm}"

    def test_engineer_has_operator_read_permissions(self):
        """Engineer has at least all operator read permissions."""
        op_perms = ROLE_PERMISSIONS[Role.OPERATOR]
        eng_perms = ROLE_PERMISSIONS[Role.ENGINEER]
        for perm in op_perms:
            assert perm in eng_perms, f"Engineer missing operator perm: {perm}"

    def test_senior_engineer_has_engineer_permissions(self):
        """Senior engineer has at least all engineer permissions."""
        eng_perms = ROLE_PERMISSIONS[Role.ENGINEER]
        sr_perms = ROLE_PERMISSIONS[Role.SENIOR_ENGINEER]
        for perm in eng_perms:
            assert perm in sr_perms, f"Senior missing engineer perm: {perm}"

    def test_disposal_execute_requires_senior_or_above(self):
        """DISPOSAL_EXECUTE is not available to operator or engineer."""
        assert Permission.DISPOSAL_EXECUTE not in ROLE_PERMISSIONS[Role.OPERATOR]
        assert Permission.DISPOSAL_EXECUTE not in ROLE_PERMISSIONS[Role.ENGINEER]
        assert Permission.DISPOSAL_EXECUTE in ROLE_PERMISSIONS[Role.SENIOR_ENGINEER]


# ============================================================================
# UserContext Permission Checks
# ============================================================================


class TestUserContext:
    """Tests for UserContext permission checking."""

    def test_direct_permission(self):
        """User with directly granted permission."""
        user = _make_user(permissions={Permission.ALARM_READ})
        assert user.has_permission(Permission.ALARM_READ) is True
        assert user.has_permission(Permission.ALARM_WRITE) is False

    def test_permission_via_role(self):
        """User gets permission through assigned role."""
        user = _make_user(roles=[Role.OPERATOR])
        assert user.has_permission(Permission.ALARM_READ) is True
        assert user.has_permission(Permission.ALARM_WRITE) is False

    def test_multiple_roles(self):
        """User with multiple roles gets union of permissions."""
        user = _make_user(roles=[Role.OPERATOR, Role.ENGINEER])
        assert user.has_permission(Permission.ALARM_READ) is True
        assert user.has_permission(Permission.TICKET_CREATE) is True

    def test_has_any_permission(self):
        """has_any_permission returns True if any matches."""
        user = _make_user(roles=[Role.OPERATOR])
        assert user.has_any_permission([Permission.ALARM_READ, Permission.ALARM_WRITE]) is True
        assert (
            user.has_any_permission([Permission.ALARM_WRITE, Permission.DISPOSAL_EXECUTE]) is False
        )

    def test_has_all_permissions(self):
        """has_all_permissions returns True only if all match."""
        user = _make_user(roles=[Role.ENGINEER])
        assert user.has_all_permissions([Permission.ALARM_READ, Permission.TICKET_CREATE]) is True
        assert (
            user.has_all_permissions([Permission.ALARM_READ, Permission.DISPOSAL_EXECUTE]) is False
        )

    def test_no_roles_no_permissions(self):
        """User without roles or permissions has nothing."""
        user = _make_user()
        assert user.has_permission(Permission.ALARM_READ) is False

    def test_admin_has_everything(self):
        """Admin user has all permissions."""
        user = _make_user(roles=[Role.ADMIN])
        for perm in Permission:
            assert user.has_permission(perm) is True, f"Admin missing: {perm}"


# ============================================================================
# PermissionChecker
# ============================================================================


class TestPermissionChecker:
    """Tests for PermissionChecker service."""

    def test_check_permission_success(self):
        """check_permission returns True for authorized user."""
        user = _make_user(roles=[Role.OPERATOR])
        checker = PermissionChecker(user_context=user)
        assert checker.check_permission(Permission.ALARM_READ) is True

    def test_check_permission_denied_raises(self):
        """check_permission raises PermissionDeniedError when denied."""
        user = _make_user(roles=[Role.OPERATOR])
        checker = PermissionChecker(user_context=user)

        with pytest.raises(PermissionDeniedError) as exc_info:
            checker.check_permission(Permission.DISPOSAL_EXECUTE)

        assert "user-1" in str(exc_info.value)
        assert "disposal:execute" in str(exc_info.value)

    def test_check_permission_no_raise(self):
        """check_permission returns False instead of raising."""
        user = _make_user(roles=[Role.OPERATOR])
        checker = PermissionChecker(user_context=user)
        assert checker.check_permission(Permission.DISPOSAL_EXECUTE, raise_exception=False) is False

    def test_check_permission_no_context_raises(self):
        """check_permission without user context raises."""
        checker = PermissionChecker()
        with pytest.raises(PermissionDeniedError, match="No user context"):
            checker.check_permission(Permission.ALARM_READ)

    def test_check_permission_no_context_no_raise(self):
        """check_permission without context returns False."""
        checker = PermissionChecker()
        assert checker.check_permission(Permission.ALARM_READ, raise_exception=False) is False

    def test_check_permission_explicit_context(self):
        """check_permission with explicit context overrides default."""
        default_user = _make_user(roles=[Role.OPERATOR])
        admin_user = _make_user(user_id="admin", roles=[Role.ADMIN])

        checker = PermissionChecker(user_context=default_user)

        # Default context: operator can't execute disposal
        assert checker.check_permission(Permission.DISPOSAL_EXECUTE, raise_exception=False) is False

        # Explicit context: admin can
        assert (
            checker.check_permission(Permission.DISPOSAL_EXECUTE, user_context=admin_user) is True
        )

    def test_set_user_context(self):
        """set_user_context changes the default context."""
        checker = PermissionChecker()
        user = _make_user(roles=[Role.ADMIN])
        checker.set_user_context(user)
        assert checker.check_permission(Permission.SYSTEM_ADMIN) is True

    def test_get_user_permissions_cached(self):
        """get_user_permissions caches results by user_id."""
        user = _make_user(roles=[Role.ENGINEER])
        checker = PermissionChecker()

        perms1 = checker.get_user_permissions(user)
        perms2 = checker.get_user_permissions(user)
        assert perms1 is perms2  # Same object (cached)

    def test_check_any_permission(self):
        """check_any_permission returns True if any permission matches."""
        user = _make_user(roles=[Role.OPERATOR])
        checker = PermissionChecker(user_context=user)

        assert (
            checker.check_any_permission([Permission.ALARM_READ, Permission.DISPOSAL_EXECUTE])
            is True
        )

    def test_check_any_permission_none_match_raises(self):
        """check_any_permission raises when none match."""
        user = _make_user(roles=[Role.OPERATOR])
        checker = PermissionChecker(user_context=user)

        with pytest.raises(PermissionDeniedError):
            checker.check_any_permission([Permission.DISPOSAL_EXECUTE, Permission.TICKET_CREATE])

    def test_check_any_permission_no_context(self):
        """check_any_permission without context raises."""
        checker = PermissionChecker()
        with pytest.raises(PermissionDeniedError, match="No user context"):
            checker.check_any_permission([Permission.ALARM_READ])


# ============================================================================
# PermissionDeniedError
# ============================================================================


class TestPermissionDeniedError:
    """Tests for PermissionDeniedError."""

    def test_default_message(self):
        """Default message includes user_id and permission."""
        err = PermissionDeniedError(
            user_id="usr-42",
            required_permission=Permission.ALARM_WRITE,
        )
        assert "usr-42" in str(err)
        assert "alarm:write" in str(err)

    def test_custom_message(self):
        """Custom message overrides default."""
        err = PermissionDeniedError(
            user_id="usr-1",
            required_permission=Permission.ALARM_READ,
            message="Custom denial message",
        )
        assert str(err) == "Custom denial message"

    def test_attributes(self):
        """Error attributes are accessible."""
        err = PermissionDeniedError(
            user_id="usr-1",
            required_permission=Permission.SYSTEM_ADMIN,
        )
        assert err.user_id == "usr-1"
        assert err.required_permission == Permission.SYSTEM_ADMIN


# ============================================================================
# require_permission Decorator
# ============================================================================


class TestRequirePermissionDecorator:
    """Tests for the require_permission decorator."""

    def teardown_method(self):
        """Reset global checker."""
        import shared.security.permissions as perm_module

        perm_module._global_checker = None

    def test_sync_function_authorized(self):
        """Decorated sync function executes when authorized."""

        @require_permission(Permission.ALARM_READ)
        def read_alarms(user_context):
            return "alarms"

        user = _make_user(roles=[Role.OPERATOR])
        result = read_alarms(user_context=user)
        assert result == "alarms"

    def test_sync_function_denied(self):
        """Decorated sync function raises when denied."""

        @require_permission(Permission.DISPOSAL_EXECUTE)
        def execute_disposal(user_context):
            return "executed"

        user = _make_user(roles=[Role.OPERATOR])
        with pytest.raises(PermissionDeniedError):
            execute_disposal(user_context=user)

    @pytest.mark.asyncio
    async def test_async_function_authorized(self):
        """Decorated async function executes when authorized."""

        @require_permission(Permission.TICKET_CREATE)
        async def create_ticket(user_context):
            return "ticket"

        user = _make_user(roles=[Role.ENGINEER])
        result = await create_ticket(user_context=user)
        assert result == "ticket"

    @pytest.mark.asyncio
    async def test_async_function_denied(self):
        """Decorated async function raises when denied."""

        @require_permission(Permission.SYSTEM_ADMIN)
        async def admin_action(user_context):
            return "admin"

        user = _make_user(roles=[Role.OPERATOR])
        with pytest.raises(PermissionDeniedError):
            await admin_action(user_context=user)

    def test_positional_user_context(self):
        """Decorator finds user_context in positional args."""

        @require_permission(Permission.ALARM_READ)
        def read_alarms(user_context):
            return "ok"

        user = _make_user(roles=[Role.OPERATOR])
        result = read_alarms(user)
        assert result == "ok"


# ============================================================================
# Helper Functions
# ============================================================================


class TestHelperFunctions:
    """Tests for module-level helper functions."""

    def test_get_roles_for_permission(self):
        """get_roles_for_permission returns all roles with that perm."""
        roles = get_roles_for_permission(Permission.ALARM_READ)
        assert Role.OPERATOR in roles
        assert Role.ADMIN in roles

    def test_get_roles_for_disposal_execute(self):
        """DISPOSAL_EXECUTE is only for senior_engineer and admin."""
        roles = get_roles_for_permission(Permission.DISPOSAL_EXECUTE)
        assert Role.OPERATOR not in roles
        assert Role.ENGINEER not in roles
        assert Role.SENIOR_ENGINEER in roles
        assert Role.ADMIN in roles

    def test_validate_permission_string_valid(self):
        """Valid permission string returns Permission enum."""
        result = validate_permission_string("alarm:read")
        assert result == Permission.ALARM_READ

    def test_validate_permission_string_invalid(self):
        """Invalid permission string returns None."""
        result = validate_permission_string("invalid:perm")
        assert result is None

    def test_validate_permission_string_all_values(self):
        """All Permission enum values validate successfully."""
        for perm in Permission:
            assert validate_permission_string(perm.value) == perm


# ============================================================================
# Global Checker
# ============================================================================


class TestGlobalChecker:
    """Tests for global PermissionChecker lifecycle."""

    def teardown_method(self):
        import shared.security.permissions as perm_module

        perm_module._global_checker = None

    def test_get_permission_checker_creates_default(self):
        """get_permission_checker creates a default instance."""
        checker = get_permission_checker()
        assert checker is not None

    def test_get_permission_checker_returns_same(self):
        """get_permission_checker returns the same instance."""
        c1 = get_permission_checker()
        c2 = get_permission_checker()
        assert c1 is c2

    def test_set_permission_checker(self):
        """set_permission_checker replaces the global instance."""
        custom = PermissionChecker()
        set_permission_checker(custom)
        assert get_permission_checker() is custom
