"""
Base repository with common CRUD operations and multi-tenant support.

Copied from shared/db/repositories for standalone deployment.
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

    def _enforce_query_limit(self, limit: int, context: str = "") -> int:
        """
        Enforce query result limit to prevent resource exhaustion.

        Args:
            limit: Requested limit
            context: Context string for logging

        Returns:
            Validated limit (capped at MAX_ROWS_PER_QUERY)
        """
        try:
            from config import settings

            max_limit = settings.MAX_ROWS_PER_QUERY
        except ImportError:
            max_limit = 1000

        if limit <= 0:
            raise ValueError(f"Query limit must be positive, got {limit}")

        if limit > max_limit:
            logger.warning(
                f"{self.model.__name__}.{context}: Query limit {limit} exceeds "
                f"MAX_ROWS_PER_QUERY {max_limit}, capping at {max_limit}"
            )
            return max_limit

        return limit

    async def get_by_id(
        self,
        id: Any,
        organization_id: int | None = None,
    ) -> ModelType | None:
        """Get record by ID."""
        try:
            query = select(self.model).where(self.model.id == id)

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
        """Get records by IDs."""
        try:
            try:
                from config import settings

                max_ids = settings.MAX_ROWS_PER_QUERY
            except ImportError:
                max_ids = 1000

            if len(ids) > max_ids:
                raise ValueError(
                    f"Number of IDs ({len(ids)}) exceeds MAX_ROWS_PER_QUERY ({max_ids})."
                )

            query = select(self.model).where(self.model.id.in_(ids))

            if organization_id is not None and hasattr(self.model, "organization_id"):
                query = query.where(self.model.organization_id == organization_id)

            result = await self.session.execute(query)
            return list(result.scalars().all())
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"Error getting {self.model.__name__} by IDs: {e}")
            raise

    async def get_all(
        self,
        organization_id: int | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[ModelType]:
        """Get all records with pagination."""
        try:
            limit = self._enforce_query_limit(limit, context="get_all")

            query = select(self.model)

            if organization_id is not None and hasattr(self.model, "organization_id"):
                query = query.where(self.model.organization_id == organization_id)

            query = query.offset(skip).limit(limit)
            result = await self.session.execute(query)
            return list(result.scalars().all())
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"Error getting all {self.model.__name__}: {e}")
            raise

    async def count(
        self,
        organization_id: int | None = None,
        filters: dict[str, Any] | None = None,
    ) -> int:
        """Count records."""
        try:
            query = select(func.count()).select_from(self.model)

            if organization_id is not None and hasattr(self.model, "organization_id"):
                query = query.where(self.model.organization_id == organization_id)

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
        """Create new record."""
        try:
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
        """Create multiple records."""
        try:
            instances = []
            for data in data_list:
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
        """Update record."""
        try:
            data = {k: v for k, v in data.items() if v is not None}

            query = (
                update(self.model).where(self.model.id == id).values(**data).returning(self.model)
            )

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
        """Delete record."""
        try:
            if soft_delete and hasattr(self.model, "is_active"):
                result = await self.update(
                    id=id,
                    data={"is_active": False},
                    organization_id=organization_id,
                )
                return result is not None
            else:
                query = delete(self.model).where(self.model.id == id)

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
        """Delete multiple records."""
        try:
            query = delete(self.model).where(self.model.id.in_(ids))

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
        """Check if record exists."""
        try:
            query = select(func.count()).select_from(self.model).where(self.model.id == id)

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
        """Paginate records with filtering and sorting."""
        try:
            if page < 1:
                raise ValueError(f"Page number must be >= 1, got {page}")

            try:
                from config import settings

                max_page_size = settings.MAX_PAGE_SIZE
            except ImportError:
                max_page_size = 100

            if size <= 0:
                raise ValueError(f"Page size must be positive, got {size}")

            if size > max_page_size:
                size = max_page_size

            query = select(self.model)

            if organization_id is not None and hasattr(self.model, "organization_id"):
                query = query.where(self.model.organization_id == organization_id)

            if filters:
                for column, value in filters.items():
                    if hasattr(self.model, column):
                        query = query.where(getattr(self.model, column) == value)

            count_query = select(func.count()).select_from(query.subquery())
            total_result = await self.session.execute(count_query)
            total = total_result.scalar_one()

            if order_by and hasattr(self.model, order_by):
                order_column = getattr(self.model, order_by)
                query = query.order_by(order_column.desc() if order_desc else order_column.asc())

            query = query.offset((page - 1) * size).limit(size)

            result = await self.session.execute(query)
            items = list(result.scalars().all())

            return items, total
        except ValueError:
            raise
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
        """Refresh instance from database."""
        await self.session.refresh(instance)
