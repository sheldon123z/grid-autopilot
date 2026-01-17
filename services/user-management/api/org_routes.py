"""
Organization management API routes.
"""
from typing import Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..middleware.auth import require_permission, CurrentUser
from ..models.schemas import (
    OrganizationCreate,
    OrganizationUpdate,
    OrganizationResponse,
    OrganizationListResponse,
)
from ..services.org_service import OrgService


router = APIRouter(prefix="/api/v1/organizations", tags=["Organizations"])


@router.get("", response_model=OrganizationListResponse)
async def get_organizations(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    is_active: Optional[bool] = None,
    current_user: CurrentUser = Depends(require_permission("organizations:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    Get paginated list of organizations.

    Requires permission: organizations:read
    """
    org_service = OrgService(db)
    return await org_service.get_organizations(
        page=page,
        size=size,
        is_active=is_active,
    )


@router.post("", response_model=OrganizationResponse, status_code=201)
async def create_organization(
    request: Request,
    org_create: OrganizationCreate,
    current_user: CurrentUser = Depends(require_permission("organizations:create")),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new organization.

    Requires permission: organizations:create
    """
    org_service = OrgService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await org_service.create_organization(
        org_create=org_create,
        current_user_id=current_user.user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get("/{org_id}", response_model=OrganizationResponse)
async def get_organization(
    org_id: int,
    current_user: CurrentUser = Depends(require_permission("organizations:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    Get organization by ID.

    Requires permission: organizations:read
    """
    org_service = OrgService(db)
    org = await org_service.get_organization_by_id(org_id)

    if not org:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    return org


@router.put("/{org_id}", response_model=OrganizationResponse)
async def update_organization(
    request: Request,
    org_id: int,
    org_update: OrganizationUpdate,
    current_user: CurrentUser = Depends(require_permission("organizations:update")),
    db: AsyncSession = Depends(get_db),
):
    """
    Update organization.

    Requires permission: organizations:update
    """
    org_service = OrgService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await org_service.update_organization(
        org_id=org_id,
        org_update=org_update,
        current_user_id=current_user.user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.delete("/{org_id}")
async def delete_organization(
    request: Request,
    org_id: int,
    current_user: CurrentUser = Depends(require_permission("organizations:delete")),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete organization.

    Requires permission: organizations:delete
    """
    org_service = OrgService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await org_service.delete_organization(
        org_id=org_id,
        current_user_id=current_user.user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
