"""
Organization repository for organization management.
"""

import logging
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db.repositories import BaseRepository

from models.database import Organization, User

logger = logging.getLogger(__name__)


class OrganizationRepository(BaseRepository[Organization]):
    """
    Repository for organization management operations.

    Handles organization CRUD operations and user-organization relationships.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize organization repository.

        Args:
            session: Database session
        """
        super().__init__(Organization, session)

    async def create_organization(
        self,
        name: str,
        slug: str,
        description: str | None = None,
        logo_url: str | None = None,
        settings: dict | None = None,
    ) -> Organization:
        """
        Create new organization.

        Args:
            name: Organization name
            slug: Organization slug (unique)
            description: Organization description
            logo_url: Logo URL
            settings: Organization settings

        Returns:
            Created organization instance

        Raises:
            ValueError: If organization slug already exists
        """
        try:
            # Check if slug exists
            existing_org = await self.get_organization_by_slug(slug)
            if existing_org:
                raise ValueError(f"Organization slug '{slug}' already exists")

            org_data = {
                "name": name,
                "slug": slug,
                "description": description,
                "logo_url": logo_url,
                "settings": settings or {},
                "is_active": True,
            }

            return await self.create(org_data)
        except Exception as e:
            logger.error(f"Error creating organization: {e}")
            raise

    async def get_organization_by_slug(self, slug: str) -> Organization | None:
        """
        Get organization by slug.

        Args:
            slug: Organization slug

        Returns:
            Organization instance or None if not found
        """
        try:
            query = select(Organization).where(Organization.slug == slug)
            result = await self.session.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting organization by slug '{slug}': {e}")
            raise

    async def get_organization_with_user_count(
        self,
        organization_id: int,
    ) -> tuple[Organization, int] | None:
        """
        Get organization with user count.

        Args:
            organization_id: Organization ID

        Returns:
            Tuple of (organization, user_count) or None if not found
        """
        try:
            # Get organization
            org = await self.get_by_id(organization_id)
            if not org:
                return None

            # Count users
            count_query = (
                select(func.count())
                .select_from(User)
                .where(User.organization_id == organization_id)
            )
            count_result = await self.session.execute(count_query)
            user_count = count_result.scalar_one()

            return org, user_count
        except Exception as e:
            logger.error(f"Error getting organization with user count: {e}")
            raise

    async def get_organizations_paginated(
        self,
        page: int = 1,
        size: int = 20,
        is_active: bool | None = None,
        search: str | None = None,
        order_by: str = "created_at",
        order_desc: bool = True,
    ) -> tuple[list[Organization], int]:
        """
        Get organizations with pagination.

        Args:
            page: Page number (1-indexed)
            size: Page size (capped at MAX_PAGE_SIZE)
            is_active: Filter by active status
            search: Search term (name, slug)
            order_by: Column to order by
            order_desc: Order descending if True

        Returns:
            Tuple of (organizations, total_count)

        Raises:
            ValueError: If page or size is invalid
        """
        try:
            # Validate page number
            if page < 1:
                raise ValueError(f"Page number must be >= 1, got {page}")

            # Enforce page size limit
            try:
                from config import settings

                max_page_size = settings.MAX_PAGE_SIZE
            except ImportError:
                max_page_size = 100
                logger.warning("config.settings not available, using default MAX_PAGE_SIZE=100")

            if size <= 0:
                raise ValueError(f"Page size must be positive, got {size}")

            if size > max_page_size:
                logger.warning(
                    f"Organization.get_organizations_paginated: Page size {size} exceeds "
                    f"MAX_PAGE_SIZE {max_page_size}, capping at {max_page_size}"
                )
                size = max_page_size

            # Build query
            query = select(Organization)

            # Apply active filter
            if is_active is not None:
                query = query.where(Organization.is_active == is_active)

            # Apply search filter
            if search:
                search_term = f"%{search}%"
                query = query.where(
                    (Organization.name.ilike(search_term)) | (Organization.slug.ilike(search_term))
                )

            # Count total
            count_query = select(func.count()).select_from(query.subquery())
            total_result = await self.session.execute(count_query)
            total = total_result.scalar_one()

            # Apply ordering
            if hasattr(Organization, order_by):
                order_column = getattr(Organization, order_by)
                query = query.order_by(order_column.desc() if order_desc else order_column.asc())

            # Apply pagination
            query = query.offset((page - 1) * size).limit(size)

            # Execute query
            result = await self.session.execute(query)
            organizations = list(result.scalars().all())

            return organizations, total
        except Exception as e:
            logger.error(f"Error getting organizations paginated: {e}")
            raise

    async def update_organization(
        self,
        organization_id: int,
        name: str | None = None,
        description: str | None = None,
        logo_url: str | None = None,
        settings: dict | None = None,
        is_active: bool | None = None,
    ) -> Organization | None:
        """
        Update organization.

        Args:
            organization_id: Organization ID
            name: New name
            description: New description
            logo_url: New logo URL
            settings: New settings
            is_active: New active status

        Returns:
            Updated organization or None if not found
        """
        try:
            # Build update data
            update_data = {}
            if name is not None:
                update_data["name"] = name
            if description is not None:
                update_data["description"] = description
            if logo_url is not None:
                update_data["logo_url"] = logo_url
            if settings is not None:
                update_data["settings"] = settings
            if is_active is not None:
                update_data["is_active"] = is_active

            if not update_data:
                # No updates, just return existing organization
                return await self.get_by_id(organization_id)

            return await self.update(organization_id, update_data)
        except Exception as e:
            logger.error(f"Error updating organization {organization_id}: {e}")
            raise

    async def activate_organization(self, organization_id: int) -> Organization | None:
        """
        Activate organization.

        Args:
            organization_id: Organization ID

        Returns:
            Updated organization or None if not found
        """
        try:
            return await self.update(organization_id, {"is_active": True})
        except Exception as e:
            logger.error(f"Error activating organization {organization_id}: {e}")
            raise

    async def deactivate_organization(self, organization_id: int) -> Organization | None:
        """
        Deactivate organization.

        Args:
            organization_id: Organization ID

        Returns:
            Updated organization or None if not found
        """
        try:
            return await self.update(organization_id, {"is_active": False})
        except Exception as e:
            logger.error(f"Error deactivating organization {organization_id}: {e}")
            raise

    async def get_user_organizations(self, user_id: UUID) -> list[Organization]:
        """
        Get all organizations a user belongs to.

        Args:
            user_id: User ID

        Returns:
            List of organizations
        """
        try:
            # Get user to find their primary organization
            user_query = select(User).where(User.id == user_id)
            user_result = await self.session.execute(user_query)
            user = user_result.scalar_one_or_none()

            if not user:
                return []

            # Get primary organization
            org_query = select(Organization).where(Organization.id == user.organization_id)
            result = await self.session.execute(org_query)
            organizations = list(result.scalars().all())

            return organizations
        except Exception as e:
            logger.error(f"Error getting user organizations: {e}")
            raise

    async def get_organization_users(
        self,
        organization_id: int,
        is_active: bool | None = None,
        limit: int | None = None,
    ) -> list[User]:
        """
        Get users in an organization.

        Args:
            organization_id: Organization ID
            is_active: Filter by active status
            limit: Maximum number of users to return (capped at MAX_ROWS_PER_QUERY).
                   If None, returns all users (WARNING: could be large, use pagination for production)

        Returns:
            List of users

        Raises:
            ValueError: If limit is invalid

        Warning:
            When limit is None, this method may return a large result set.
            Consider using pagination for production use cases with many users.
        """
        try:
            query = select(User).where(User.organization_id == organization_id)

            if is_active is not None:
                query = query.where(User.is_active == is_active)

            # Apply limit if specified
            if limit is not None:
                limit = self._enforce_query_limit(limit, context="get_organization_users")
                query = query.limit(limit)
            else:
                # Warn if no limit specified (unbounded query)
                logger.warning(
                    f"Organization.get_organization_users called without limit for org_id={organization_id}. "
                    f"This may return a large result set. Consider using pagination."
                )

            result = await self.session.execute(query)
            return list(result.scalars().all())
        except ValueError:
            # Re-raise ValueError for proper error handling
            raise
        except Exception as e:
            logger.error(f"Error getting organization users: {e}")
            raise

    async def get_organization_user_count(self, organization_id: int) -> int:
        """
        Get number of users in organization.

        Args:
            organization_id: Organization ID

        Returns:
            Number of users
        """
        try:
            query = (
                select(func.count())
                .select_from(User)
                .where(User.organization_id == organization_id)
            )
            result = await self.session.execute(query)
            return result.scalar_one()
        except Exception as e:
            logger.error(f"Error getting organization user count: {e}")
            raise

    async def delete_organization(
        self,
        organization_id: int,
        soft_delete: bool = True,
    ) -> bool:
        """
        Delete organization.

        Args:
            organization_id: Organization ID
            soft_delete: If True, deactivate instead of deleting

        Returns:
            True if deleted, False if not found
        """
        try:
            if soft_delete:
                org = await self.deactivate_organization(organization_id)
                return org is not None
            else:
                # Hard delete (cascades to users, roles, etc.)
                return await self.delete(organization_id, soft_delete=False)
        except Exception as e:
            logger.error(f"Error deleting organization {organization_id}: {e}")
            raise
