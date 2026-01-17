"""
Integration tests for user management system.

Tests complete API workflows including:
- Authentication flows (login, logout, refresh token)
- User CRUD operations
- Role and permission management
- Organization management
- Audit logging
"""
import pytest
from httpx import AsyncClient, ASGITransport
from typing import Dict, Any

from main import app
from tests.conftest import TEST_DATABASE_URL


class TestAuthenticationFlow:
    """Test authentication workflows."""

    @pytest.mark.asyncio
    async def test_login_success(self, db_session, test_user):
        """Test successful login."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={
                    "username": "testuser",
                    "password": "TestPassword123!",
                }
            )
            assert response.status_code == 200
            data = response.json()
            assert "access_token" in data
            assert "refresh_token" in data
            assert data["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, db_session, test_user):
        """Test login with invalid credentials."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={
                    "username": "testuser",
                    "password": "WrongPassword123!",
                }
            )
            assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_refresh_token(self, db_session, test_user):
        """Test token refresh flow."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # First login
            login_response = await client.post(
                "/api/v1/auth/login",
                json={
                    "username": "testuser",
                    "password": "TestPassword123!",
                }
            )
            assert login_response.status_code == 200
            refresh_token = login_response.json()["refresh_token"]

            # Refresh token
            refresh_response = await client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": refresh_token}
            )
            assert refresh_response.status_code == 200
            new_tokens = refresh_response.json()
            assert "access_token" in new_tokens
            assert "refresh_token" in new_tokens

    @pytest.mark.asyncio
    async def test_logout(self, db_session, test_user):
        """Test logout flow."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Login first
            login_response = await client.post(
                "/api/v1/auth/login",
                json={
                    "username": "testuser",
                    "password": "TestPassword123!",
                }
            )
            access_token = login_response.json()["access_token"]

            # Logout
            logout_response = await client.post(
                "/api/v1/auth/logout",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            assert logout_response.status_code == 200

    @pytest.mark.asyncio
    async def test_account_lockout(self, db_session, test_user):
        """Test account lockout after failed login attempts."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Attempt failed logins
            for _ in range(5):
                await client.post(
                    "/api/v1/auth/login",
                    json={
                        "username": "testuser",
                        "password": "WrongPassword",
                    }
                )

            # Account should be locked now
            response = await client.post(
                "/api/v1/auth/login",
                json={
                    "username": "testuser",
                    "password": "TestPassword123!",
                }
            )
            assert response.status_code == 403
            assert "locked" in response.json()["detail"].lower()


class TestUserCRUD:
    """Test user CRUD operations."""

    async def get_auth_headers(self, client: AsyncClient) -> Dict[str, str]:
        """Helper to get authentication headers."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "TestPassword123!",
            }
        )
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    @pytest.mark.asyncio
    async def test_create_user(self, db_session, test_user, test_organization):
        """Test user creation."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await self.get_auth_headers(client)

            response = await client.post(
                "/api/v1/users",
                headers=headers,
                json={
                    "username": "newuser",
                    "email": "newuser@example.com",
                    "password": "NewPassword123!",
                    "full_name": "New User",
                    "organization_id": str(test_organization.id),
                }
            )
            assert response.status_code == 201
            data = response.json()
            assert data["username"] == "newuser"
            assert data["email"] == "newuser@example.com"

    @pytest.mark.asyncio
    async def test_get_user_list(self, db_session, test_user):
        """Test getting user list."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await self.get_auth_headers(client)

            response = await client.get(
                "/api/v1/users",
                headers=headers,
            )
            assert response.status_code == 200
            data = response.json()
            assert "items" in data
            assert "total" in data
            assert data["total"] >= 1

    @pytest.mark.asyncio
    async def test_get_user_detail(self, db_session, test_user):
        """Test getting user details."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await self.get_auth_headers(client)

            response = await client.get(
                f"/api/v1/users/{test_user.id}",
                headers=headers,
            )
            assert response.status_code == 200
            data = response.json()
            assert data["username"] == "testuser"
            assert data["email"] == "testuser@example.com"

    @pytest.mark.asyncio
    async def test_update_user(self, db_session, test_user):
        """Test updating user."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await self.get_auth_headers(client)

            response = await client.put(
                f"/api/v1/users/{test_user.id}",
                headers=headers,
                json={
                    "full_name": "Updated User Name",
                    "email": "updated@example.com",
                }
            )
            assert response.status_code == 200
            data = response.json()
            assert data["full_name"] == "Updated User Name"
            assert data["email"] == "updated@example.com"

    @pytest.mark.asyncio
    async def test_delete_user(self, db_session, test_user, test_organization):
        """Test deleting user."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await self.get_auth_headers(client)

            # Create a user to delete
            create_response = await client.post(
                "/api/v1/users",
                headers=headers,
                json={
                    "username": "deleteuser",
                    "email": "deleteuser@example.com",
                    "password": "DeletePassword123!",
                    "full_name": "Delete User",
                    "organization_id": str(test_organization.id),
                }
            )
            user_id = create_response.json()["id"]

            # Delete the user
            delete_response = await client.delete(
                f"/api/v1/users/{user_id}",
                headers=headers,
            )
            assert delete_response.status_code == 204

            # Verify user is deleted
            get_response = await client.get(
                f"/api/v1/users/{user_id}",
                headers=headers,
            )
            assert get_response.status_code == 404


class TestRoleManagement:
    """Test role and permission management."""

    async def get_auth_headers(self, client: AsyncClient) -> Dict[str, str]:
        """Helper to get authentication headers."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "TestPassword123!",
            }
        )
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    @pytest.mark.asyncio
    async def test_create_role(self, db_session, test_user, test_organization):
        """Test role creation."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await self.get_auth_headers(client)

            response = await client.post(
                "/api/v1/roles",
                headers=headers,
                json={
                    "name": "New Role",
                    "slug": "new-role",
                    "description": "A new test role",
                    "organization_id": str(test_organization.id),
                }
            )
            assert response.status_code == 201
            data = response.json()
            assert data["name"] == "New Role"
            assert data["slug"] == "new-role"

    @pytest.mark.asyncio
    async def test_assign_role_to_user(self, db_session, test_user, test_role):
        """Test assigning role to user."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await self.get_auth_headers(client)

            response = await client.post(
                f"/api/v1/users/{test_user.id}/roles/{test_role.id}",
                headers=headers,
            )
            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_user_permissions(self, db_session, test_user, test_role, test_permission):
        """Test getting user permissions."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await self.get_auth_headers(client)

            # Assign role to user
            await client.post(
                f"/api/v1/users/{test_user.id}/roles/{test_role.id}",
                headers=headers,
            )

            # Assign permission to role
            await client.post(
                f"/api/v1/roles/{test_role.id}/permissions/{test_permission.id}",
                headers=headers,
            )

            # Get user permissions
            response = await client.get(
                f"/api/v1/users/{test_user.id}/permissions",
                headers=headers,
            )
            assert response.status_code == 200
            permissions = response.json()
            assert len(permissions) > 0


class TestOrganizationManagement:
    """Test organization management."""

    async def get_auth_headers(self, client: AsyncClient) -> Dict[str, str]:
        """Helper to get authentication headers."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "TestPassword123!",
            }
        )
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    @pytest.mark.asyncio
    async def test_create_organization(self, db_session, test_user):
        """Test organization creation."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await self.get_auth_headers(client)

            response = await client.post(
                "/api/v1/organizations",
                headers=headers,
                json={
                    "name": "New Organization",
                    "slug": "new-org",
                    "description": "A new test organization",
                }
            )
            assert response.status_code == 201
            data = response.json()
            assert data["name"] == "New Organization"
            assert data["slug"] == "new-org"

    @pytest.mark.asyncio
    async def test_get_organization_list(self, db_session, test_user):
        """Test getting organization list."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await self.get_auth_headers(client)

            response = await client.get(
                "/api/v1/organizations",
                headers=headers,
            )
            assert response.status_code == 200
            data = response.json()
            assert "items" in data
            assert "total" in data

    @pytest.mark.asyncio
    async def test_update_organization(self, db_session, test_user, test_organization):
        """Test updating organization."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await self.get_auth_headers(client)

            response = await client.put(
                f"/api/v1/organizations/{test_organization.id}",
                headers=headers,
                json={
                    "name": "Updated Organization",
                    "description": "Updated description",
                }
            )
            assert response.status_code == 200
            data = response.json()
            assert data["name"] == "Updated Organization"


class TestAuditLogging:
    """Test audit logging functionality."""

    async def get_auth_headers(self, client: AsyncClient) -> Dict[str, str]:
        """Helper to get authentication headers."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "TestPassword123!",
            }
        )
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    @pytest.mark.asyncio
    async def test_audit_log_creation(self, db_session, test_user):
        """Test that actions create audit logs."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await self.get_auth_headers(client)

            # Perform an action
            await client.get(
                f"/api/v1/users/{test_user.id}",
                headers=headers,
            )

            # Check audit logs
            response = await client.get(
                "/api/v1/audit-logs",
                headers=headers,
            )
            assert response.status_code == 200
            logs = response.json()
            assert "items" in logs
            # Should have login log and get user log
            assert logs["total"] >= 2

    @pytest.mark.asyncio
    async def test_audit_log_filtering(self, db_session, test_user):
        """Test filtering audit logs."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await self.get_auth_headers(client)

            # Get audit logs for specific user
            response = await client.get(
                f"/api/v1/audit-logs?user_id={test_user.id}",
                headers=headers,
            )
            assert response.status_code == 200
            logs = response.json()
            assert all(log["user_id"] == str(test_user.id) for log in logs["items"])


