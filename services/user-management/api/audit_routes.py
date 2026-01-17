"""
Audit log API routes.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..middleware.auth import require_permission, CurrentUser
from ..models.schemas import AuditLogListResponse
from ..services.audit_service import AuditService


router = APIRouter(prefix="/api/v1/audit", tags=["Audit Logs"])


@router.get("/logs", response_model=AuditLogListResponse)
async def get_audit_logs(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    user_id: Optional[UUID] = None,
    action: Optional[str] = None,
    resource_type: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: CurrentUser = Depends(require_permission("audit:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    Get paginated audit logs with filters.

    Requires permission: audit:read
    """
    audit_service = AuditService(db)
    return await audit_service.get_audit_logs(
        page=page,
        size=size,
        user_id=user_id,
        organization_id=current_user.organization_id,
        action=action,
        resource_type=resource_type,
        start_date=start_date,
        end_date=end_date,
    )
