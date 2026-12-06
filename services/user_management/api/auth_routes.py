"""
Authentication API routes.
"""

from database import get_db
from fastapi import APIRouter, Depends, Request
from middleware.auth import CurrentUser, get_current_user
from middleware.rate_limit import rate_limit_login
from models.schemas import (ChangePasswordRequest, LoginRequest, LoginResponse,
                            RefreshTokenRequest, RegisterRequest,
                            TokenResponse)
from sqlalchemy.ext.asyncio import AsyncSession

from services.auth_service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.post("/login", response_model=LoginResponse)
async def login(
    request: Request,
    login_req: LoginRequest,
    db: AsyncSession = Depends(get_db),
    _rate_limit: dict = Depends(rate_limit_login),
):
    """
    User login endpoint.

    Authenticates user and returns JWT tokens.

    Rate limit: 5 requests per minute per IP.
    """
    auth_service = AuthService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await auth_service.login(
        request=login_req,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post("/register", response_model=LoginResponse)
async def register(
    request: Request,
    register_req: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    User registration endpoint.

    Creates a new user account and returns JWT tokens for automatic login.
    New users are assigned to the default organization unless specified.
    """
    auth_service = AuthService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await auth_service.register(
        request=register_req,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post("/logout")
async def logout(
    request: Request,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    User logout endpoint.

    Invalidates the current access token and records logout in audit log.
    """
    auth_service = AuthService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    # Extract access token from Authorization header for blacklisting
    access_token = None
    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Bearer "):
        access_token = auth_header[7:]  # Remove "Bearer " prefix

    return await auth_service.logout(
        user_id=current_user.user_id,
        organization_id=current_user.organization_id,
        access_token=access_token,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_tokens(
    refresh_req: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Refresh access token endpoint.

    Uses refresh token to generate new token pair.
    """
    auth_service = AuthService(db)
    return await auth_service.refresh_tokens(refresh_req.refresh_token)


@router.post("/change-password")
async def change_password(
    request: Request,
    password_req: ChangePasswordRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Change password endpoint.

    Requires authentication.
    """
    auth_service = AuthService(db)

    # Get client info
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    return await auth_service.change_password(
        user_id=current_user.user_id,
        old_password=password_req.old_password,
        new_password=password_req.new_password,
        ip_address=ip_address,
        user_agent=user_agent,
    )
