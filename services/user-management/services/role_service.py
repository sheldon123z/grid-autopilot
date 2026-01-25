"""
Role and permission management service.
"""

from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from models.schemas import RoleCreate, RoleUpdate, RoleResponse
from repositories.role_repository import RoleRepository
from .audit_service import AuditService


class RoleService:
    """Role management service."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.role_repo = RoleRepository(db)
        self.audit_service = AuditService(db)

    async def create_role(
        self,
        role_create: RoleCreate,
        current_user_id: UUID,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> RoleResponse:
        """Create a new role."""
        # Check if role slug already exists in organization
        existing_role = await self.role_repo.get_role_by_slug(
            role_create.slug, role_create.organization_id
        )
        if existing_role:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Role slug already exists in this organization",
            )

        role = await self.role_repo.create(
            name=role_create.name,
            slug=role_create.slug,
            description=role_create.description,
            organization_id=role_create.organization_id,
            permissions=role_create.permissions,
        )

        await self.audit_service.create_audit_log(
            user_id=current_user_id,
            organization_id=role_create.organization_id,
            action="create_role",
            resource_type="role",
            resource_id=str(role.id),
            new_values={
                "name": role.name,
                "slug": role.slug,
                "permissions": role.permissions,
            },
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        return RoleResponse(
            id=role.id,
            name=role.name,
            slug=role.slug,
            description=role.description,
            organization_id=role.organization_id,
            is_system=role.is_system,
            is_default=role.is_default,
            permissions=role.permissions,
            created_at=role.created_at,
            updated_at=role.updated_at,
        )

    async def get_roles(
        self,
        page: int = 1,
        size: int = 20,
        organization_id: Optional[int] = None,
    ):
        """Get paginated list of roles."""
        # Get all roles for the organization
        roles = await self.role_repo.get_roles_with_permissions(
            organization_id=organization_id,
            include_system=True,
        )

        # Simple in-memory pagination
        start_idx = (page - 1) * size
        end_idx = start_idx + size
        paginated_roles = roles[start_idx:end_idx]

        return {
            "items": paginated_roles,
            "total": len(roles),
            "page": page,
            "size": size,
            "pages": (len(roles) + size - 1) // size,
        }

    async def get_role_by_id(self, role_id: int) -> Optional[RoleResponse]:
        """Get role by ID."""
        role = await self.role_repo.get_by_id(role_id)
        if not role:
            return None

        # Get user count for this role
        user_count = await self.role_repo.get_user_count(role_id)

        return RoleResponse(
            id=role.id,
            name=role.name,
            slug=role.slug,
            description=role.description,
            organization_id=role.organization_id,
            is_system=role.is_system,
            is_default=role.is_default,
            permissions=role.permissions,
            created_at=role.created_at,
            updated_at=role.updated_at,
            user_count=user_count,
        )

    async def update_role(
        self,
        role_id: int,
        role_update: RoleUpdate,
        current_user_id: UUID,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> RoleResponse:
        """Update role."""
        role = await self.role_repo.get_by_id(role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found",
            )

        # Cannot update system roles
        if role.is_system:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot update system role",
            )

        old_values = {
            "name": role.name,
            "description": role.description,
            "permissions": role.permissions,
        }

        updated_role = await self.role_repo.update(
            role_id, role_update.model_dump(exclude_unset=True)
        )

        await self.audit_service.create_audit_log(
            user_id=current_user_id,
            organization_id=updated_role.organization_id,
            action="update_role",
            resource_type="role",
            resource_id=str(role_id),
            old_values=old_values,
            new_values=role_update.model_dump(exclude_unset=True),
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        return RoleResponse(
            id=updated_role.id,
            name=updated_role.name,
            slug=updated_role.slug,
            description=updated_role.description,
            organization_id=updated_role.organization_id,
            is_system=updated_role.is_system,
            is_default=updated_role.is_default,
            permissions=updated_role.permissions,
            created_at=updated_role.created_at,
            updated_at=updated_role.updated_at,
        )

    async def delete_role(
        self,
        role_id: int,
        current_user_id: UUID,
        organization_id: int,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Delete role."""
        role = await self.role_repo.get_by_id(role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found",
            )

        # Cannot delete system roles
        if role.is_system:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot delete system role",
            )

        await self.role_repo.delete(role_id)

        await self.audit_service.create_audit_log(
            user_id=current_user_id,
            organization_id=organization_id,
            action="delete_role",
            resource_type="role",
            resource_id=str(role_id),
            old_values={"name": role.name, "slug": role.slug},
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        return {"message": "Role deleted successfully"}

    async def get_permissions(self):
        """Get all available permissions."""
        return await self.role_repo.get_all_permissions()

    async def assign_permissions_to_role(
        self,
        role_id: int,
        permission_ids: list[int],
        current_user_id: UUID,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Assign permissions to role."""
        role = await self.role_repo.get_by_id(role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found",
            )

        if role.is_system:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot modify system role permissions",
            )

        await self.role_repo.assign_permissions(role_id, permission_ids)

        await self.audit_service.create_audit_log(
            user_id=current_user_id,
            organization_id=role.organization_id,
            action="assign_permissions",
            resource_type="role",
            resource_id=str(role_id),
            new_values={"permission_ids": permission_ids},
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        return {"message": "Permissions assigned successfully"}
