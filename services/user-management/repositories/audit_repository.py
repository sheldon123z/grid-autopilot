"""
Audit repository for audit log management.
"""

import logging
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db.repositories import BaseRepository

from models.database import AuditLog

logger = logging.getLogger(__name__)


class AuditRepository(BaseRepository[AuditLog]):
    """
    Repository for audit log operations.

    Handles audit log creation and querying with advanced filtering.
    All operations automatically filter by organization_id for multi-tenant isolation.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize audit repository.

        Args:
            session: Database session
        """
        super().__init__(AuditLog, session)

    async def create_audit_log(
        self,
        action: str,
        organization_id: int,
        user_id: UUID | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        old_values: dict[str, Any] | None = None,
        new_values: dict[str, Any] | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        status: str = "success",
        error_message: str | None = None,
    ) -> AuditLog:
        """
        Create audit log entry.

        Args:
            action: Action performed (e.g., 'login', 'create_user', 'update_role')
            organization_id: Organization ID
            user_id: User ID who performed the action
            resource_type: Type of resource affected (e.g., 'user', 'role')
            resource_id: ID of affected resource
            old_values: Previous values (for updates)
            new_values: New values (for creates/updates)
            ip_address: Client IP address
            user_agent: Client user agent
            status: Operation status ('success', 'failure', 'pending')
            error_message: Error message if operation failed

        Returns:
            Created audit log instance
        """
        try:
            log_data = {
                "action": action,
                "organization_id": organization_id,
                "user_id": user_id,
                "resource_type": resource_type,
                "resource_id": resource_id,
                "old_values": old_values,
                "new_values": new_values,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "status": status,
                "error_message": error_message,
            }

            return await self.create(log_data, organization_id=organization_id)
        except Exception as e:
            logger.error(f"Error creating audit log: {e}")
            raise

    async def get_audit_logs_paginated(
        self,
        page: int = 1,
        size: int = 20,
        organization_id: int | None = None,
        user_id: UUID | None = None,
        action: str | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        status: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        search: str | None = None,
        order_by: str = "created_at",
        order_desc: bool = True,
    ) -> tuple[list[AuditLog], int]:
        """
        Get audit logs with advanced filtering and pagination.

        Args:
            page: Page number (1-indexed)
            size: Page size (capped at MAX_PAGE_SIZE)
            organization_id: Organization ID for filtering
            user_id: Filter by user ID
            action: Filter by action
            resource_type: Filter by resource type
            resource_id: Filter by resource ID
            status: Filter by status
            start_date: Filter by start date
            end_date: Filter by end date
            search: Search term (action, resource_type)
            order_by: Column to order by
            order_desc: Order descending if True

        Returns:
            Tuple of (audit_logs, total_count)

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
                    f"AuditLog.get_audit_logs_paginated: Page size {size} exceeds "
                    f"MAX_PAGE_SIZE {max_page_size}, capping at {max_page_size}"
                )
                size = max_page_size

            # Build query
            query = select(AuditLog)

            # Apply organization filter
            if organization_id is not None:
                query = query.where(AuditLog.organization_id == organization_id)

            # Apply user filter
            if user_id is not None:
                query = query.where(AuditLog.user_id == user_id)

            # Apply action filter
            if action is not None:
                query = query.where(AuditLog.action == action)

            # Apply resource type filter
            if resource_type is not None:
                query = query.where(AuditLog.resource_type == resource_type)

            # Apply resource ID filter
            if resource_id is not None:
                query = query.where(AuditLog.resource_id == resource_id)

            # Apply status filter
            if status is not None:
                query = query.where(AuditLog.status == status)

            # Apply date range filter
            if start_date is not None:
                query = query.where(AuditLog.created_at >= start_date)

            if end_date is not None:
                query = query.where(AuditLog.created_at <= end_date)

            # Apply search filter
            if search:
                search_term = f"%{search}%"
                query = query.where(
                    or_(
                        AuditLog.action.ilike(search_term),
                        AuditLog.resource_type.ilike(search_term),
                    )
                )

            # Count total
            count_query = select(func.count()).select_from(query.subquery())
            total_result = await self.session.execute(count_query)
            total = total_result.scalar_one()

            # Apply ordering
            if hasattr(AuditLog, order_by):
                order_column = getattr(AuditLog, order_by)
                query = query.order_by(order_column.desc() if order_desc else order_column.asc())

            # Apply pagination
            query = query.offset((page - 1) * size).limit(size)

            # Execute query
            result = await self.session.execute(query)
            logs = list(result.scalars().all())

            return logs, total
        except Exception as e:
            logger.error(f"Error getting audit logs paginated: {e}")
            raise

    async def get_audit_logs_by_user(
        self,
        user_id: UUID,
        organization_id: int | None = None,
        limit: int = 100,
    ) -> list[AuditLog]:
        """
        Get recent audit logs for a user.

        Args:
            user_id: User ID
            organization_id: Organization ID for filtering
            limit: Maximum number of logs to return (capped at MAX_ROWS_PER_QUERY)

        Returns:
            List of audit logs

        Raises:
            ValueError: If limit is invalid
        """
        try:
            # Enforce query limit
            limit = self._enforce_query_limit(limit, context="get_audit_logs_by_user")

            query = select(AuditLog).where(AuditLog.user_id == user_id)

            if organization_id is not None:
                query = query.where(AuditLog.organization_id == organization_id)

            query = query.order_by(AuditLog.created_at.desc()).limit(limit)

            result = await self.session.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting audit logs by user: {e}")
            raise

    async def get_audit_logs_by_resource(
        self,
        resource_type: str,
        resource_id: str,
        organization_id: int | None = None,
        limit: int = 100,
    ) -> list[AuditLog]:
        """
        Get audit logs for a specific resource.

        Args:
            resource_type: Resource type (e.g., 'user', 'role')
            resource_id: Resource ID
            organization_id: Organization ID for filtering
            limit: Maximum number of logs to return (capped at MAX_ROWS_PER_QUERY)

        Returns:
            List of audit logs

        Raises:
            ValueError: If limit is invalid
        """
        try:
            # Enforce query limit
            limit = self._enforce_query_limit(limit, context="get_audit_logs_by_resource")

            query = select(AuditLog).where(
                AuditLog.resource_type == resource_type,
                AuditLog.resource_id == resource_id,
            )

            if organization_id is not None:
                query = query.where(AuditLog.organization_id == organization_id)

            query = query.order_by(AuditLog.created_at.desc()).limit(limit)

            result = await self.session.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting audit logs by resource: {e}")
            raise

    async def get_audit_logs_by_action(
        self,
        action: str,
        organization_id: int | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 100,
    ) -> list[AuditLog]:
        """
        Get audit logs by action type.

        Args:
            action: Action type (e.g., 'login', 'create_user')
            organization_id: Organization ID for filtering
            start_date: Start date for filtering
            end_date: End date for filtering
            limit: Maximum number of logs to return (capped at MAX_ROWS_PER_QUERY)

        Returns:
            List of audit logs

        Raises:
            ValueError: If limit is invalid
        """
        try:
            # Enforce query limit
            limit = self._enforce_query_limit(limit, context="get_audit_logs_by_action")

            query = select(AuditLog).where(AuditLog.action == action)

            if organization_id is not None:
                query = query.where(AuditLog.organization_id == organization_id)

            if start_date is not None:
                query = query.where(AuditLog.created_at >= start_date)

            if end_date is not None:
                query = query.where(AuditLog.created_at <= end_date)

            query = query.order_by(AuditLog.created_at.desc()).limit(limit)

            result = await self.session.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting audit logs by action: {e}")
            raise

    async def get_failed_operations(
        self,
        organization_id: int | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 100,
    ) -> list[AuditLog]:
        """
        Get failed operation logs.

        Args:
            organization_id: Organization ID for filtering
            start_date: Start date for filtering
            end_date: End date for filtering
            limit: Maximum number of logs to return (capped at MAX_ROWS_PER_QUERY)

        Returns:
            List of failed audit logs

        Raises:
            ValueError: If limit is invalid
        """
        try:
            # Enforce query limit
            limit = self._enforce_query_limit(limit, context="get_failed_operations")

            query = select(AuditLog).where(AuditLog.status == "failure")

            if organization_id is not None:
                query = query.where(AuditLog.organization_id == organization_id)

            if start_date is not None:
                query = query.where(AuditLog.created_at >= start_date)

            if end_date is not None:
                query = query.where(AuditLog.created_at <= end_date)

            query = query.order_by(AuditLog.created_at.desc()).limit(limit)

            result = await self.session.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting failed operations: {e}")
            raise

    async def get_audit_statistics(
        self,
        organization_id: int | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> dict[str, Any]:
        """
        Get audit statistics.

        Args:
            organization_id: Organization ID for filtering
            start_date: Start date for filtering
            end_date: End date for filtering

        Returns:
            Dictionary with statistics (total_operations, failed_operations, unique_users, etc.)
        """
        try:
            # Build base query
            base_query = select(AuditLog)

            if organization_id is not None:
                base_query = base_query.where(AuditLog.organization_id == organization_id)

            if start_date is not None:
                base_query = base_query.where(AuditLog.created_at >= start_date)

            if end_date is not None:
                base_query = base_query.where(AuditLog.created_at <= end_date)

            # Total operations
            total_query = select(func.count()).select_from(base_query.subquery())
            total_result = await self.session.execute(total_query)
            total_operations = total_result.scalar_one()

            # Failed operations
            failed_query = select(func.count()).select_from(
                base_query.where(AuditLog.status == "failure").subquery()
            )
            failed_result = await self.session.execute(failed_query)
            failed_operations = failed_result.scalar_one()

            # Unique users
            users_query = select(func.count(func.distinct(AuditLog.user_id))).select_from(
                base_query.subquery()
            )
            users_result = await self.session.execute(users_query)
            unique_users = users_result.scalar_one()

            # Most common actions
            actions_query = (
                select(AuditLog.action, func.count(AuditLog.action).label("count"))
                .select_from(base_query.subquery())
                .group_by(AuditLog.action)
                .order_by(func.count(AuditLog.action).desc())
                .limit(10)
            )
            actions_result = await self.session.execute(actions_query)
            top_actions = [{"action": row[0], "count": row[1]} for row in actions_result.all()]

            return {
                "total_operations": total_operations,
                "failed_operations": failed_operations,
                "success_rate": (
                    (total_operations - failed_operations) / total_operations * 100
                    if total_operations > 0
                    else 0
                ),
                "unique_users": unique_users,
                "top_actions": top_actions,
            }
        except Exception as e:
            logger.error(f"Error getting audit statistics: {e}")
            raise

    async def cleanup_old_logs(
        self,
        days_to_keep: int = 90,
        organization_id: int | None = None,
    ) -> int:
        """
        Delete audit logs older than specified days.

        Args:
            days_to_keep: Number of days to keep logs
            organization_id: Organization ID for filtering

        Returns:
            Number of deleted logs
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)

            query = select(AuditLog).where(AuditLog.created_at < cutoff_date)

            if organization_id is not None:
                query = query.where(AuditLog.organization_id == organization_id)

            # Get IDs to delete
            result = await self.session.execute(query)
            logs_to_delete = [log.id for log in result.scalars().all()]

            if not logs_to_delete:
                return 0

            # Delete logs
            return await self.delete_many(logs_to_delete, organization_id)
        except Exception as e:
            logger.error(f"Error cleaning up old logs: {e}")
            raise


