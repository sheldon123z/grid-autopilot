"""
Authentication service for login, logout, and token management.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from config import settings
from exceptions import (AccountInactiveException, AccountLockedException,
                        InvalidCredentialsException, InvalidTokenException,
                        OrganizationNotFoundException,
                        PasswordValidationException,
                        UserAlreadyExistsException, UserNotFoundException)
from models.database import UserRole
from models.schemas import (LoginRequest, LoginResponse, RegisterRequest,
                            TokenResponse, UserResponse)
from repositories.org_repository import OrganizationRepository
from repositories.role_repository import RoleRepository
from repositories.user_repository import UserRepository
from sqlalchemy.ext.asyncio import AsyncSession
from utils.jwt import create_access_token_simple as create_access_token
from utils.jwt import create_refresh_token_simple as create_refresh_token
from utils.jwt import (decode_token, get_token_expiration, get_token_jti,
                       verify_token_type)
from utils.password import (hash_password, validate_password_strength,
                            verify_password)
from utils.token_blacklist import token_blacklist

from .audit_service import AuditService


class AuthService:
    """Authentication service."""

    DEFAULT_ORGANIZATION_SLUG = "default"

    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.org_repo = OrganizationRepository(db)
        self.role_repo = RoleRepository(db)
        self.audit_service = AuditService(db)

    async def login(
        self,
        request: LoginRequest,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> LoginResponse:
        """
        Authenticate user and generate tokens.

        Args:
            request: Login request with username/password
            ip_address: Client IP address
            user_agent: User agent string

        Returns:
            LoginResponse with tokens and user info

        Raises:
            HTTPException: If authentication fails
        """
        # Get user by username
        user = await self.user_repo.get_user_by_username(request.username)

        if not user:
            # Log failed login attempt
            await self.audit_service.create_audit_log(
                user_id=None,
                organization_id=None,
                action="login_failed",
                resource_type="user",
                resource_id=request.username,
                ip_address=ip_address,
                user_agent=user_agent,
                status="failure",
                error_message="Invalid username",
            )
            raise InvalidCredentialsException("Invalid username or password")

        # Check if account is locked
        if user.is_locked:
            await self.audit_service.create_audit_log(
                user_id=user.id,
                organization_id=user.organization_id,
                action="login_failed",
                resource_type="user",
                resource_id=str(user.id),
                ip_address=ip_address,
                user_agent=user_agent,
                status="failure",
                error_message="Account locked",
            )
            raise AccountLockedException(
                f"Account is locked. Try again after {settings.ACCOUNT_LOCKOUT_MINUTES} minutes."
            )

        # Check if account is active
        if not user.is_active:
            await self.audit_service.create_audit_log(
                user_id=user.id,
                organization_id=user.organization_id,
                action="login_failed",
                resource_type="user",
                resource_id=str(user.id),
                ip_address=ip_address,
                user_agent=user_agent,
                status="failure",
                error_message="Account inactive",
            )
            raise AccountInactiveException("Account is inactive")

        # Verify password
        if not verify_password(request.password, user.password_hash):
            # Increment failed login attempts
            user.failed_login_attempts += 1

            # Lock account if max attempts reached
            if user.failed_login_attempts >= settings.MAX_LOGIN_ATTEMPTS:
                user.is_locked = True
                await self.db.commit()

                await self.audit_service.create_audit_log(
                    user_id=user.id,
                    organization_id=user.organization_id,
                    action="account_locked",
                    resource_type="user",
                    resource_id=str(user.id),
                    ip_address=ip_address,
                    user_agent=user_agent,
                    status="success",
                    new_values={"reason": "Max login attempts exceeded"},
                )

                raise AccountLockedException(
                    f"Account locked due to too many failed login attempts. Try again after {settings.ACCOUNT_LOCKOUT_MINUTES} minutes."
                )

            await self.db.commit()

            await self.audit_service.create_audit_log(
                user_id=user.id,
                organization_id=user.organization_id,
                action="login_failed",
                resource_type="user",
                resource_id=str(user.id),
                ip_address=ip_address,
                user_agent=user_agent,
                status="failure",
                error_message="Invalid password",
            )

            raise InvalidCredentialsException("Invalid username or password")

        # Reset failed login attempts on successful login
        user.failed_login_attempts = 0
        user.is_locked = False
        user.last_login_at = datetime.utcnow()
        await self.db.flush()  # Flush changes but don't commit yet to avoid expiring attributes
        await self.db.refresh(user)  # Refresh to get updated values

        # Get user roles and permissions
        roles, permissions = await self.user_repo.get_user_roles_and_permissions(user.id)

        # Generate tokens
        access_token = create_access_token(
            user_id=user.id,
            username=user.username,
            email=user.email,
            roles=roles,
            permissions=permissions,
            organization_id=user.organization_id,
        )

        refresh_token = create_refresh_token(
            user_id=user.id,
            organization_id=user.organization_id,
        )

        # Log successful login
        await self.audit_service.create_audit_log(
            user_id=user.id,
            organization_id=user.organization_id,
            action="login",
            resource_type="user",
            resource_id=str(user.id),
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        # Build user response
        user_response = UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            phone=user.phone,
            avatar_url=user.avatar_url,
            organization_id=user.organization_id,
            is_active=user.is_active,
            is_locked=user.is_locked,
            last_login_at=user.last_login_at,
            created_at=user.created_at,
            updated_at=user.updated_at,
            settings=user.settings,
            roles=roles,
            permissions=permissions,
            current_organization=None,  # Avoid lazy loading
            organizations=[],  # Avoid lazy loading
        )

        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=user_response,
        )

    async def logout(
        self,
        user_id: UUID,
        organization_id: int,
        access_token: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> dict:
        """
        Log out user, invalidate token, and record audit log.

        Args:
            user_id: User UUID
            organization_id: Organization ID
            access_token: Current access token to invalidate (optional)
            ip_address: Client IP address
            user_agent: User agent string

        Returns:
            Success message
        """
        # Invalidate the access token by adding it to the blacklist
        if access_token:
            try:
                payload = decode_token(access_token)
                jti = get_token_jti(payload)
                expires_at = get_token_expiration(payload)
                if jti and expires_at:
                    token_blacklist.add(jti, expires_at)
            except Exception:
                # Token may be invalid but logout should still succeed
                pass

        await self.audit_service.create_audit_log(
            user_id=user_id,
            organization_id=organization_id,
            action="logout",
            resource_type="user",
            resource_id=str(user_id),
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        return {"message": "Logged out successfully"}

    async def refresh_tokens(self, refresh_token: str) -> TokenResponse:
        """
        Refresh access token using refresh token with token rotation.

        Implements Refresh Token Rotation (RTR) for enhanced security:
        - Old refresh token is invalidated after use
        - Prevents token replay attacks

        Args:
            refresh_token: Refresh token string

        Returns:
            New token pair

        Raises:
            HTTPException: If refresh token is invalid or blacklisted
        """
        try:
            payload = decode_token(refresh_token)

            # Verify token type
            if not verify_token_type(payload, "refresh"):
                raise InvalidTokenException("Invalid token type")

            # Check if token has been revoked (token reuse detection)
            old_jti = get_token_jti(payload)
            if old_jti and token_blacklist.is_blacklisted(old_jti):
                raise InvalidTokenException("Refresh token has been revoked")

            user_id = UUID(payload.get("sub"))
            payload.get("organization_id")

            # Get user
            user = await self.user_repo.get_by_id(user_id)
            if not user or not user.is_active:
                raise InvalidTokenException("User not found or inactive")

            # Get user roles and permissions
            roles, permissions = await self.user_repo.get_user_roles_and_permissions(user.id)

            # Invalidate the old refresh token (Refresh Token Rotation)
            old_expires_at = get_token_expiration(payload)
            if old_jti and old_expires_at:
                token_blacklist.add(old_jti, old_expires_at)

            # Generate new tokens
            new_access_token = create_access_token(
                user_id=user.id,
                username=user.username,
                email=user.email,
                roles=roles,
                permissions=permissions,
                organization_id=user.organization_id,
            )

            new_refresh_token = create_refresh_token(
                user_id=user.id,
                organization_id=user.organization_id,
            )

            return TokenResponse(
                access_token=new_access_token,
                refresh_token=new_refresh_token,
                token_type="bearer",
                expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            )

        except InvalidTokenException:
            raise
        except Exception:
            raise InvalidTokenException("Invalid or expired refresh token")

    async def change_password(
        self,
        user_id: UUID,
        old_password: str,
        new_password: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> dict:
        """
        Change user password.

        Args:
            user_id: User UUID
            old_password: Current password
            new_password: New password
            ip_address: Client IP address
            user_agent: User agent string

        Returns:
            Success message

        Raises:
            HTTPException: If password change fails
        """
        # Get user
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise UserNotFoundException("User not found")

        # Verify old password
        if not verify_password(old_password, user.password_hash):
            await self.audit_service.create_audit_log(
                user_id=user_id,
                organization_id=user.organization_id,
                action="change_password_failed",
                resource_type="user",
                resource_id=str(user_id),
                ip_address=ip_address,
                user_agent=user_agent,
                status="failure",
                error_message="Invalid old password",
            )
            raise InvalidCredentialsException("Invalid old password")

        # Validate new password strength
        is_valid, errors = validate_password_strength(new_password)
        if not is_valid:
            raise PasswordValidationException(
                "Password does not meet requirements", details={"errors": errors}
            )

        # Update password
        user.password_hash = hash_password(new_password)
        await self.db.commit()

        # Log password change
        await self.audit_service.create_audit_log(
            user_id=user_id,
            organization_id=user.organization_id,
            action="change_password",
            resource_type="user",
            resource_id=str(user_id),
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        return {"message": "Password changed successfully"}

    async def register(
        self,
        request: RegisterRequest,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> LoginResponse:
        """
        Register a new user and automatically log them in.

        Args:
            request: Registration request with username, email, password
            ip_address: Client IP address
            user_agent: User agent string

        Returns:
            LoginResponse with tokens and user info

        Raises:
            UserAlreadyExistsException: If username or email already exists
            OrganizationNotFoundException: If specified organization not found
            PasswordValidationException: If password doesn't meet requirements
        """
        # Check if username already exists
        existing_user = await self.user_repo.get_user_by_username(request.username)
        if existing_user:
            await self.audit_service.create_audit_log(
                user_id=None,
                organization_id=None,
                action="register_failed",
                resource_type="user",
                resource_id=request.username,
                ip_address=ip_address,
                user_agent=user_agent,
                status="failure",
                error_message="Username already exists",
            )
            raise UserAlreadyExistsException(f"Username '{request.username}' already exists")

        # Check if email already exists
        existing_user = await self.user_repo.get_user_by_email(request.email)
        if existing_user:
            await self.audit_service.create_audit_log(
                user_id=None,
                organization_id=None,
                action="register_failed",
                resource_type="user",
                resource_id=request.email,
                ip_address=ip_address,
                user_agent=user_agent,
                status="failure",
                error_message="Email already exists",
            )
            raise UserAlreadyExistsException(f"Email '{request.email}' already exists")

        # Get organization
        org_slug = request.organization_slug or self.DEFAULT_ORGANIZATION_SLUG
        organization = await self.org_repo.get_organization_by_slug(org_slug)
        if not organization:
            raise OrganizationNotFoundException(f"Organization '{org_slug}' not found")

        if not organization.is_active:
            raise OrganizationNotFoundException(f"Organization '{org_slug}' is not active")

        # Validate password strength
        is_valid, errors = validate_password_strength(request.password)
        if not is_valid:
            raise PasswordValidationException(
                "Password does not meet requirements", details={"errors": errors}
            )

        # Create user
        user = await self.user_repo.create_user(
            username=request.username,
            email=request.email,
            password=request.password,
            organization_id=organization.id,
            full_name=request.full_name,
        )

        # Assign default role
        default_role = await self.role_repo.get_default_role(organization.id)
        if default_role:
            user_role = UserRole(
                user_id=user.id,
                role_id=default_role.id,
                organization_id=organization.id,
            )
            self.db.add(user_role)

        await self.db.commit()
        await self.db.refresh(user)

        # Get user roles and permissions
        roles, permissions = await self.user_repo.get_user_roles_and_permissions(user.id)

        # Generate tokens
        access_token = create_access_token(
            user_id=user.id,
            username=user.username,
            email=user.email,
            roles=roles,
            permissions=permissions,
            organization_id=user.organization_id,
        )

        refresh_token = create_refresh_token(
            user_id=user.id,
            organization_id=user.organization_id,
        )

        # Log successful registration
        await self.audit_service.create_audit_log(
            user_id=user.id,
            organization_id=user.organization_id,
            action="register",
            resource_type="user",
            resource_id=str(user.id),
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
            new_values={"username": user.username, "email": user.email},
        )

        # Build user response
        user_response = UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            phone=user.phone,
            avatar_url=user.avatar_url,
            organization_id=user.organization_id,
            is_active=user.is_active,
            is_locked=user.is_locked,
            last_login_at=user.last_login_at,
            created_at=user.created_at,
            updated_at=user.updated_at,
            settings=user.settings,
            roles=roles,
            permissions=permissions,
            current_organization=None,
            organizations=[],
        )

        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=user_response,
        )
