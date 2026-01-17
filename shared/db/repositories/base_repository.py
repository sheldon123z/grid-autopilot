"""
Base repository with common CRUD operations and multi-tenant support.
"""

import logging
from typing import Any, Generic, TypeVar

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

logger = logging.getLogger(__name__)

ModelType = TypeVar("ModelType", bound=DeclarativeBase)


class BaseRepository(Generic[ModelType]):
    """
    Base repository with common CRUD operations.

    Provides standard database operations with built-in multi-tenant support.
    All queries automatically filter by organization_id when applicable.

    Args:
        model: SQLAlchemy model class
        session: AsyncSession for database operations
    """

    def __init__(self, model: type[ModelType], session: AsyncSession):
        """
        Initialize repository.

        Args:
            model: SQLAlchemy model class
            session: Database session
        """
        self.model = model
        self.session = session

    async def get_by_id(
        self,
        id: Any,
        organization_id: int | None = None,
    ) -> ModelType | None:
        """
        Get record by ID.

        Args:
            id: Record ID
            organization_id: Organization ID for multi-tenant filtering

        Returns:
            Model instance or None if not found
        """
        try:
            query = select(self.model).where(self.model.id == id)

            # Apply organization filter if model has organization_id
            if organization_id is not None and hasattr(self.model, "organization_id"):
                query = query.where(self.model.organization_id == organization_id)

            result = await self.session.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting {self.model.__name__} by ID {id}: {e}")
            raise

    async def get_by_ids(
        self,
        ids: list[Any],
        organization_id: int | None = None,
    ) -> list[ModelType]:
        """
        Get records by IDs.

        Args:
            ids: List of record IDs
            organization_id: Organization ID for multi-tenant filtering

        Returns:
            List of model instances
        """
        try:
            query = select(self.model).where(self.model.id.in_(ids))

            # Apply organization filter if model has organization_id
            if organization_id is not None and hasattr(self.model, "organization_id"):
                query = query.where(self.model.organization_id == organization_id)

            result = await self.session.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting {self.model.__name__} by IDs: {e}")
            raise

    async def get_all(
        self,
        organization_id: int | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[ModelType]:
        """
        Get all records with pagination.

        Args:
            organization_id: Organization ID for multi-tenant filtering
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of model instances
        """
        try:
            query = select(self.model)

            # Apply organization filter if model has organization_id
            if organization_id is not None and hasattr(self.model, "organization_id"):
                query = query.where(self.model.organization_id == organization_id)

            query = query.offset(skip).limit(limit)
            result = await self.session.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting all {self.model.__name__}: {e}")
            raise

    async def count(
        self,
        organization_id: int | None = None,
        filters: dict[str, Any] | None = None,
    ) -> int:
        """
        Count records.

        Args:
            organization_id: Organization ID for multi-tenant filtering
            filters: Additional filters (column: value)

        Returns:
            Number of records
        """
        try:
            query = select(func.count()).select_from(self.model)

            # Apply organization filter if model has organization_id
            if organization_id is not None and hasattr(self.model, "organization_id"):
                query = query.where(self.model.organization_id == organization_id)

            # Apply additional filters
            if filters:
                for column, value in filters.items():
                    if hasattr(self.model, column):
                        query = query.where(getattr(self.model, column) == value)

            result = await self.session.execute(query)
            return result.scalar_one()
        except Exception as e:
            logger.error(f"Error counting {self.model.__name__}: {e}")
            raise

    async def create(
        self,
        data: dict[str, Any],
        organization_id: int | None = None,
    ) -> ModelType:
        """
        Create new record.

        Args:
            data: Data to create record
            organization_id: Organization ID (automatically added if model has organization_id)

        Returns:
            Created model instance
        """
        try:
            # Add organization_id if model has it
            if organization_id is not None and hasattr(self.model, "organization_id"):
                data["organization_id"] = organization_id

            instance = self.model(**data)
            self.session.add(instance)
            await self.session.flush()
            await self.session.refresh(instance)
            return instance
        except Exception as e:
            logger.error(f"Error creating {self.model.__name__}: {e}")
            raise

    async def create_many(
        self,
        data_list: list[dict[str, Any]],
        organization_id: int | None = None,
    ) -> list[ModelType]:
        """
        Create multiple records.

        Args:
            data_list: List of data dictionaries
            organization_id: Organization ID (automatically added if model has organization_id)

        Returns:
            List of created model instances
        """
        try:
            instances = []
            for data in data_list:
                # Add organization_id if model has it
                if organization_id is not None and hasattr(self.model, "organization_id"):
                    data["organization_id"] = organization_id

                instance = self.model(**data)
                self.session.add(instance)
                instances.append(instance)

            await self.session.flush()
            for instance in instances:
                await self.session.refresh(instance)

            return instances
        except Exception as e:
            logger.error(f"Error creating multiple {self.model.__name__}: {e}")
            raise

    async def update(
        self,
        id: Any,
        data: dict[str, Any],
        organization_id: int | None = None,
    ) -> ModelType | None:
        """
        Update record.

        Args:
            id: Record ID
            data: Data to update
            organization_id: Organization ID for multi-tenant filtering

        Returns:
            Updated model instance or None if not found
        """
        try:
            # Remove None values
            data = {k: v for k, v in data.items() if v is not None}

            query = (
                update(self.model).where(self.model.id == id).values(**data).returning(self.model)
            )

            # Apply organization filter if model has organization_id
            if organization_id is not None and hasattr(self.model, "organization_id"):
                query = query.where(self.model.organization_id == organization_id)

            result = await self.session.execute(query)
            await self.session.flush()
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error updating {self.model.__name__} {id}: {e}")
            raise

    async def delete(
        self,
        id: Any,
        organization_id: int | None = None,
        soft_delete: bool = False,
    ) -> bool:
        """
        Delete record.

        Args:
            id: Record ID
            organization_id: Organization ID for multi-tenant filtering
            soft_delete: If True, mark as deleted instead of removing

        Returns:
            True if deleted, False if not found
        """
        try:
            if soft_delete and hasattr(self.model, "is_active"):
                # Soft delete by setting is_active to False
                result = await self.update(
                    id=id,
                    data={"is_active": False},
                    organization_id=organization_id,
                )
                return result is not None
            else:
                # Hard delete
                query = delete(self.model).where(self.model.id == id)

                # Apply organization filter if model has organization_id
                if organization_id is not None and hasattr(self.model, "organization_id"):
                    query = query.where(self.model.organization_id == organization_id)

                result = await self.session.execute(query)
                await self.session.flush()
                return result.rowcount > 0
        except Exception as e:
            logger.error(f"Error deleting {self.model.__name__} {id}: {e}")
            raise

    async def delete_many(
        self,
        ids: list[Any],
        organization_id: int | None = None,
    ) -> int:
        """
        Delete multiple records.

        Args:
            ids: List of record IDs
            organization_id: Organization ID for multi-tenant filtering

        Returns:
            Number of deleted records
        """
        try:
            query = delete(self.model).where(self.model.id.in_(ids))

            # Apply organization filter if model has organization_id
            if organization_id is not None and hasattr(self.model, "organization_id"):
                query = query.where(self.model.organization_id == organization_id)

            result = await self.session.execute(query)
            await self.session.flush()
            return result.rowcount
        except Exception as e:
            logger.error(f"Error deleting multiple {self.model.__name__}: {e}")
            raise

    async def exists(
        self,
        id: Any,
        organization_id: int | None = None,
    ) -> bool:
        """
        Check if record exists.

        Args:
            id: Record ID
            organization_id: Organization ID for multi-tenant filtering

        Returns:
            True if exists, False otherwise
        """
        try:
            query = select(func.count()).select_from(self.model).where(self.model.id == id)

            # Apply organization filter if model has organization_id
            if organization_id is not None and hasattr(self.model, "organization_id"):
                query = query.where(self.model.organization_id == organization_id)

            result = await self.session.execute(query)
            return result.scalar_one() > 0
        except Exception as e:
            logger.error(f"Error checking existence of {self.model.__name__} {id}: {e}")
            raise

    async def paginate(
        self,
        page: int = 1,
        size: int = 20,
        organization_id: int | None = None,
        filters: dict[str, Any] | None = None,
        order_by: str | None = None,
        order_desc: bool = False,
    ) -> tuple[list[ModelType], int]:
        """
        Paginate records with filtering and sorting.

        Args:
            page: Page number (1-indexed)
            size: Page size
            organization_id: Organization ID for multi-tenant filtering
            filters: Additional filters (column: value)
            order_by: Column name to order by
            order_desc: Order descending if True

        Returns:
            Tuple of (items, total_count)
        """
        try:
            # Build query
            query = select(self.model)

            # Apply organization filter if model has organization_id
            if organization_id is not None and hasattr(self.model, "organization_id"):
                query = query.where(self.model.organization_id == organization_id)

            # Apply additional filters
            if filters:
                for column, value in filters.items():
                    if hasattr(self.model, column):
                        query = query.where(getattr(self.model, column) == value)

            # Count total
            count_query = select(func.count()).select_from(query.subquery())
            total_result = await self.session.execute(count_query)
            total = total_result.scalar_one()

            # Apply ordering
            if order_by and hasattr(self.model, order_by):
                order_column = getattr(self.model, order_by)
                query = query.order_by(order_column.desc() if order_desc else order_column.asc())

            # Apply pagination
            query = query.offset((page - 1) * size).limit(size)

            # Execute query
            result = await self.session.execute(query)
            items = list(result.scalars().all())

            return items, total
        except Exception as e:
            logger.error(f"Error paginating {self.model.__name__}: {e}")
            raise

    async def commit(self) -> None:
        """Commit transaction."""
        await self.session.commit()

    async def rollback(self) -> None:
        """Rollback transaction."""
        await self.session.rollback()

    async def flush(self) -> None:
        """Flush session."""
        await self.session.flush()

    async def refresh(self, instance: ModelType) -> None:
        """
        Refresh instance from database.

        Args:
            instance: Model instance to refresh
        """
        await self.session.refresh(instance)
