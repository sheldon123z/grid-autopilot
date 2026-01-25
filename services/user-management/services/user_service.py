"""
User management service.
"""

from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.schemas import UserCreate, UserUpdate, UserResponse
from repositories.user_repository import UserRepository
from utils.password import validate_password_strength
from .audit_service import AuditService


class UserService:
    """User management service."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.audit_service = AuditService(db)
        from repositories.role_repository import RoleRepository

        self.role_repo = RoleRepository(db)

    async def create_user(
        self,
        user_create: UserCreate,
        current_user_id: UUID,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> UserResponse:
        """
        Create a new user.

        Args:
            user_create: User creation data
            current_user_id: ID of user creating this user
            ip_address: Client IP address
            user_agent: User agent string

        Returns:
            Created user

        Raises:
            HTTPException: If creation fails
        """
        # Check if username already exists
        existing_user = await self.user_repo.get_user_by_username(user_create.username)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already exists",
            )

        # Check if email already exists
        existing_email = await self.user_repo.get_user_by_email(user_create.email)
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already exists",
            )

        # Validate password strength
        is_valid, errors = validate_password_strength(user_create.password)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"message": "Password does not meet requirements", "errors": errors},
            )

        # Create user (create_user handles password hashing internally)
        user = await self.user_repo.create_user(
            username=user_create.username,
            email=user_create.email,
            password=user_create.password,  # Pass plain password, repo will hash it
            full_name=user_create.full_name,
            phone=user_create.phone,
            avatar_url=user_create.avatar_url,
            organization_id=user_create.organization_id,
            settings=user_create.settings or {},
        )

        # Assign roles if provided
        if user_create.role_ids:
            for role_id in user_create.role_ids:
                await self.role_repo.assign_role_to_user(
                    role_id=role_id,
                    user_id=user.id,
                    organization_id=user_create.organization_id,
                    assigned_by=current_user_id,
                )

        # Log audit
        await self.audit_service.create_audit_log(
            user_id=current_user_id,
            organization_id=user_create.organization_id,
            action="create_user",
            resource_type="user",
            resource_id=str(user.id),
            new_values={
                "username": user.username,
                "email": user.email,
                "organization_id": user.organization_id,
            },
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        # Get roles and permissions
        roles, permissions = await self.user_repo.get_user_roles_and_permissions(user.id)

        return UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            phone=user.phone,
            avatar_url=user.avatar_url,
            organization_id=user.organization_id,
            is_active=user.is_active,
            is_locked=user.is_locked,
            last_login_at=user.last_login_at,
            created_at=user.created_at,
            updated_at=user.updated_at,
            settings=user.settings,
            roles=roles,
            permissions=permissions,
        )

    async def get_users(
        self,
        page: int = 1,
        size: int = 20,
        organization_id: Optional[int] = None,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
    ):
        """
        Get paginated list of users.

        Args:
            page: Page number
            size: Page size
            organization_id: Filter by organization
            search: Search by username, email, or full name
            is_active: Filter by active status

        Returns:
            Paginated user list
        """
        users, total = await self.user_repo.get_users_paginated(
            page=page,
            size=size,
            organization_id=organization_id,
            search=search,
            is_active=is_active,
        )

        return {
            "items": users,
            "total": total,
            "page": page,
            "size": size,
            "pages": (total + size - 1) // size if total > 0 else 0,
        }

    async def get_users_cursor_paginated(
        self,
        cursor: Optional[str] = None,
        size: int = 20,
        organization_id: Optional[int] = None,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
        order_by: str = "created_at",
        order_desc: bool = True,
    ) -> dict:
        """
        Get users with cursor-based pagination.

        Args:
            cursor: Cursor for pagination (from previous response)
            size: Page size
            organization_id: Filter by organization
            search: Search by username, email, or full name
            is_active: Filter by active status
            order_by: Column to order by
            order_desc: Order descending

        Returns:
            {
                "data": [...],
                "next_cursor": "...",
                "has_more": true,
                "page_size": 20
            }
        """
        users, next_cursor, has_more = await self.user_repo.get_users_cursor_paginated(
            cursor=cursor,
            size=size,
            organization_id=organization_id,
            search=search,
            is_active=is_active,
            order_by=order_by,
            order_desc=order_desc,
        )

        # Convert users to response format
        user_responses = []
        for user in users:
            roles, permissions = await self.user_repo.get_user_roles_and_permissions(user.id)
            user_responses.append(
                {
                    "id": str(user.id),
                    "username": user.username,
                    "email": user.email,
                    "full_name": user.full_name,
                    "organization_id": user.organization_id,
                    "is_active": user.is_active,
                    "is_locked": user.is_locked,
                    "failed_login_attempts": user.failed_login_attempts,
                    "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
                    "created_at": user.created_at.isoformat(),
                    "updated_at": user.updated_at.isoformat(),
                    "roles": [role.name for role in roles],
                    "permissions": [perm.name for perm in permissions],
                }
            )

        return {
            "data": user_responses,
            "next_cursor": next_cursor,
            "has_more": has_more,
            "page_size": size,
        }

    async def get_user_by_id(self, user_id: UUID) -> Optional[UserResponse]:
        """Get user by ID."""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            return None

        roles, permissions = await self.user_repo.get_user_roles_and_permissions(user.id)

        return UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            phone=user.phone,
            avatar_url=user.avatar_url,
            organization_id=user.organization_id,
            is_active=user.is_active,
            is_locked=user.is_locked,
            last_login_at=user.last_login_at,
            created_at=user.created_at,
            updated_at=user.updated_at,
            settings=user.settings,
            roles=roles,
            permissions=permissions,
        )

    async def update_user(
        self,
        user_id: UUID,
        user_update: UserUpdate,
        current_user_id: UUID,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> UserResponse:
        """
        Update user.

        Args:
            user_id: User ID to update
            user_update: Update data
            current_user_id: ID of user performing update
            ip_address: Client IP address
            user_agent: User agent string

        Returns:
            Updated user

        Raises:
            HTTPException: If update fails
        """
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        # Store old values for audit
        old_values = {
            "email": user.email,
            "full_name": user.full_name,
            "phone": user.phone,
        }

        # Update user
        updated_user = await self.user_repo.update(
            user_id, user_update.model_dump(exclude_unset=True)
        )

        # Update roles if provided
        if user_update.role_ids is not None:
            # Remove old roles
            await self.user_repo.remove_all_roles(user_id)
            # Assign new roles
            await self.user_repo.assign_roles(
                user_id,
                user_update.role_ids,
                updated_user.organization_id,
                current_user_id,
            )

        # Log audit
        await self.audit_service.create_audit_log(
            user_id=current_user_id,
            organization_id=updated_user.organization_id,
            action="update_user",
            resource_type="user",
            resource_id=str(user_id),
            old_values=old_values,
            new_values=user_update.model_dump(exclude_unset=True),
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        # Get updated roles and permissions
        roles, permissions = await self.user_repo.get_user_roles_and_permissions(user_id)

        return UserResponse(
            id=updated_user.id,
            username=updated_user.username,
            email=updated_user.email,
            full_name=updated_user.full_name,
            phone=updated_user.phone,
            avatar_url=updated_user.avatar_url,
            organization_id=updated_user.organization_id,
            is_active=updated_user.is_active,
            is_locked=updated_user.is_locked,
            last_login_at=updated_user.last_login_at,
            created_at=updated_user.created_at,
            updated_at=updated_user.updated_at,
            settings=updated_user.settings,
            roles=roles,
            permissions=permissions,
        )

    async def delete_user(
        self,
        user_id: UUID,
        current_user_id: UUID,
        organization_id: int,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Delete user."""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        await self.user_repo.delete(user_id)

        # Log audit
        await self.audit_service.create_audit_log(
            user_id=current_user_id,
            organization_id=organization_id,
            action="delete_user",
            resource_type="user",
            resource_id=str(user_id),
            old_values={
                "username": user.username,
                "email": user.email,
            },
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        return {"message": "User deleted successfully"}

    async def activate_user(
        self,
        user_id: UUID,
        current_user_id: UUID,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Activate user."""
        user = await self.user_repo.activate_user(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        await self.audit_service.create_audit_log(
            user_id=current_user_id,
            organization_id=user.organization_id,
            action="activate_user",
            resource_type="user",
            resource_id=str(user_id),
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        return {"message": "User activated successfully"}

    async def deactivate_user(
        self,
        user_id: UUID,
        current_user_id: UUID,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Deactivate user."""
        user = await self.user_repo.deactivate_user(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        await self.audit_service.create_audit_log(
            user_id=current_user_id,
            organization_id=user.organization_id,
            action="deactivate_user",
            resource_type="user",
            resource_id=str(user_id),
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        return {"message": "User deactivated successfully"}

    async def assign_roles_to_user(
        self,
        user_id: UUID,
        role_ids: list[int],
        organization_id: int,
        current_user_id: UUID,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Assign roles to user."""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        # Assign each role
        for role_id in role_ids:
            await self.role_repo.assign_role_to_user(
                role_id=role_id,
                user_id=user_id,
                organization_id=organization_id,
                assigned_by=current_user_id,
            )

        await self.audit_service.create_audit_log(
            user_id=current_user_id,
            organization_id=organization_id,
            action="assign_roles",
            resource_type="user",
            resource_id=str(user_id),
            new_values={"role_ids": role_ids},
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        return {"message": "Roles assigned successfully"}