class TestMultiTenantIsolation:
    """Test multi-tenant data isolation."""

    @pytest.mark.asyncio
    async def test_organization_data_isolation(self, db_session):
        """Test that users from different organizations cannot access each other's data."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            from models.database import Organization, User
            from utils.password import hash_password

            # Create two organizations
            org1 = Organization(name="Org 1", slug="org-1", is_active=True)
            org2 = Organization(name="Org 2", slug="org-2", is_active=True)
            db_session.add_all([org1, org2])
            await db_session.flush()

            # Create users in different orgs
            user1 = User(
                username="user1",
                email="user1@org1.com",
                password_hash=hash_password("Password123!"),
                organization_id=org1.id,
                is_active=True,
            )
            user2 = User(
                username="user2",
                email="user2@org2.com",
                password_hash=hash_password("Password123!"),
                organization_id=org2.id,
                is_active=True,
            )
            db_session.add_all([user1, user2])
            await db_session.commit()

            # Login as user1
            login_response = await client.post(
                "/api/v1/auth/login",
                json={"username": "user1", "password": "Password123!"}
            )
            token = login_response.json()["access_token"]

            # Try to access user2's data
            response = await client.get(
                f"/api/v1/users/{user2.id}",
                headers={"Authorization": f"Bearer {token}"}
            )
            # Should be forbidden or not found
            assert response.status_code in [403, 404]


class TestRateLimiting:
    """Test rate limiting functionality."""

    @pytest.mark.asyncio
    async def test_login_rate_limiting(self, db_session, test_user):
        """Test rate limiting on login endpoint."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Attempt multiple logins rapidly
            responses = []
            for _ in range(10):
                response = await client.post(
                    "/api/v1/auth/login",
                    json={
                        "username": "testuser",
                        "password": "WrongPassword",
                    }
                )
                responses.append(response.status_code)

            # Should have at least one rate-limited response
            assert 429 in responses


