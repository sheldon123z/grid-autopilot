"""
User repository for user management operations.
"""

import logging
from datetime import datetime
from uuid import UUID

import bcrypt
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from shared.db.repositories import BaseRepository

from models.database import User, UserRole, Role, RolePermission, Permission

logger = logging.getLogger(__name__)


class UserRepository(BaseRepository[User]):
    """
    Repository for user management operations.

    Handles user CRUD operations, password management, and account locking.
    All operations automatically filter by organization_id for multi-tenant isolation.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize user repository.

        Args:
            session: Database session
        """
        super().__init__(User, session)

    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash password using bcrypt.

        Args:
            password: Plain text password

        Returns:
            Hashed password
        """
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """
        Verify password against hash.

        Args:
            password: Plain text password
            password_hash: Hashed password

        Returns:
            True if password matches, False otherwise
        """
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        except Exception as e:
            logger.error(f"Error verifying password: {e}")
            return False

    async def create_user(
        self,
        username: str,
        email: str,
        password: str,
        organization_id: int,
        full_name: str | None = None,
        phone: str | None = None,
        avatar_url: str | None = None,
        settings: dict | None = None,
    ) -> User:
        """
        Create new user with hashed password.

        Args:
            username: Username
            email: Email address
            password: Plain text password (will be hashed)
            organization_id: Organization ID
            full_name: Full name
            phone: Phone number
            avatar_url: Avatar URL
            settings: User settings

        Returns:
            Created user instance

        Raises:
            ValueError: If username or email already exists
        """
        try:
            # Check if username exists
            existing_user = await self.get_user_by_username(username)
            if existing_user:
                raise ValueError(f"Username '{username}' already exists")

            # Check if email exists
            existing_user = await self.get_user_by_email(email)
            if existing_user:
                raise ValueError(f"Email '{email}' already exists")

            # Hash password
            password_hash = self.hash_password(password)

            # Create user
            user_data = {
                "username": username,
                "email": email,
                "password_hash": password_hash,
                "organization_id": organization_id,
                "full_name": full_name,
                "phone": phone,
                "avatar_url": avatar_url,
                "settings": settings or {},
                "is_active": True,
                "is_locked": False,
                "failed_login_attempts": 0,
            }

            return await self.create(user_data, organization_id=organization_id)
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            raise

    async def get_user_by_username(self, username: str) -> User | None:
        """
        Get user by username.

        Args:
            username: Username

        Returns:
            User instance or None if not found
        """
        try:
            query = select(User).where(User.username == username)
            result = await self.session.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting user by username '{username}': {e}")
            raise

    async def get_user_by_email(self, email: str) -> User | None:
        """
        Get user by email.

        Args:
            email: Email address

        Returns:
            User instance or None if not found
        """
        try:
            query = select(User).where(User.email == email)
            result = await self.session.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting user by email '{email}': {e}")
            raise

    async def get_user_with_roles(
        self,
        user_id: UUID,
        organization_id: int | None = None,
    ) -> User | None:
        """
        Get user with roles loaded.

        Args:
            user_id: User ID
            organization_id: Organization ID for filtering

        Returns:
            User instance with roles or None if not found
        """
        try:
            query = (
                select(User)
                .where(User.id == user_id)
                .options(joinedload(User.user_roles).joinedload(UserRole.role))
            )

            if organization_id is not None:
                query = query.where(User.organization_id == organization_id)

            result = await self.session.execute(query)
            return result.unique().scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting user with roles: {e}")
            raise

    async def get_users_paginated(
        self,
        page: int = 1,
        size: int = 20,
        organization_id: int | None = None,
        search: str | None = None,
        is_active: bool | None = None,
        is_locked: bool | None = None,
        order_by: str = "created_at",
        order_desc: bool = True,
    ) -> tuple[list[User], int]:
        """
        Get users with pagination and filtering.

        Args:
            page: Page number (1-indexed)
            size: Page size
            organization_id: Organization ID for filtering
            search: Search term (username, email, full_name)
            is_active: Filter by active status
            is_locked: Filter by locked status
            order_by: Column to order by
            order_desc: Order descending if True

        Returns:
            Tuple of (users, total_count)
        """
        try:
            # Build query
            query = select(User)

            # Apply organization filter
            if organization_id is not None:
                query = query.where(User.organization_id == organization_id)

            # Apply search filter
            if search:
                search_term = f"%{search}%"
                query = query.where(
                    or_(
                        User.username.ilike(search_term),
                        User.email.ilike(search_term),
                        User.full_name.ilike(search_term),
                    )
                )

            # Apply status filters
            if is_active is not None:
                query = query.where(User.is_active == is_active)

            if is_locked is not None:
                query = query.where(User.is_locked == is_locked)

            # Count total
            count_query = select(func.count()).select_from(query.subquery())
            total_result = await self.session.execute(count_query)
            total = total_result.scalar_one()

            # Apply ordering
            if hasattr(User, order_by):
                order_column = getattr(User, order_by)
                query = query.order_by(order_column.desc() if order_desc else order_column.asc())

            # Apply pagination
            query = query.offset((page - 1) * size).limit(size)

            # Execute query
            result = await self.session.execute(query)
            users = list(result.scalars().all())

            return users, total
        except Exception as e:
            logger.error(f"Error getting users paginated: {e}")
            raise

    async def get_users_cursor_paginated(
        self,
        cursor: str | None = None,
        size: int = 20,
        organization_id: int | None = None,
        search: str | None = None,
        is_active: bool | None = None,
        is_locked: bool | None = None,
        order_by: str = "created_at",
        order_desc: bool = True,
    ) -> tuple[list[User], str | None, bool]:
        """
        Get users with cursor-based pagination (constant-time performance).

        Cursor-based pagination uses keyset pagination for O(1) performance
        regardless of page depth, unlike offset pagination which degrades
        for deep pages.

        Args:
            cursor: Base64-encoded cursor (last record's order_value + id)
            size: Page size (number of records to return)
            organization_id: Organization ID for filtering
            search: Search term (username, email, full_name)
            is_active: Filter by active status
            is_locked: Filter by locked status
            order_by: Column to order by (default: created_at)
            order_desc: Order descending if True

        Returns:
            Tuple of (users, next_cursor, has_more)
            - users: List of User records
            - next_cursor: Cursor for next page (None if no more pages)
            - has_more: Boolean indicating if more records exist

        Example:
            # First page
            users, next_cursor, has_more = await repo.get_users_cursor_paginated(
                cursor=None, size=20
            )

            # Next page
            users, next_cursor, has_more = await repo.get_users_cursor_paginated(
                cursor=next_cursor, size=20
            )
        """
        from utils.cursor import decode_cursor_generic, encode_cursor_generic

        try:
            # Build query
            query = select(User)

            # Apply organization filter
            if organization_id is not None:
                query = query.where(User.organization_id == organization_id)

            # Apply search filter
            if search:
                search_term = f"%{search}%"
                query = query.where(
                    or_(
                        User.username.ilike(search_term),
                        User.email.ilike(search_term),
                        User.full_name.ilike(search_term),
                    )
                )

            # Apply status filters
            if is_active is not None:
                query = query.where(User.is_active == is_active)

            if is_locked is not None:
                query = query.where(User.is_locked == is_locked)

            # Decode cursor and apply cursor filter
            if cursor:
                try:
                    cursor_value, cursor_id = decode_cursor_generic(cursor)

                    # Get the order column
                    if not hasattr(User, order_by):
                        raise ValueError(f"Invalid order_by column: {order_by}")

                    order_column = getattr(User, order_by)

                    # Apply cursor filter (seeking to position after cursor)
                    if order_desc:
                        # For descending order: WHERE (order_col < cursor_val) OR (order_col = cursor_val AND id < cursor_id)
                        query = query.where(
                            or_(
                                order_column < cursor_value,
                                and_(
                                    order_column == cursor_value,
                                    User.id < cursor_id,
                                ),
                            )
                        )
                    else:
                        # For ascending order: WHERE (order_col > cursor_val) OR (order_col = cursor_val AND id > cursor_id)
                        query = query.where(
                            or_(
                                order_column > cursor_value,
                                and_(
                                    order_column == cursor_value,
                                    User.id > cursor_id,
                                ),
                            )
                        )

                except ValueError as e:
                    logger.warning(f"Invalid cursor provided: {e}")
                    # Treat invalid cursor as no cursor (start from beginning)
                    pass

            # Apply ordering (always include id for stable sort)
            if hasattr(User, order_by):
                order_column = getattr(User, order_by)
                if order_desc:
                    query = query.order_by(order_column.desc(), User.id.desc())
                else:
                    query = query.order_by(order_column.asc(), User.id.asc())

            # Fetch size + 1 to check if there are more results
            query = query.limit(size + 1)

            # Execute query
            result = await self.session.execute(query)
            users = list(result.scalars().all())

            # Check if there are more results
            has_more = len(users) > size
            if has_more:
                users = users[:size]  # Trim to requested size

            # Generate next cursor from last record
            next_cursor = None
            if has_more and users:
                last_user = users[-1]
                cursor_value = getattr(last_user, order_by)
                next_cursor = encode_cursor_generic(cursor_value, last_user.id)

            return users, next_cursor, has_more

        except Exception as e:
            logger.error(f"Error getting users with cursor pagination: {e}")
            raise

    async def update_user(
        self,
        user_id: UUID,
        email: str | None = None,
        full_name: str | None = None,
        phone: str | None = None,
        avatar_url: str | None = None,
        settings: dict | None = None,
        organization_id: int | None = None,
    ) -> User | None:
        """
        Update user information.

        Args:
            user_id: User ID
            email: New email
            full_name: New full name
            phone: New phone
            avatar_url: New avatar URL
            settings: New settings
            organization_id: Organization ID for filtering

        Returns:
            Updated user or None if not found

        Raises:
            ValueError: If email already exists for another user
        """
        try:
            # Check if email is being changed and already exists
            if email:
                existing_user = await self.get_user_by_email(email)
                if existing_user and existing_user.id != user_id:
                    raise ValueError(f"Email '{email}' already exists")

            # Build update data
            update_data = {}
            if email is not None:
                update_data["email"] = email
            if full_name is not None:
                update_data["full_name"] = full_name
            if phone is not None:
                update_data["phone"] = phone
            if avatar_url is not None:
                update_data["avatar_url"] = avatar_url
            if settings is not None:
                update_data["settings"] = settings

            if not update_data:
                # No updates, just return existing user
                return await self.get_by_id(user_id, organization_id)

            return await self.update(user_id, update_data, organization_id)
        except Exception as e:
            logger.error(f"Error updating user {user_id}: {e}")
            raise

    async def change_password(
        self,
        user_id: UUID,
        new_password: str,
        organization_id: int | None = None,
    ) -> User | None:
        """
        Change user password.

        Args:
            user_id: User ID
            new_password: New plain text password
            organization_id: Organization ID for filtering

        Returns:
            Updated user or None if not found
        """
        try:
            password_hash = self.hash_password(new_password)
            return await self.update(
                user_id,
                {"password_hash": password_hash},
                organization_id,
            )
        except Exception as e:
            logger.error(f"Error changing password for user {user_id}: {e}")
            raise

    async def activate_user(
        self,
        user_id: UUID,
        organization_id: int | None = None,
    ) -> User | None:
        """
        Activate user account.

        Args:
            user_id: User ID
            organization_id: Organization ID for filtering

        Returns:
            Updated user or None if not found
        """
        try:
            return await self.update(
                user_id,
                {"is_active": True, "is_locked": False, "failed_login_attempts": 0},
                organization_id,
            )
        except Exception as e:
            logger.error(f"Error activating user {user_id}: {e}")
            raise

    async def deactivate_user(
        self,
        user_id: UUID,
        organization_id: int | None = None,
    ) -> User | None:
        """
        Deactivate user account.

        Args:
            user_id: User ID
            organization_id: Organization ID for filtering

        Returns:
            Updated user or None if not found
        """
        try:
            return await self.update(
                user_id,
                {"is_active": False},
                organization_id,
            )
        except Exception as e:
            logger.error(f"Error deactivating user {user_id}: {e}")
            raise

    async def increment_failed_login(self, user_id: UUID) -> User | None:
        """
        Increment failed login attempts.

        Args:
            user_id: User ID

        Returns:
            Updated user or None if not found
        """
        try:
            user = await self.get_by_id(user_id)
            if not user:
                return None

            new_attempts = user.failed_login_attempts + 1
            update_data = {"failed_login_attempts": new_attempts}

            # Lock account after 5 failed attempts
            if new_attempts >= 5:
                update_data["is_locked"] = True

            return await self.update(user_id, update_data)
        except Exception as e:
            logger.error(f"Error incrementing failed login for user {user_id}: {e}")
            raise

    async def reset_failed_login(self, user_id: UUID) -> User | None:
        """
        Reset failed login attempts.

        Args:
            user_id: User ID

        Returns:
            Updated user or None if not found
        """
        try:
            return await self.update(
                user_id,
                {"failed_login_attempts": 0, "is_locked": False},
            )
        except Exception as e:
            logger.error(f"Error resetting failed login for user {user_id}: {e}")
            raise

    async def lock_account(
        self,
        user_id: UUID,
        organization_id: int | None = None,
    ) -> User | None:
        """
        Lock user account.

        Args:
            user_id: User ID
            organization_id: Organization ID for filtering

        Returns:
            Updated user or None if not found
        """
        try:
            return await self.update(
                user_id,
                {"is_locked": True},
                organization_id,
            )
        except Exception as e:
            logger.error(f"Error locking user account {user_id}: {e}")
            raise

    async def unlock_account(
        self,
        user_id: UUID,
        organization_id: int | None = None,
    ) -> User | None:
        """
        Unlock user account.

        Args:
            user_id: User ID
            organization_id: Organization ID for filtering

        Returns:
            Updated user or None if not found
        """
        try:
            return await self.update(
                user_id,
                {"is_locked": False, "failed_login_attempts": 0},
                organization_id,
            )
        except Exception as e:
            logger.error(f"Error unlocking user account {user_id}: {e}")
            raise

    async def update_last_login(self, user_id: UUID) -> User | None:
        """
        Update last login timestamp.

        Args:
            user_id: User ID

        Returns:
            Updated user or None if not found
        """
        try:
            return await self.update(
                user_id,
                {"last_login_at": datetime.utcnow()},
            )
        except Exception as e:
            logger.error(f"Error updating last login for user {user_id}: {e}")
            raise

    async def delete_user(
        self,
        user_id: UUID,
        organization_id: int | None = None,
        soft_delete: bool = True,
    ) -> bool:
        """
        Delete user (soft delete by default).

        Args:
            user_id: User ID
            organization_id: Organization ID for filtering
            soft_delete: If True, deactivate instead of deleting

        Returns:
            True if deleted, False if not found
        """
        try:
            if soft_delete:
                user = await self.deactivate_user(user_id, organization_id)
                return user is not None
            else:
                return await self.delete(user_id, organization_id, soft_delete=False)
        except Exception as e:
            logger.error(f"Error deleting user {user_id}: {e}")
            raise

    async def get_user_roles_and_permissions(self, user_id: UUID) -> tuple[list[str], list[str]]:
        """
        Get user roles and permissions.

        Args:
            user_id: User ID

        Returns:
            Tuple of (role names, permission strings)
        """
        try:
            # Query user roles
            roles_query = (
                select(Role)
                .join(UserRole, UserRole.role_id == Role.id)
                .where(UserRole.user_id == user_id)
            )
            roles_result = await self.session.execute(roles_query)
            roles = list(roles_result.scalars().all())

            # Extract role names
            role_names = [role.slug for role in roles]

            # Get permissions from roles
            permission_set = set()
            for role in roles:
                # Get permissions from role_permissions table
                perms_query = (
                    select(Permission)
                    .join(RolePermission, RolePermission.permission_id == Permission.id)
                    .where(RolePermission.role_id == role.id)
                )
                perms_result = await self.session.execute(perms_query)
                permissions = list(perms_result.scalars().all())

                # Add permission strings like "resource:action"
                for perm in permissions:
                    permission_set.add(f"{perm.resource}:{perm.action}")

                # Also add permissions from role.permissions JSON field
                if role.permissions:
                    # Handle both list format ["resource:action"] and dict format {"resource": ["action"]}
                    if isinstance(role.permissions, list):
                        for perm_str in role.permissions:
                            if isinstance(perm_str, str):
                                permission_set.add(perm_str)
                    elif isinstance(role.permissions, dict):
                        for resource, actions in role.permissions.items():
                            if isinstance(actions, list):
                                for action in actions:
                                    permission_set.add(f"{resource}:{action}")
                            elif isinstance(actions, str):
                                permission_set.add(f"{resource}:{actions}")

            return role_names, list(permission_set)
        except Exception as e:
            logger.error(f"Error getting user roles and permissions for user {user_id}: {e}")
            raise
