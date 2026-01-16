"""
FastAPI authentication integration.

Provides ready-to-use authentication endpoints and middleware for FastAPI applications.
"""

import logging
from typing import Optional, Dict, Any, List, Callable
from datetime import datetime

from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr

from .jwt_auth import JWTAuth, JWTConfig, TokenData, TokenPair, User, get_current_user

logger = logging.getLogger(__name__)


# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


class LoginRequest(BaseModel):
    """Login request model."""

    username: str
    password: str


class RegisterRequest(BaseModel):
    """User registration request."""

    username: str
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class RefreshTokenRequest(BaseModel):
    """Refresh token request."""

    refresh_token: str


class PasswordChangeRequest(BaseModel):
    """Password change request."""

    old_password: str
    new_password: str


class UserResponse(BaseModel):
    """User response model."""

    user_id: str
    username: str
    email: str
    full_name: Optional[str] = None
    roles: List[str] = []
    permissions: List[str] = []
    disabled: bool = False


# Type alias for user storage/database functions
UserStore = Dict[str, User]  # username -> User mapping


class FastAPIAuthIntegration:
    """
    FastAPI authentication integration.

    Provides authentication endpoints and middleware for FastAPI applications.

    Example:
        ```python
        from fastapi import FastAPI
        from shared.auth import FastAPIAuthIntegration, JWTConfig

        app = FastAPI()

        # Initialize authentication
        config = JWTConfig(
            secret_key="your-secret-key-change-in-production",
            access_token_expire_minutes=30
        )
        auth_integration = FastAPIAuthIntegration(app, config)

        # Protected endpoint
        @app.get("/protected")
        def protected_route(current_user = Depends(auth_integration.get_current_user)):
            return {"user": current_user.username}

        # Admin-only endpoint
        @app.get("/admin")
        def admin_route(user = Depends(auth_integration.require_roles("admin"))):
            return {"message": "Admin access"}
        ```
    """

    def __init__(
        self,
        app: FastAPI,
        config: JWTConfig,
        user_store: Optional[UserStore] = None,
        enable_registration: bool = True,
        custom_user_validator: Optional[Callable[[str, str], Optional[User]]] = None
    ):
        """
        Initialize FastAPI authentication integration.

        Args:
            app: FastAPI application
            config: JWT configuration
            user_store: User storage (default: in-memory dict for demo)
            enable_registration: Enable user registration endpoint
            custom_user_validator: Custom function to validate and fetch user
        """
        self.app = app
        self.config = config
        self.jwt_auth = JWTAuth(config)
        self.user_store = user_store or self._create_demo_users()
        self.enable_registration = enable_registration
        self.custom_user_validator = custom_user_validator

        # Create authentication router
        self.router = APIRouter(prefix="/auth", tags=["Authentication"])
        self._add_endpoints()

        # Include router in app
        self.app.include_router(self.router)

        logger.info("FastAPI authentication integration initialized")

    def _create_demo_users(self) -> UserStore:
        """Create demo users for testing."""
        demo_users = {
            "admin": User(
                user_id="user-admin",
                username="admin",
                email="admin@example.com",
                full_name="Administrator",
                roles=["admin", "operator"],
                permissions=["read:*", "write:*", "delete:*"],
                hashed_password=self.jwt_auth.hash_password("admin123")
            ),
            "operator": User(
                user_id="user-operator",
                username="operator",
                email="operator@example.com",
                full_name="Operator User",
                roles=["operator"],
                permissions=["read:*", "write:data", "write:reports"],
                hashed_password=self.jwt_auth.hash_password("operator123")
            ),
            "viewer": User(
                user_id="user-viewer",
                username="viewer",
                email="viewer@example.com",
                full_name="Viewer User",
                roles=["viewer"],
                permissions=["read:*"],
                hashed_password=self.jwt_auth.hash_password("viewer123")
            )
        }

        logger.warning("Using demo user store. Replace with real database in production!")
        return demo_users

    def _add_endpoints(self):
        """Add authentication endpoints to router."""

        @self.router.post("/token", response_model=TokenPair)
        async def login(form_data: OAuth2PasswordRequestForm = Depends()):
            """
            OAuth2 compatible token endpoint.

            Authenticate user with username and password, return JWT tokens.

            Request (form data):
            - username: User's username
            - password: User's password

            Response:
            - access_token: JWT access token
            - refresh_token: JWT refresh token
            - token_type: "bearer"
            - expires_in: Token expiration in seconds
            """
            # Validate user
            user = self._validate_user(form_data.username, form_data.password)

            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Incorrect username or password",
                    headers={"WWW-Authenticate": "Bearer"},
                )

            if user.disabled:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="User account is disabled"
                )

            # Create token pair
            token_pair = self.jwt_auth.create_token_pair(
                user_id=user.user_id,
                username=user.username,
                roles=user.roles,
                permissions=user.permissions
            )

            logger.info(f"User logged in: {user.username}")
            return token_pair

        @self.router.post("/login", response_model=TokenPair)
        async def login_json(request: LoginRequest):
            """
            Login with JSON request body (alternative to OAuth2 form).

            Request body:
            ```json
            {
                "username": "admin",
                "password": "admin123"
            }
            ```

            Response: Same as /token endpoint
            """
            user = self._validate_user(request.username, request.password)

            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Incorrect username or password"
                )

            if user.disabled:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="User account is disabled"
                )

            token_pair = self.jwt_auth.create_token_pair(
                user_id=user.user_id,
                username=user.username,
                roles=user.roles,
                permissions=user.permissions
            )

            logger.info(f"User logged in: {user.username}")
            return token_pair

        @self.router.post("/refresh", response_model=TokenPair)
        async def refresh_token(request: RefreshTokenRequest):
            """
            Refresh access token using refresh token.

            Request body:
            ```json
            {
                "refresh_token": "eyJ..."
            }
            ```

            Response: New token pair
            """
            try:
                token_pair = self.jwt_auth.refresh_access_token(request.refresh_token)
                logger.info("Token refreshed successfully")
                return token_pair
            except HTTPException as e:
                raise e
            except Exception as e:
                logger.error(f"Token refresh failed: {e}")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid refresh token"
                )

        @self.router.get("/me", response_model=UserResponse)
        async def get_current_user_info(current_user: TokenData = Depends(get_current_user)):
            """
            Get current authenticated user information.

            Requires: Valid JWT token in Authorization header

            Response:
            ```json
            {
                "user_id": "user-123",
                "username": "admin",
                "email": "admin@example.com",
                "roles": ["admin"],
                "permissions": ["read:*", "write:*"]
            }
            ```
            """
            # Fetch full user data
            user = self.user_store.get(current_user.username)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )

            return UserResponse(
                user_id=user.user_id,
                username=user.username,
                email=user.email,
                full_name=user.full_name,
                roles=user.roles,
                permissions=user.permissions,
                disabled=user.disabled
            )

        if self.enable_registration:
            @self.router.post("/register", response_model=UserResponse)
            async def register_user(request: RegisterRequest):
                """
                Register new user.

                Request body:
                ```json
                {
                    "username": "newuser",
                    "email": "newuser@example.com",
                    "password": "securepassword",
                    "full_name": "New User"
                }
                ```

                Response: Created user information (without password)
                """
                # Check if user already exists
                if request.username in self.user_store:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Username already registered"
                    )

                # Create new user
                new_user = User(
                    user_id=f"user-{request.username}",
                    username=request.username,
                    email=request.email,
                    full_name=request.full_name,
                    roles=["viewer"],  # Default role
                    permissions=["read:*"],  # Default permissions
                    hashed_password=self.jwt_auth.hash_password(request.password)
                )

                # Save user
                self.user_store[request.username] = new_user

                logger.info(f"New user registered: {request.username}")

                return UserResponse(
                    user_id=new_user.user_id,
                    username=new_user.username,
                    email=new_user.email,
                    full_name=new_user.full_name,
                    roles=new_user.roles,
                    permissions=new_user.permissions
                )

        @self.router.post("/change-password")
        async def change_password(
            request: PasswordChangeRequest,
            current_user: TokenData = Depends(get_current_user)
        ):
            """
            Change user password.

            Requires: Valid JWT token

            Request body:
            ```json
            {
                "old_password": "oldpass",
                "new_password": "newpass"
            }
            ```
            """
            user = self.user_store.get(current_user.username)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )

            # Verify old password
            if not self.jwt_auth.verify_password(request.old_password, user.hashed_password):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Incorrect password"
                )

            # Update password
            user.hashed_password = self.jwt_auth.hash_password(request.new_password)

            logger.info(f"Password changed for user: {current_user.username}")

            return {"message": "Password updated successfully"}

        @self.router.post("/logout")
        async def logout(current_user: TokenData = Depends(get_current_user)):
            """
            Logout user.

            Note: JWTs are stateless, so logout is client-side (discard token).
            This endpoint is provided for logging purposes.

            Requires: Valid JWT token
            """
            logger.info(f"User logged out: {current_user.username}")
            return {"message": "Logged out successfully"}

    def _validate_user(self, username: str, password: str) -> Optional[User]:
        """
        Validate user credentials.

        Args:
            username: Username
            password: Password

        Returns:
            User object if valid, None otherwise
        """
        # Use custom validator if provided
        if self.custom_user_validator:
            return self.custom_user_validator(username, password)

        # Default validation using user store
        user = self.user_store.get(username)
        if not user:
            return None

        if not self.jwt_auth.verify_password(password, user.hashed_password):
            return None

        return user

    # Convenience methods

    def get_current_user(self):
        """Get FastAPI dependency for current user."""
        return get_current_user

    def require_roles(self, *roles: str):
        """Get FastAPI dependency for role requirement."""
        from .jwt_auth import require_roles
        return require_roles(*roles)

    def require_permissions(self, *permissions: str):
        """Get FastAPI dependency for permission requirement."""
        from .jwt_auth import require_permissions
        return require_permissions(*permissions)


# Convenience function

def setup_authentication(
    app: FastAPI,
    secret_key: str,
    access_token_expire_minutes: int = 30,
    refresh_token_expire_days: int = 7,
    enable_registration: bool = True
) -> FastAPIAuthIntegration:
    """
    Quick setup authentication for FastAPI app.

    Args:
        app: FastAPI application
        secret_key: Secret key for JWT signing
        access_token_expire_minutes: Access token expiration time
        refresh_token_expire_days: Refresh token expiration time
        enable_registration: Enable user registration

    Returns:
        FastAPIAuthIntegration instance

    Example:
        ```python
        from fastapi import FastAPI
        from shared.auth import setup_authentication

        app = FastAPI()
        auth = setup_authentication(
            app,
            secret_key="your-secret-key",
            access_token_expire_minutes=30
        )

        @app.get("/protected")
        def protected_route(user = Depends(auth.get_current_user())):
            return {"user": user.username}
        ```
    """
    config = JWTConfig(
        secret_key=secret_key,
        access_token_expire_minutes=access_token_expire_minutes,
        refresh_token_expire_days=refresh_token_expire_days
    )

    return FastAPIAuthIntegration(
        app,
        config,
        enable_registration=enable_registration
    )
