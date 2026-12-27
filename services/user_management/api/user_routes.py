"""
User management API routes.
"""

from enum import Enum, StrEnum
from typing import Optional
from uuid import UUID

from database import get_db
from fastapi import (APIRouter, Depends, File, HTTPException, Query, Request,
                     UploadFile, status)
from middleware.auth import CurrentUser, get_current_user, require_permission
from models.schemas import (AvatarUploadResponse, UserCreate, UserListResponse,
                            UserProfileResponse, UserProfileUpdate,
                            UserResponse, UserUpdate)
from sqlalchemy.ext.asyncio import AsyncSession

from services.user_service import UserService


# P0 SECURITY FIX: Whitelist for order_by parameter to prevent SQL injection
# OWASP Reference: A03:2021 - Injection
class UserSortField(StrEnum):
    """Allowed fields for sorting users. Using Enum prevents SQL injection attacks."""

    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    USERNAME = "username"
    EMAIL = "email"
    LAST_LOGIN_AT = "last_login_at"


router = APIRouter(prefix="/api/v1/users", tags=["Users"])

# Maximum avatar file size: 2MB
MAX_AVATAR_SIZE = 2 * 1024 * 1024
# Allowed image MIME types
ALLOWED_AVATAR_TYPES = {"image/jpeg", "image/png", "image/gif"}


# ==========================================
# Current User Profile Endpoints
# ==========================================


@router.get("/me/profile", response_model=UserProfileResponse)
async def get_my_profile(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get current user's profile.

    Returns complete user profile including roles and permissions.
    """
    user_service = UserService(db)
    profile = await user_service.get_user_profile(current_user.user_id)

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return profile


@router.put("/me/profile", response_model=UserProfileResponse)
async def update_my_profile(
    request: Request,
    profile_update: UserProfileUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update current user's profile.

    Users can update their own basic information (display name, phone, email, settings).
    """
    user_service = UserService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await user_service.update_user_profile(
        user_id=current_user.user_id,
        profile_update=profile_update,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post("/me/avatar", response_model=AvatarUploadResponse)
async def upload_my_avatar(
    request: Request,
    file: UploadFile = File(...),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload current user's avatar.

    Supported formats: JPG, PNG, GIF
    Maximum file size: 2MB
    """
    # Validate file type
    if file.content_type not in ALLOWED_AVATAR_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="仅支持 JPG, PNG, GIF 格式的图片",
        )

    # Read and validate file size
    content = await file.read()
    if len(content) > MAX_AVATAR_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="图片大小不能超过 2MB",
        )

    user_service = UserService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    avatar_url = await user_service.upload_user_avatar(
        user_id=current_user.user_id,
        file_content=content,
        file_name=file.filename or "avatar",
        content_type=file.content_type,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    return AvatarUploadResponse(avatar_url=avatar_url)


# ==========================================
# User Management Endpoints (Admin)
# ==========================================


@router.get("", response_model=UserListResponse)
async def get_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    is_active: bool | None = None,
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
    cursor: str | None = Query(None, description="Cursor for pagination"),
    size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    is_active: bool | None = None,
    order_by: UserSortField = Query(
        UserSortField.CREATED_AT,
        description="Column to order by (whitelist: created_at, updated_at, username, email, last_login_at)",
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
