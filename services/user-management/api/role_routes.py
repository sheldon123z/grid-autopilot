"""
Role and permission management API routes.
"""
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..middleware.auth import require_permission, CurrentUser
from ..models.schemas import (
    RoleCreate,
    RoleUpdate,
    RoleResponse,
    RoleListResponse,
    PermissionListResponse,
)
from ..services.role_service import RoleService


router = APIRouter(prefix="/api/v1", tags=["Roles & Permissions"])


@router.get("/roles", response_model=RoleListResponse)
async def get_roles(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: CurrentUser = Depends(require_permission("roles:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    Get paginated list of roles.

    Requires permission: roles:read
    """
    role_service = RoleService(db)
    return await role_service.get_roles(
        page=page,
        size=size,
        organization_id=current_user.organization_id,
    )


@router.post("/roles", response_model=RoleResponse, status_code=201)
async def create_role(
    request: Request,
    role_create: RoleCreate,
    current_user: CurrentUser = Depends(require_permission("roles:create")),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new role.

    Requires permission: roles:create
    """
    role_service = RoleService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await role_service.create_role(
        role_create=role_create,
        current_user_id=current_user.user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get("/roles/{role_id}", response_model=RoleResponse)
async def get_role(
    role_id: int,
    current_user: CurrentUser = Depends(require_permission("roles:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    Get role by ID.

    Requires permission: roles:read
    """
    role_service = RoleService(db)
    role = await role_service.get_role_by_id(role_id)

    if not role:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found",
        )

    return role


@router.put("/roles/{role_id}", response_model=RoleResponse)
async def update_role(
    request: Request,
    role_id: int,
    role_update: RoleUpdate,
    current_user: CurrentUser = Depends(require_permission("roles:update")),
    db: AsyncSession = Depends(get_db),
):
    """
    Update role.

    Requires permission: roles:update
    """
    role_service = RoleService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await role_service.update_role(
        role_id=role_id,
        role_update=role_update,
        current_user_id=current_user.user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.delete("/roles/{role_id}")
async def delete_role(
    request: Request,
    role_id: int,
    current_user: CurrentUser = Depends(require_permission("roles:delete")),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete role.

    Requires permission: roles:delete
    """
    role_service = RoleService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await role_service.delete_role(
        role_id=role_id,
        current_user_id=current_user.user_id,
        organization_id=current_user.organization_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get("/permissions", response_model=PermissionListResponse)
async def get_permissions(
    current_user: CurrentUser = Depends(require_permission("roles:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    Get all available permissions.

    Requires permission: roles:read
    """
    role_service = RoleService(db)
    permissions = await role_service.get_permissions()
    return PermissionListResponse(items=permissions)


@router.post("/roles/{role_id}/permissions")
async def assign_permissions(
    request: Request,
    role_id: int,
    permission_ids: list[int],
    current_user: CurrentUser = Depends(require_permission("roles:update")),
    db: AsyncSession = Depends(get_db),
):
    """
    Assign permissions to role.

    Requires permission: roles:update
    """
    role_service = RoleService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await role_service.assign_permissions_to_role(
        role_id=role_id,
        permission_ids=permission_ids,
        current_user_id=current_user.user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