class TestPasswordPolicy:
    """Test password policy enforcement."""

    @pytest.mark.asyncio
    async def test_weak_password_rejected(self, db_session, test_user, test_organization):
        """Test that weak passwords are rejected."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Login first
            login_response = await client.post(
                "/api/v1/auth/login",
                json={"username": "testuser", "password": "TestPassword123!"}
            )
            token = login_response.json()["access_token"]

            # Try to create user with weak password
            response = await client.post(
                "/api/v1/users",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "username": "weakuser",
                    "email": "weak@example.com",
                    "password": "weak",  # Too weak
                    "full_name": "Weak User",
                    "organization_id": str(test_organization.id),
                }
            )
            assert response.status_code == 400
            assert "password" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_password_change(self, db_session, test_user):
        """Test password change functionality."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Login first
            login_response = await client.post(
                "/api/v1/auth/login",
                json={"username": "testuser", "password": "TestPassword123!"}
            )
            token = login_response.json()["access_token"]

            # Change password
            response = await client.post(
                f"/api/v1/users/{test_user.id}/change-password",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "old_password": "TestPassword123!",
                    "new_password": "NewPassword456!",
                }
            )
            assert response.status_code == 200

            # Try to login with new password
            new_login_response = await client.post(
                "/api/v1/auth/login",
                json={"username": "testuser", "password": "NewPassword456!"}
            )
            assert new_login_response.status_code == 200
