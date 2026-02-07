"""
Permission System

Provides role-based access control for the Grid Autopilot system.
"""

import functools
import logging
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class Permission(str, Enum):
    """Available permissions in the system."""

    # Data source permissions
    ALARM_READ = "alarm:read"
    ALARM_WRITE = "alarm:write"
    ALARM_DELETE = "alarm:delete"

    TOPOLOGY_READ = "topology:read"
    TOPOLOGY_WRITE = "topology:write"

    TIMESERIES_READ = "timeseries:read"
    TIMESERIES_WRITE = "timeseries:write"

    KNOWLEDGE_READ = "knowledge:read"
    KNOWLEDGE_WRITE = "knowledge:write"

    ASSET_READ = "asset:read"
    ASSET_WRITE = "asset:write"

    # Disposal action permissions
    TICKET_CREATE = "ticket:create"
    TICKET_SUBMIT = "ticket:submit"
    TICKET_DELETE = "ticket:delete"

    DISPOSAL_RECOMMEND = "disposal:recommend"
    DISPOSAL_EXECUTE = "disposal:execute"
    DISPOSAL_APPROVE = "disposal:approve"

    # Configuration permissions
    CONFIG_READ = "config:read"
    CONFIG_WRITE = "config:write"

    CRUISE_TEMPLATE_READ = "cruise_template:read"
    CRUISE_TEMPLATE_WRITE = "cruise_template:write"

    # Admin permissions
    USER_MANAGE = "user:manage"
    AUDIT_READ = "audit:read"
    SYSTEM_ADMIN = "system:admin"


class Role(str, Enum):
    """User roles in the system."""

    OPERATOR = "operator"  # Basic operations, read-only actions
    ENGINEER = "engineer"  # Can create tickets, run diagnostics
    SENIOR_ENGINEER = "senior_engineer"  # Can execute disposals
    ADMIN = "admin"  # Full system access


# Role to permissions mapping
ROLE_PERMISSIONS: Dict[Role, Set[Permission]] = {
    Role.OPERATOR: {
        Permission.ALARM_READ,
        Permission.TOPOLOGY_READ,
        Permission.TIMESERIES_READ,
        Permission.KNOWLEDGE_READ,
        Permission.ASSET_READ,
        Permission.CONFIG_READ,
        Permission.CRUISE_TEMPLATE_READ,
    },
    Role.ENGINEER: {
        # Includes all OPERATOR permissions
        Permission.ALARM_READ,
        Permission.ALARM_WRITE,
        Permission.TOPOLOGY_READ,
        Permission.TIMESERIES_READ,
        Permission.KNOWLEDGE_READ,
        Permission.KNOWLEDGE_WRITE,
        Permission.ASSET_READ,
        Permission.ASSET_WRITE,
        Permission.CONFIG_READ,
        Permission.CRUISE_TEMPLATE_READ,
        Permission.CRUISE_TEMPLATE_WRITE,
        Permission.TICKET_CREATE,
        Permission.DISPOSAL_RECOMMEND,
    },
    Role.SENIOR_ENGINEER: {
        # Includes all ENGINEER permissions
        Permission.ALARM_READ,
        Permission.ALARM_WRITE,
        Permission.ALARM_DELETE,
        Permission.TOPOLOGY_READ,
        Permission.TOPOLOGY_WRITE,
        Permission.TIMESERIES_READ,
        Permission.TIMESERIES_WRITE,
        Permission.KNOWLEDGE_READ,
        Permission.KNOWLEDGE_WRITE,
        Permission.ASSET_READ,
        Permission.ASSET_WRITE,
        Permission.CONFIG_READ,
        Permission.CONFIG_WRITE,
        Permission.CRUISE_TEMPLATE_READ,
        Permission.CRUISE_TEMPLATE_WRITE,
        Permission.TICKET_CREATE,
        Permission.TICKET_SUBMIT,
        Permission.DISPOSAL_RECOMMEND,
        Permission.DISPOSAL_EXECUTE,
    },
    Role.ADMIN: {
        # All permissions
        *Permission,
    },
}


class UserContext(BaseModel):
    """User context for permission checking."""

    user_id: str
    username: str
    roles: List[Role] = Field(default_factory=list)
    permissions: Set[Permission] = Field(default_factory=set)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def has_permission(self, permission: Permission) -> bool:
        """Check if user has a specific permission."""
        # Direct permission
        if permission in self.permissions:
            return True

        # Permission through role
        for role in self.roles:
            if permission in ROLE_PERMISSIONS.get(role, set()):
                return True

        return False

    def has_any_permission(self, permissions: List[Permission]) -> bool:
        """Check if user has any of the specified permissions."""
        return any(self.has_permission(p) for p in permissions)

    def has_all_permissions(self, permissions: List[Permission]) -> bool:
        """Check if user has all specified permissions."""
        return all(self.has_permission(p) for p in permissions)


