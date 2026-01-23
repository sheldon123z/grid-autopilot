"""
User management API routes.
"""
from enum import Enum
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import get_current_user, require_permission, CurrentUser
from models.schemas import (
    UserCreate,
    UserUpdate,
    UserResponse,
    UserListResponse,
)
from services.user_service import UserService


# P0 SECURITY FIX: Whitelist for order_by parameter to prevent SQL injection
# OWASP Reference: A03:2021 - Injection
class UserSortField(str, Enum):
    """Allowed fields for sorting users. Using Enum prevents SQL injection attacks."""
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    USERNAME = "username"
    EMAIL = "email"
    LAST_LOGIN_AT = "last_login_at"


router = APIRouter(prefix="/api/v1/users", tags=["Users"])


@router.get("", response_model=UserListResponse)
async def get_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    current_user: CurrentUser = Depends(require_permission("users:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    Get paginated list of users.

    Requires permission: users:read
    """
    user_service = UserService(db)
    return await user_service.get_users(
        page=page,
        size=size,
        organization_id=current_user.organization_id,
        search=search,
        is_active=is_active,
    )


@router.get("/cursor", response_model=dict)
async def get_users_cursor(
    cursor: Optional[str] = Query(None, description="Cursor for pagination"),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    order_by: UserSortField = Query(
        UserSortField.CREATED_AT,
        description="Column to order by (whitelist: created_at, updated_at, username, email, last_login_at)"
    ),
    order_desc: bool = Query(True, description="Order descending"),
    current_user: CurrentUser = Depends(require_permission("users:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    Get users with cursor-based pagination (constant-time performance).

    Cursor-based pagination provides O(1) performance regardless of page depth,
    unlike offset pagination which degrades for deep pages (e.g., page 1000).

    Usage:
        1. First page: GET /users/cursor?size=20
        2. Next page: GET /users/cursor?cursor=<next_cursor>&size=20
        3. Continue until has_more=false

    Requires permission: users:read

    Returns:
        {
            "data": [...],              # List of users
            "next_cursor": "...",       # Cursor for next page (null if no more)
            "has_more": true,           # Whether more records exist
            "page_size": 20             # Requested page size
        }
    """
    user_service = UserService(db)
    return await user_service.get_users_cursor_paginated(
        cursor=cursor,
        size=size,
        organization_id=current_user.organization_id,
        search=search,
        is_active=is_active,
        order_by=order_by.value,  # Extract string value from Enum
        order_desc=order_desc,
    )


@router.post("", response_model=UserResponse, status_code=201)
async def create_user(
    request: Request,
    user_create: UserCreate,
    current_user: CurrentUser = Depends(require_permission("users:create")),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new user.

    Requires permission: users:create
    """
    user_service = UserService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await user_service.create_user(
        user_create=user_create,
        current_user_id=current_user.user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    current_user: CurrentUser = Depends(require_permission("users:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    Get user by ID.

    Requires permission: users:read
    """
    user_service = UserService(db)
    user = await user_service.get_user_by_id(user_id)

    if not user:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return user


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    request: Request,
    user_id: UUID,
    user_update: UserUpdate,
    current_user: CurrentUser = Depends(require_permission("users:update")),
    db: AsyncSession = Depends(get_db),
):
    """
    Update user.

    Requires permission: users:update
    """
    user_service = UserService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await user_service.update_user(
        user_id=user_id,
        user_update=user_update,
        current_user_id=current_user.user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.delete("/{user_id}")
async def delete_user(
    request: Request,
    user_id: UUID,
    current_user: CurrentUser = Depends(require_permission("users:delete")),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete user.

    Requires permission: users:delete
    """
    user_service = UserService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await user_service.delete_user(
        user_id=user_id,
        current_user_id=current_user.user_id,
        organization_id=current_user.organization_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.patch("/{user_id}/activate")
async def activate_user(
    request: Request,
    user_id: UUID,
    current_user: CurrentUser = Depends(require_permission("users:update")),
    db: AsyncSession = Depends(get_db),
):
    """
    Activate user.

    Requires permission: users:update
    """
    user_service = UserService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await user_service.activate_user(
        user_id=user_id,
        current_user_id=current_user.user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.patch("/{user_id}/deactivate")
async def deactivate_user(
    request: Request,
    user_id: UUID,
    current_user: CurrentUser = Depends(require_permission("users:update")),
    db: AsyncSession = Depends(get_db),
):
    """
    Deactivate user.

    Requires permission: users:update
    """
    user_service = UserService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await user_service.deactivate_user(
        user_id=user_id,
        current_user_id=current_user.user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post("/{user_id}/roles")
async def assign_roles(
    request: Request,
    user_id: UUID,
    role_ids: list[int],
    current_user: CurrentUser = Depends(require_permission("users:update")),
    db: AsyncSession = Depends(get_db),
):
    """
    Assign roles to user.

    Requires permission: users:update
    """
    user_service = UserService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await user_service.assign_roles_to_user(
        user_id=user_id,
        role_ids=role_ids,
        organization_id=current_user.organization_id,
        current_user_id=current_user.user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
