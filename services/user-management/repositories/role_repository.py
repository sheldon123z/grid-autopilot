"""
Role repository for role and permission management.
"""

import logging
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from shared.db.repositories import BaseRepository

from ..models.database import Role, RolePermission, UserRole

logger = logging.getLogger(__name__)


class RoleRepository(BaseRepository[Role]):
    """
    Repository for role management operations.

    Handles role CRUD operations, permission assignment, and user role management.
    All operations automatically filter by organization_id for multi-tenant isolation.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize role repository.

        Args:
            session: Database session
        """
        super().__init__(Role, session)

    async def create_role(
        self,
        name: str,
        slug: str,
        organization_id: int,
        description: str | None = None,
        permissions: dict | None = None,
        is_system: bool = False,
        is_default: bool = False,
    ) -> Role:
        """
        Create new role.

        Args:
            name: Role name
            slug: Role slug (unique within organization)
            organization_id: Organization ID
            description: Role description
            permissions: Permission dict
            is_system: System role flag
            is_default: Default role flag

        Returns:
            Created role instance

        Raises:
            ValueError: If role slug already exists in organization
        """
        try:
            # Check if slug exists in organization
            existing_role = await self.get_role_by_slug(slug, organization_id)
            if existing_role:
                raise ValueError(
                    f"Role slug '{slug}' already exists in organization {organization_id}"
                )

            role_data = {
                "name": name,
                "slug": slug,
                "organization_id": organization_id,
                "description": description,
                "permissions": permissions or {},
                "is_system": is_system,
                "is_default": is_default,
            }

            return await self.create(role_data, organization_id=organization_id)
        except Exception as e:
            logger.error(f"Error creating role: {e}")
            raise

    async def get_role_by_slug(
        self,
        slug: str,
        organization_id: int,
    ) -> Role | None:
        """
        Get role by slug within organization.

        Args:
            slug: Role slug
            organization_id: Organization ID

        Returns:
            Role instance or None if not found
        """
        try:
            query = select(Role).where(Role.slug == slug, Role.organization_id == organization_id)
            result = await self.session.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting role by slug '{slug}': {e}")
            raise

    async def get_roles_with_permissions(
        self,
        organization_id: int,
        include_system: bool = True,
    ) -> list[Role]:
        """
        Get roles with permissions loaded.

        Args:
            organization_id: Organization ID
            include_system: Include system roles if True

        Returns:
            List of roles with permissions
        """
        try:
            query = (
                select(Role)
                .where(Role.organization_id == organization_id)
                .options(joinedload(Role.role_permissions).joinedload(RolePermission.permission))
            )

            if not include_system:
                query = query.where(~Role.is_system)

            result = await self.session.execute(query)
            return list(result.unique().scalars().all())
        except Exception as e:
            logger.error(f"Error getting roles with permissions: {e}")
            raise

    async def get_role_with_permissions(
        self,
        role_id: int,
        organization_id: int | None = None,
    ) -> Role | None:
        """
        Get role with permissions loaded.

        Args:
            role_id: Role ID
            organization_id: Organization ID for filtering

        Returns:
            Role with permissions or None if not found
        """
        try:
            query = (
                select(Role)
                .where(Role.id == role_id)
                .options(joinedload(Role.role_permissions).joinedload(RolePermission.permission))
            )

            if organization_id is not None:
                query = query.where(Role.organization_id == organization_id)

            result = await self.session.execute(query)
            return result.unique().scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting role with permissions: {e}")
            raise

    async def assign_permission_to_role(
        self,
        role_id: int,
        permission_id: int,
        organization_id: int | None = None,
    ) -> RolePermission:
        """
        Assign permission to role.

        Args:
            role_id: Role ID
            permission_id: Permission ID
            organization_id: Organization ID for validation

        Returns:
            Created RolePermission instance

        Raises:
            ValueError: If role doesn't exist or permission already assigned
        """
        try:
            # Verify role exists
            role = await self.get_by_id(role_id, organization_id)
            if not role:
                raise ValueError(f"Role {role_id} not found")

            # Check if permission already assigned
            query = select(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id,
            )
            result = await self.session.execute(query)
            existing = result.scalar_one_or_none()

            if existing:
                raise ValueError(f"Permission {permission_id} already assigned to role {role_id}")

            # Create role-permission association
            role_permission = RolePermission(
                role_id=role_id,
                permission_id=permission_id,
            )
            self.session.add(role_permission)
            await self.session.flush()
            await self.session.refresh(role_permission)

            return role_permission
        except Exception as e:
            logger.error(f"Error assigning permission to role: {e}")
            raise

    async def assign_permissions_to_role(
        self,
        role_id: int,
        permission_ids: list[int],
        organization_id: int | None = None,
    ) -> list[RolePermission]:
        """
        Assign multiple permissions to role.

        Args:
            role_id: Role ID
            permission_ids: List of permission IDs
            organization_id: Organization ID for validation

        Returns:
            List of created RolePermission instances
        """
        try:
            # Verify role exists
            role = await self.get_by_id(role_id, organization_id)
            if not role:
                raise ValueError(f"Role {role_id} not found")

            # Get existing permissions
            query = select(RolePermission).where(RolePermission.role_id == role_id)
            result = await self.session.execute(query)
            existing_permissions = {rp.permission_id for rp in result.scalars().all()}

            # Create new associations
            role_permissions = []
            for permission_id in permission_ids:
                if permission_id not in existing_permissions:
                    role_permission = RolePermission(
                        role_id=role_id,
                        permission_id=permission_id,
                    )
                    self.session.add(role_permission)
                    role_permissions.append(role_permission)

            await self.session.flush()
            for rp in role_permissions:
                await self.session.refresh(rp)

            return role_permissions
        except Exception as e:
            logger.error(f"Error assigning permissions to role: {e}")
            raise

    async def remove_permission_from_role(
        self,
        role_id: int,
        permission_id: int,
        organization_id: int | None = None,
    ) -> bool:
        """
        Remove permission from role.

        Args:
            role_id: Role ID
            permission_id: Permission ID
            organization_id: Organization ID for validation

        Returns:
            True if removed, False if not found
        """
        try:
            # Verify role exists
            role = await self.get_by_id(role_id, organization_id)
            if not role:
                raise ValueError(f"Role {role_id} not found")

            # Delete role-permission association
            query = delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id,
            )
            result = await self.session.execute(query)
            await self.session.flush()

            return result.rowcount > 0
        except Exception as e:
            logger.error(f"Error removing permission from role: {e}")
            raise

    async def clear_role_permissions(
        self,
        role_id: int,
        organization_id: int | None = None,
    ) -> int:
        """
        Clear all permissions from role.

        Args:
            role_id: Role ID
            organization_id: Organization ID for validation

        Returns:
            Number of permissions removed
        """
        try:
            # Verify role exists
            role = await self.get_by_id(role_id, organization_id)
            if not role:
                raise ValueError(f"Role {role_id} not found")

            # Delete all role-permission associations
            query = delete(RolePermission).where(RolePermission.role_id == role_id)
            result = await self.session.execute(query)
            await self.session.flush()

            return result.rowcount
        except Exception as e:
            logger.error(f"Error clearing role permissions: {e}")
            raise

    async def get_user_roles(
        self,
        user_id: UUID,
        organization_id: int | None = None,
    ) -> list[Role]:
        """
        Get all roles for a user.

        Args:
            user_id: User ID
            organization_id: Organization ID for filtering

        Returns:
            List of roles
        """
        try:
            query = (
                select(Role)
                .join(UserRole, UserRole.role_id == Role.id)
                .where(UserRole.user_id == user_id)
            )

            if organization_id is not None:
                query = query.where(Role.organization_id == organization_id)

            result = await self.session.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting user roles: {e}")
            raise

    async def assign_role_to_user(
        self,
        user_id: UUID,
        role_id: int,
        organization_id: int,
        assigned_by: UUID | None = None,
    ) -> UserRole:
        """
        Assign role to user.

        Args:
            user_id: User ID
            role_id: Role ID
            organization_id: Organization ID
            assigned_by: User ID of who assigned the role

        Returns:
            Created UserRole instance

        Raises:
            ValueError: If role already assigned to user
        """
        try:
            # Check if role already assigned
            query = select(UserRole).where(
                UserRole.user_id == user_id,
                UserRole.role_id == role_id,
                UserRole.organization_id == organization_id,
            )
            result = await self.session.execute(query)
            existing = result.scalar_one_or_none()

            if existing:
                raise ValueError(f"Role {role_id} already assigned to user {user_id}")

            # Create user-role association
            user_role = UserRole(
                user_id=user_id,
                role_id=role_id,
                organization_id=organization_id,
                assigned_by=assigned_by,
            )
            self.session.add(user_role)
            await self.session.flush()
            await self.session.refresh(user_role)

            return user_role
        except Exception as e:
            logger.error(f"Error assigning role to user: {e}")
            raise

    async def remove_role_from_user(
        self,
        user_id: UUID,
        role_id: int,
        organization_id: int,
    ) -> bool:
        """
        Remove role from user.

        Args:
            user_id: User ID
            role_id: Role ID
            organization_id: Organization ID

        Returns:
            True if removed, False if not found
        """
        try:
            query = delete(UserRole).where(
                UserRole.user_id == user_id,
                UserRole.role_id == role_id,
                UserRole.organization_id == organization_id,
            )
            result = await self.session.execute(query)
            await self.session.flush()

            return result.rowcount > 0
        except Exception as e:
            logger.error(f"Error removing role from user: {e}")
            raise

    async def get_role_user_count(
        self,
        role_id: int,
        organization_id: int | None = None,
    ) -> int:
        """
        Get number of users assigned to role.

        Args:
            role_id: Role ID
            organization_id: Organization ID for filtering

        Returns:
            Number of users
        """
        try:
            query = select(func.count()).select_from(UserRole).where(UserRole.role_id == role_id)

            if organization_id is not None:
                query = query.where(UserRole.organization_id == organization_id)

            result = await self.session.execute(query)
            return result.scalar_one()
        except Exception as e:
            logger.error(f"Error getting role user count: {e}")
            raise

    async def delete_role(
        self,
        role_id: int,
        organization_id: int | None = None,
    ) -> bool:
        """
        Delete role.

        Args:
            role_id: Role ID
            organization_id: Organization ID for filtering

        Returns:
            True if deleted, False if not found

        Raises:
            ValueError: If role is a system role
        """
        try:
            # Check if role is system role
            role = await self.get_by_id(role_id, organization_id)
            if not role:
                return False

            if role.is_system:
                raise ValueError(f"Cannot delete system role {role_id}")

            # Delete role (cascades to role_permissions and user_roles)
            return await self.delete(role_id, organization_id, soft_delete=False)
        except Exception as e:
            logger.error(f"Error deleting role {role_id}: {e}")
            raise

    async def get_default_role(self, organization_id: int) -> Role | None:
        """
        Get default role for organization.

        Args:
            organization_id: Organization ID

        Returns:
            Default role or None if not found
        """
        try:
            query = select(Role).where(
                Role.organization_id == organization_id,
                Role.is_default,
            )
            result = await self.session.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting default role: {e}")
            raise