class PermissionDeniedError(Exception):
    """Raised when a permission check fails."""

    def __init__(
        self,
        user_id: str,
        required_permission: Permission,
        message: Optional[str] = None,
    ):
        self.user_id = user_id
        self.required_permission = required_permission
        self.message = message or f"User {user_id} lacks permission: {required_permission.value}"
        super().__init__(self.message)


class PermissionChecker:
    """
    Service for checking user permissions.

    Can be used as a context manager or for direct checks.
    """

    def __init__(self, user_context: Optional[UserContext] = None):
        """
        Initialize PermissionChecker.

        Args:
            user_context: Optional default user context
        """
        self._user_context = user_context
        self._cached_permissions: Dict[str, Set[Permission]] = {}

    def set_user_context(self, context: UserContext) -> None:
        """Set the current user context."""
        self._user_context = context

    def get_user_permissions(self, user_context: UserContext) -> Set[Permission]:
        """Get all effective permissions for a user."""
        if user_context.user_id in self._cached_permissions:
            return self._cached_permissions[user_context.user_id]

        permissions = set(user_context.permissions)
        for role in user_context.roles:
            permissions.update(ROLE_PERMISSIONS.get(role, set()))

        self._cached_permissions[user_context.user_id] = permissions
        return permissions

    def check_permission(
        self,
        permission: Permission,
        user_context: Optional[UserContext] = None,
        raise_exception: bool = True,
    ) -> bool:
        """
        Check if user has a specific permission.

        Args:
            permission: Permission to check
            user_context: User context (uses default if not provided)
            raise_exception: Whether to raise exception on failure

        Returns:
            True if user has permission

        Raises:
            PermissionDeniedError: If user lacks permission and raise_exception is True
        """
        context = user_context or self._user_context
        if not context:
            if raise_exception:
                raise PermissionDeniedError(
                    user_id="unknown",
                    required_permission=permission,
                    message="No user context provided",
                )
            return False

        has_perm = context.has_permission(permission)

        if not has_perm:
            logger.warning(
                f"Permission denied: user={context.user_id}, " f"permission={permission.value}"
            )
            if raise_exception:
                raise PermissionDeniedError(
                    user_id=context.user_id,
                    required_permission=permission,
                )

        return has_perm

    def check_any_permission(
        self,
        permissions: List[Permission],
        user_context: Optional[UserContext] = None,
        raise_exception: bool = True,
    ) -> bool:
        """Check if user has any of the specified permissions."""
        context = user_context or self._user_context
        if not context:
            if raise_exception:
                raise PermissionDeniedError(
                    user_id="unknown",
                    required_permission=permissions[0],
                    message="No user context provided",
                )
            return False

        has_any = context.has_any_permission(permissions)

        if not has_any and raise_exception:
            raise PermissionDeniedError(
                user_id=context.user_id,
                required_permission=permissions[0],
                message=f"User {context.user_id} lacks all permissions: {[p.value for p in permissions]}",
            )

        return has_any


# Global permission checker instance
_global_checker: Optional[PermissionChecker] = None


def get_permission_checker() -> PermissionChecker:
    """Get the global permission checker instance."""
    global _global_checker
    if _global_checker is None:
        _global_checker = PermissionChecker()
    return _global_checker


def set_permission_checker(checker: PermissionChecker) -> None:
    """Set the global permission checker instance."""
    global _global_checker
    _global_checker = checker


def require_permission(permission: Permission) -> Callable:
    """
    Decorator to require a specific permission for a function.

    Usage:
        @require_permission(Permission.ALARM_READ)
        async def get_alarms(user_context: UserContext):
            ...

    Args:
        permission: Required permission

    Returns:
        Decorated function
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Try to find user_context in arguments
            user_context = kwargs.get("user_context")
            if user_context is None:
                for arg in args:
                    if isinstance(arg, UserContext):
                        user_context = arg
                        break

            checker = get_permission_checker()
            checker.check_permission(permission, user_context)
            return await func(*args, **kwargs)

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            user_context = kwargs.get("user_context")
            if user_context is None:
                for arg in args:
                    if isinstance(arg, UserContext):
                        user_context = arg
                        break

            checker = get_permission_checker()
            checker.check_permission(permission, user_context)
            return func(*args, **kwargs)

        # Return appropriate wrapper based on function type
        if asyncio_iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def asyncio_iscoroutinefunction(func: Callable) -> bool:
    """Check if function is a coroutine function."""
    import asyncio

    return asyncio.iscoroutinefunction(func)


def get_roles_for_permission(permission: Permission) -> List[Role]:
    """Get all roles that have a given permission.

    Args:
        permission: The permission to check

    Returns:
        List of roles that have the permission
    """
    return [
        role for role, perms in ROLE_PERMISSIONS.items()
        if permission in perms
    ]


def validate_permission_string(perm_str: str) -> Optional[Permission]:
    """Validate and convert a permission string to a Permission enum.

    Args:
        perm_str: The permission string (e.g., "alarm:read")

    Returns:
        The Permission enum value, or None if invalid
    """
    try:
        return Permission(perm_str)
    except ValueError:
        return None
