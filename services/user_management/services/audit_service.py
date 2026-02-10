"""
Audit service for logging system operations.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from repositories.audit_repository import AuditRepository


class AuditService:
    """Audit logging service."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.audit_repo = AuditRepository(db)

    async def create_audit_log(
        self,
        user_id: Optional[UUID],
        organization_id: Optional[int],
        action: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        old_values: Optional[dict] = None,
        new_values: Optional[dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        status: str = "success",
        error_message: Optional[str] = None,
    ):
        """
        Create an audit log entry.

        Args:
            user_id: User who performed the action
            organization_id: Organization context
            action: Action performed (e.g., "login", "create_user")
            resource_type: Type of resource affected (e.g., "user", "role")
            resource_id: ID of resource affected
            old_values: Previous values (for updates)
            new_values: New values (for creates/updates)
            ip_address: Client IP address
            user_agent: User agent string
            status: Operation status ("success" or "failure")
            error_message: Error message if status is failure
        """
        data = {
            "user_id": user_id,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "old_values": old_values,
            "new_values": new_values,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "status": status,
            "error_message": error_message,
        }
        await self.audit_repo.create(data, organization_id=organization_id)

    async def get_audit_logs(
        self,
        page: int = 1,
        size: int = 20,
        user_id: Optional[UUID] = None,
        organization_id: Optional[int] = None,
        action: Optional[str] = None,
        resource_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ):
        """
        Get paginated audit logs with filters.

        Args:
            page: Page number
            size: Page size
            user_id: Filter by user
            organization_id: Filter by organization
            action: Filter by action
            resource_type: Filter by resource type
            start_date: Filter by start date
            end_date: Filter by end date

        Returns:
            Paginated audit logs
        """
        return await self.audit_repo.get_audit_logs_paginated(
            page=page,
            size=size,
            user_id=user_id,
            organization_id=organization_id,
            action=action,
            resource_type=resource_type,
            start_date=start_date,
            end_date=end_date,
        )
