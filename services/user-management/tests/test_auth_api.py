"""
Authentication API Unit Tests

Tests for authentication endpoints including:
- Login
- Logout
- Token refresh
- Password change
- Account locking
"""
import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import Mock, patch

from services.user_management.main import app
from services.user_management.models import User, Organization
from shared.auth.jwt_auth import create_access_token, create_refresh_token
from shared.db.base import Base


# Test database setup
TEST_DATABASE_URL = "sqlite:///./test_auth.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """Create test database session."""
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Create test client with database session."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    from services.user_management.main import get_db
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def test_organization(db_session):
    """Create test organization."""
    org = Organization(
        name="Test Organization",
        slug="test-org",
        settings={"is_test": True}
    )
    db_session.add(org)
    db_session.commit()
    db_session.refresh(org)
    return org


@pytest.fixture
def test_user(db_session, test_organization):
    """Create test user."""
    from services.user_management.services.user_service import hash_password

    user = User(
        username="testuser",
        email="test@example.com",
        full_name="Test User",
        hashed_password=hash_password("Test123!@#"),
        organization_id=test_organization.id,
        is_active=True,
        failed_login_attempts=0,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


class TestLoginEndpoint:
    """Tests for POST /api/auth/login endpoint."""

    def test_login_success(self, client, test_user, test_organization):
        """Test successful login with correct credentials."""
        response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "Test123!@#",
                "organization_id": test_organization.id
            }
        )

        assert response.status_code == 200
        data = response.json()

        assert "access_token" in data
        assert "refresh_token" in data
        assert "token_type" in data
        assert data["token_type"] == "bearer"
        assert "user" in data
        assert data["user"]["username"] == "testuser"
        assert data["user"]["email"] == "test@example.com"

    def test_login_wrong_password(self, client, test_user, test_organization):
        """Test login with incorrect password."""
        response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "WrongPassword123!",
                "organization_id": test_organization.id
            }
        )

        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        assert "Invalid credentials" in data["detail"]

    def test_login_nonexistent_user(self, client, test_organization):
        """Test login with non-existent username."""
        response = client.post(
            "/api/auth/login",
            json={
                "username": "nonexistent",
                "password": "Test123!@#",
                "organization_id": test_organization.id
            }
        )

        assert response.status_code == 401

    def test_login_inactive_user(self, client, test_user, test_organization, db_session):
        """Test login with deactivated user account."""
        test_user.is_active = False
        db_session.commit()

        response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "Test123!@#",
                "organization_id": test_organization.id
            }
        )

        assert response.status_code == 403
        data = response.json()
        assert "Account is inactive" in data["detail"]

    def test_login_account_locked(self, client, test_user, test_organization, db_session):
        """Test login with locked account."""
        test_user.is_locked = True
        test_user.locked_until = datetime.utcnow() + timedelta(minutes=30)
        db_session.commit()

        response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "Test123!@#",
                "organization_id": test_organization.id
            }
        )

        assert response.status_code == 403
        data = response.json()
        assert "Account is locked" in data["detail"]

    def test_login_multiple_failures_locks_account(self, client, test_user, test_organization):
        """Test that 5 failed login attempts lock the account."""
        # Make 5 failed login attempts
        for i in range(5):
            response = client.post(
                "/api/auth/login",
                json={
                    "username": "testuser",
                    "password": f"WrongPassword{i}",
                    "organization_id": test_organization.id
                }
            )
            assert response.status_code == 401

        # 6th attempt should be locked
        response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "Test123!@#",
                "organization_id": test_organization.id
            }
        )

        assert response.status_code == 403
        data = response.json()
        assert "Account is locked" in data["detail"]

    def test_login_resets_failed_attempts_on_success(self, client, test_user, test_organization, db_session):
        """Test that successful login resets failed attempt counter."""
        # Set some failed attempts
        test_user.failed_login_attempts = 3
        db_session.commit()

        # Successful login
        response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "Test123!@#",
                "organization_id": test_organization.id
            }
        )

        assert response.status_code == 200

        # Check that failed attempts were reset
        db_session.refresh(test_user)
        assert test_user.failed_login_attempts == 0

    def test_login_missing_fields(self, client):
        """Test login with missing required fields."""
        response = client.post(
            "/api/auth/login",
            json={"username": "testuser"}
        )

        assert response.status_code == 422  # Validation error

    def test_login_wrong_organization(self, client, test_user):
        """Test login with wrong organization ID."""
        response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "Test123!@#",
                "organization_id": 99999  # Non-existent org
            }
        )

        assert response.status_code == 401


class TestLogoutEndpoint:
    """Tests for POST /api/auth/logout endpoint."""

    def test_logout_success(self, client, test_user):
        """Test successful logout."""
        # First login
        login_response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "Test123!@#",
                "organization_id": test_user.organization_id
            }
        )
        access_token = login_response.json()["access_token"]

        # Then logout
        response = client.post(
            "/api/auth/logout",
            headers={"Authorization": f"Bearer {access_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Successfully logged out"

    def test_logout_without_token(self, client):
        """Test logout without authentication token."""
        response = client.post("/api/auth/logout")

        assert response.status_code == 401


class TestTokenRefreshEndpoint:
    """Tests for POST /api/auth/refresh endpoint."""

    def test_refresh_token_success(self, client, test_user):
        """Test successful token refresh."""
        # Login to get refresh token
        login_response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "Test123!@#",
                "organization_id": test_user.organization_id
            }
        )
        refresh_token = login_response.json()["refresh_token"]

        # Refresh token
        response = client.post(
            "/api/auth/refresh",
            json={"refresh_token": refresh_token}
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert "token_type" in data

    def test_refresh_with_invalid_token(self, client):
        """Test token refresh with invalid refresh token."""
        response = client.post(
            "/api/auth/refresh",
            json={"refresh_token": "invalid_token_xyz"}
        )

        assert response.status_code == 401

    def test_refresh_with_expired_token(self, client, test_user):
        """Test token refresh with expired token."""
        # Create expired refresh token
        expired_token = create_refresh_token(
            user_id=str(test_user.id),
            username=test_user.username,
            organization_id=test_user.organization_id,
            expires_delta=timedelta(seconds=-1)  # Already expired
        )

        response = client.post(
            "/api/auth/refresh",
            json={"refresh_token": expired_token}
        )

        assert response.status_code == 401


class TestChangePasswordEndpoint:
    """Tests for POST /api/auth/change-password endpoint."""

    def test_change_password_success(self, client, test_user):
        """Test successful password change."""
        # Login first
        login_response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "Test123!@#",
                "organization_id": test_user.organization_id
            }
        )
        access_token = login_response.json()["access_token"]

        # Change password
        response = client.post(
            "/api/auth/change-password",
            headers={"Authorization": f"Bearer {access_token}"},
            json={
                "current_password": "Test123!@#",
                "new_password": "NewPassword123!@#"
            }
        )

        assert response.status_code == 200

        # Verify can login with new password
        new_login = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "NewPassword123!@#",
                "organization_id": test_user.organization_id
            }
        )
        assert new_login.status_code == 200

    def test_change_password_wrong_current(self, client, test_user):
        """Test password change with wrong current password."""
        # Login first
        login_response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "Test123!@#",
                "organization_id": test_user.organization_id
            }
        )
        access_token = login_response.json()["access_token"]

        # Try to change with wrong current password
        response = client.post(
            "/api/auth/change-password",
            headers={"Authorization": f"Bearer {access_token}"},
            json={
                "current_password": "WrongPassword123!",
                "new_password": "NewPassword123!@#"
            }
        )

        assert response.status_code == 400

    def test_change_password_weak_new_password(self, client, test_user):
        """Test password change with weak new password."""
        # Login first
        login_response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "Test123!@#",
                "organization_id": test_user.organization_id
            }
        )
        access_token = login_response.json()["access_token"]

        # Try to change to weak password
        response = client.post(
            "/api/auth/change-password",
            headers={"Authorization": f"Bearer {access_token}"},
            json={
                "current_password": "Test123!@#",
                "new_password": "weak"  # Too weak
            }
        )

        assert response.status_code == 400

    def test_change_password_unauthorized(self, client):
        """Test password change without authentication."""
        response = client.post(
            "/api/auth/change-password",
            json={
                "current_password": "Test123!@#",
                "new_password": "NewPassword123!@#"
            }
        )

        assert response.status_code == 401


class TestAuthenticationMiddleware:
    """Tests for authentication middleware."""

    def test_protected_endpoint_requires_auth(self, client):
        """Test that protected endpoints require authentication."""
        response = client.get("/api/users/me")

        assert response.status_code == 401

    def test_protected_endpoint_with_valid_token(self, client, test_user):
        """Test protected endpoint access with valid token."""
        # Login
        login_response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "Test123!@#",
                "organization_id": test_user.organization_id
            }
        )
        access_token = login_response.json()["access_token"]

        # Access protected endpoint
        response = client.get(
            "/api/users/me",
            headers={"Authorization": f"Bearer {access_token}"}
        )

        assert response.status_code == 200

    def test_expired_token_rejected(self, client, test_user):
        """Test that expired tokens are rejected."""
        # Create expired token
        expired_token = create_access_token(
            user_id=str(test_user.id),
            username=test_user.username,
            organization_id=test_user.organization_id,
            expires_delta=timedelta(seconds=-1)
        )

        response = client.get(
            "/api/users/me",
            headers={"Authorization": f"Bearer {expired_token}"}
        )

        assert response.status_code == 401


@pytest.mark.asyncio
class TestAuthenticationMetrics:
    """Tests for authentication metrics tracking."""

    @patch('shared.monitoring.metrics.track_login_attempt')
    def test_login_success_tracked(self, mock_track, client, test_user):
        """Test that successful logins are tracked in metrics."""
        client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "Test123!@#",
                "organization_id": test_user.organization_id
            }
        )

        mock_track.assert_called_once_with(
            success=True,
            organization_id=test_user.organization_id
        )

    @patch('shared.monitoring.metrics.track_login_attempt')
    def test_login_failure_tracked(self, mock_track, client, test_user):
        """Test that failed logins are tracked in metrics."""
        client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "WrongPassword",
                "organization_id": test_user.organization_id
            }
        )

        mock_track.assert_called_once_with(
            success=False,
            organization_id=test_user.organization_id
        )

    @patch('shared.monitoring.metrics.track_account_lockout')
    def test_account_lockout_tracked(self, mock_track, client, test_user):
        """Test that account lockouts are tracked in metrics."""
        # Make 5 failed attempts to trigger lockout
        for i in range(5):
            client.post(
                "/api/auth/login",
                json={
                    "username": "testuser",
                    "password": f"Wrong{i}",
                    "organization_id": test_user.organization_id
                }
            )

        mock_track.assert_called_once_with(
            organization_id=test_user.organization_id
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
