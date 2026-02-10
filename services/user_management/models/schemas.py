"""
Pydantic schemas for request/response validation.
"""

from datetime import datetime
from typing import Any, Generic, List, Optional, TypeVar
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


# Generic type for paginated responses
T = TypeVar("T")


# ==========================================
# Error Response Schema
# ==========================================


class ErrorResponse(BaseModel):
    """Standard error response schema."""

    error_code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str
    timestamp: datetime


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response."""

    items: List[T]
    total: int
    page: int
    size: int
    total_pages: int


# ==========================================
# Auth Schemas
# ==========================================


class LoginRequest(BaseModel):
    """Login request."""

    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=8)
    organization_slug: Optional[str] = Field(None, max_length=100)


class TokenResponse(BaseModel):
    """Token response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshTokenRequest(BaseModel):
    """Refresh token request."""

    refresh_token: str


class ChangePasswordRequest(BaseModel):
    """Change password request."""

    old_password: str = Field(..., min_length=8)
    new_password: str = Field(..., min_length=8)

    @field_validator("new_password")
    @classmethod
    def validate_password_complexity(cls, v: str) -> str:
        """Validate password complexity."""
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in v):
            raise ValueError("Password must contain at least one special character")
        return v


class RegisterRequest(BaseModel):
    """User registration request."""

    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = Field(None, max_length=255)
    organization_slug: Optional[str] = Field(
        None,
        max_length=100,
        description="Organization slug to join. If not provided, user will be added to default organization.",
    )

    @field_validator("password")
    @classmethod
    def validate_password_complexity(cls, v: str) -> str:
        """Validate password complexity."""
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in v):
            raise ValueError("Password must contain at least one special character")
        return v

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        """Validate username format."""
        import re

        if not re.match(r"^[a-zA-Z0-9_-]+$", v):
            raise ValueError("Username can only contain letters, numbers, underscores, and hyphens")
        return v


# ==========================================
# Organization Schemas
# ==========================================


class OrganizationBase(BaseModel):
    """Organization base schema."""

    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    logo_url: Optional[str] = None
    settings: dict[str, Any] = Field(default_factory=dict)


class OrganizationCreate(OrganizationBase):
    """Organization creation schema."""

    pass


class OrganizationUpdate(BaseModel):
    """Organization update schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    logo_url: Optional[str] = None
    settings: Optional[dict[str, Any]] = None
    is_active: Optional[bool] = None


class OrganizationResponse(OrganizationBase):
    """Organization response schema."""

    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    user_count: Optional[int] = None

    model_config = {"from_attributes": True}


class OrganizationListResponse(PaginatedResponse[OrganizationResponse]):
    """Organization list response."""

    pass


# ==========================================
# Role Schemas
# ==========================================


class RoleBase(BaseModel):
    """Role base schema."""

    name: str = Field(..., min_length=1, max_length=100)
    slug: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    permissions: dict[str, Any] = Field(default_factory=dict)


class RoleCreate(RoleBase):
    """Role creation schema."""

    organization_id: int


class RoleUpdate(BaseModel):
    """Role update schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    permissions: Optional[dict[str, Any]] = None


class RoleResponse(RoleBase):
    """Role response schema."""

    id: int
    organization_id: int
    is_system: bool
    is_default: bool
    created_at: datetime
    updated_at: datetime
    user_count: Optional[int] = None

    model_config = {"from_attributes": True}


class RoleListResponse(PaginatedResponse[RoleResponse]):
    """Role list response."""

    pass


# ==========================================
# Permission Schemas
# ==========================================


class PermissionBase(BaseModel):
    """Permission base schema."""

    resource: str = Field(..., min_length=1, max_length=100)
    action: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class PermissionCreate(PermissionBase):
    """Permission creation schema."""

    pass


class PermissionResponse(PermissionBase):
    """Permission response schema."""

    id: int
    is_system: bool

    model_config = {"from_attributes": True}


class PermissionListResponse(BaseModel):
    """Permission list response."""

    items: List[PermissionResponse]


# ==========================================
# User Schemas
# ==========================================


class UserBase(BaseModel):
    """User base schema."""

    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    full_name: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=50)
    avatar_url: Optional[str] = None
    settings: dict[str, Any] = Field(default_factory=dict)


class UserCreate(UserBase):
    """User creation schema."""

    password: str = Field(..., min_length=8)
    organization_id: int
    role_ids: List[int] = Field(default_factory=list)

    @field_validator("password")
    @classmethod
    def validate_password_complexity(cls, v: str) -> str:
        """Validate password complexity."""
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in v):
            raise ValueError("Password must contain at least one special character")
        return v


class UserUpdate(BaseModel):
    """User update schema."""

    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=50)
    avatar_url: Optional[str] = None
    settings: Optional[dict[str, Any]] = None
    role_ids: Optional[List[int]] = None


class UserResponse(UserBase):
    """User response schema."""

    id: UUID
    organization_id: int
    is_active: bool
    is_locked: bool
    last_login_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    roles: List[str] = Field(default_factory=list)
    permissions: List[str] = Field(default_factory=list)
    current_organization: Optional[OrganizationResponse] = None
    organizations: List[OrganizationResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class UserListResponse(PaginatedResponse[UserResponse]):
    """User list response."""

    pass


class LoginResponse(BaseModel):
    """Login response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


# ==========================================
# Audit Log Schemas
# ==========================================


class AuditLogResponse(BaseModel):
    """Audit log response schema."""

    id: int
    user_id: Optional[UUID] = None
    user_name: Optional[str] = None
    organization_id: Optional[int] = None
    organization_name: Optional[str] = None
    action: str
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    old_values: Optional[dict[str, Any]] = None
    new_values: Optional[dict[str, Any]] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    status: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditLogListResponse(PaginatedResponse[AuditLogResponse]):
    """Audit log list response."""

    pass


# ==========================================
# User Profile Schemas
# ==========================================


class UserProfileResponse(BaseModel):
    """User profile response schema for /users/me/profile endpoint."""

    id: UUID
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    settings: dict[str, Any] = Field(default_factory=dict)
    organization_id: int
    organization_name: Optional[str] = None
    is_active: bool
    is_locked: bool
    last_login_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    roles: List[RoleResponse] = Field(default_factory=list)
    permissions: List[str] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class UserProfileUpdate(BaseModel):
    """User profile update schema for /users/me/profile endpoint."""

    full_name: Optional[str] = Field(None, max_length=100, description="显示名称不能超过 100 字符")
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    settings: Optional[dict[str, Any]] = None

    @field_validator("full_name")
    @classmethod
    def validate_full_name_length(cls, v: Optional[str]) -> Optional[str]:
        """Validate full_name length."""
        if v is not None and len(v) > 100:
            raise ValueError("显示名称不能超过 100 字符")
        return v


class AvatarUploadResponse(BaseModel):
    """Avatar upload response schema."""

    avatar_url: str
    message: str = "Avatar uploaded successfully"
