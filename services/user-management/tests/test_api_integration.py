"""
Comprehensive API integration tests.

Tests complete user workflows including authentication, authorization,
and CRUD operations across all services.
"""
import pytest
from uuid import uuid4
from httpx import AsyncClient

from main import app
from utils.jwt import create_access_token


@pytest.fixture
async def auth_headers(test_user, test_organization):
    """Create authentication headers with valid token."""
    token = create_access_token(
        data={
            "sub": str(test_user.id),
            "username": test_user.username,
            "email": test_user.email,
            "roles": ["admin"],
            "permissions": ["*:*"],  # Admin with all permissions
            "organization_id": test_organization.id,
        }
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def limited_auth_headers(test_user, test_organization):
    """Create authentication headers with limited permissions."""
    token = create_access_token(
        data={
            "sub": str(test_user.id),
            "username": test_user.username,
            "email": test_user.email,
            "roles": ["viewer"],
            "permissions": ["users:read", "roles:read"],
            "organization_id": test_organization.id,
        }
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def async_client():
    """Create async HTTP client."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


# ==========================================
# Complete User Management Workflow Tests
# ==========================================


@pytest.mark.asyncio
async def test_complete_user_lifecycle(async_client, auth_headers, test_organization, db_session):
    """Test complete user lifecycle: create, read, update, activate/deactivate, delete."""
    # 1. Create user
    create_data = {
        "username": "newuser",
        "email": "newuser@example.com",
        "password": "SecurePass123!",
        "full_name": "New User",
        "organization_id": test_organization.id,
    }

    response = await async_client.post("/api/users", json=create_data, headers=auth_headers)
    assert response.status_code == 201
    user_data = response.json()
    user_id = user_data["id"]

    # 2. Read user
    response = await async_client.get(f"/api/users/{user_id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["username"] == "newuser"

    # 3. Update user
    update_data = {"full_name": "Updated User Name"}
    response = await async_client.put(
        f"/api/users/{user_id}",
        json=update_data,
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated User Name"

    # 4. Deactivate user
    response = await async_client.post(
        f"/api/users/{user_id}/deactivate",
        headers=auth_headers,
    )
    assert response.status_code == 200

    # 5. Activate user
    response = await async_client.post(
        f"/api/users/{user_id}/activate",
        headers=auth_headers,
    )
    assert response.status_code == 200

    # 6. Delete user
    response = await async_client.delete(f"/api/users/{user_id}", headers=auth_headers)
    assert response.status_code == 200

    # 7. Verify deletion
    response = await async_client.get(f"/api/users/{user_id}", headers=auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_organization_management_workflow(async_client, auth_headers):
    """Test organization creation, update, and management."""
    # 1. Create organization
    org_data = {
        "name": "Integration Test Org",
        "slug": "integration-test-org",
        "description": "Testing organization management",
        "settings": {"theme": "dark"},
    }

    response = await async_client.post("/api/organizations", json=org_data, headers=auth_headers)
    assert response.status_code == 201
    org = response.json()
    org_id = org["id"]

    # 2. Get organization
    response = await async_client.get(f"/api/organizations/{org_id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["slug"] == "integration-test-org"

    # 3. Update organization
    update_data = {
        "description": "Updated description",
        "settings": {"theme": "light", "language": "en"},
    }
    response = await async_client.put(
        f"/api/organizations/{org_id}",
        json=update_data,
        headers=auth_headers,
    )
    assert response.status_code == 200
    updated_org = response.json()
    assert updated_org["description"] == "Updated description"
    assert updated_org["settings"]["theme"] == "light"

    # 4. List organizations
    response = await async_client.get("/api/organizations", headers=auth_headers)
    assert response.status_code == 200
    assert len(response.json()["items"]) >= 1

    # 5. Delete organization
    response = await async_client.delete(f"/api/organizations/{org_id}", headers=auth_headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_role_and_permission_workflow(async_client, auth_headers, test_organization):
    """Test role creation, permission assignment, and user role assignment."""
    # 1. Create role
    role_data = {
        "name": "Editor",
        "slug": "editor-integration",
        "description": "Editor role for testing",
        "organization_id": test_organization.id,
        "permissions": ["users:read", "users:write"],
    }

    response = await async_client.post("/api/roles", json=role_data, headers=auth_headers)
    assert response.status_code == 201
    role = response.json()
    role_id = role["id"]

    # 2. Get role
    response = await async_client.get(f"/api/roles/{role_id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["slug"] == "editor-integration"

    # 3. Update role permissions
    update_data = {
        "permissions": ["users:read", "users:write", "roles:read"]
    }
    response = await async_client.put(
        f"/api/roles/{role_id}",
        json=update_data,
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert len(response.json()["permissions"]) == 3

    # 4. Create user and assign role
    user_data = {
        "username": "roleuser",
        "email": "roleuser@example.com",
        "password": "SecurePass123!",
        "organization_id": test_organization.id,
    }
    response = await async_client.post("/api/users", json=user_data, headers=auth_headers)
    assert response.status_code == 201
    user_id = response.json()["id"]

    # 5. Assign role to user
    response = await async_client.post(
        f"/api/users/{user_id}/roles/{role_id}",
        headers=auth_headers,
    )
    assert response.status_code == 200

    # 6. Verify user has role
    response = await async_client.get(f"/api/users/{user_id}", headers=auth_headers)
    assert response.status_code == 200
    user = response.json()
    assert any(r["id"] == role_id for r in user.get("roles", []))

    # 7. Remove role from user
    response = await async_client.delete(
        f"/api/users/{user_id}/roles/{role_id}",
        headers=auth_headers,
    )
    assert response.status_code == 200

    # 8. Delete role
    response = await async_client.delete(f"/api/roles/{role_id}", headers=auth_headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_authentication_flow(async_client, test_user):
    """Test complete authentication flow: login, token refresh, logout."""
    # 1. Login
    login_data = {
        "username": test_user.username,
        "password": "TestPassword123!",
    }

    response = await async_client.post("/api/auth/login", json=login_data)
    assert response.status_code == 200
    tokens = response.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens
    access_token = tokens["access_token"]
    refresh_token = tokens["refresh_token"]

    # 2. Use access token to access protected endpoint
    headers = {"Authorization": f"Bearer {access_token}"}
    response = await async_client.get("/api/users/me", headers=headers)
    assert response.status_code == 200

    # 3. Refresh tokens
    response = await async_client.post(
        "/api/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 200
    new_tokens = response.json()
    assert "access_token" in new_tokens

    # 4. Logout
    response = await async_client.post("/api/auth/logout", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_permission_based_access_control(
    async_client,
    limited_auth_headers,
    test_organization,
):
    """Test that users with limited permissions cannot perform unauthorized actions."""
    # User with only read permissions should not be able to create
    user_data = {
        "username": "unauthorized",
        "email": "unauthorized@example.com",
        "password": "SecurePass123!",
        "organization_id": test_organization.id,
    }

    response = await async_client.post(
        "/api/users",
        json=user_data,
        headers=limited_auth_headers,
    )
    assert response.status_code == 403  # Forbidden


@pytest.mark.asyncio
async def test_organization_isolation(async_client, auth_headers, test_organization, db_session):
    """Test that organizations are properly isolated."""
    # Create two organizations
    org1_data = {
        "name": "Org 1",
        "slug": "org-1-isolation",
    }
    response = await async_client.post("/api/organizations", json=org1_data, headers=auth_headers)
    org1_id = response.json()["id"]

    org2_data = {
        "name": "Org 2",
        "slug": "org-2-isolation",
    }
    response = await async_client.post("/api/organizations", json=org2_data, headers=auth_headers)
    org2_id = response.json()["id"]

    # Create user in org1
    user1_data = {
        "username": "org1user",
        "email": "org1@example.com",
        "password": "SecurePass123!",
        "organization_id": org1_id,
    }
    response = await async_client.post("/api/users", json=user1_data, headers=auth_headers)
    assert response.status_code == 201

    # Create user in org2
    user2_data = {
        "username": "org2user",
        "email": "org2@example.com",
        "password": "SecurePass123!",
        "organization_id": org2_id,
    }
    response = await async_client.post("/api/users", json=user2_data, headers=auth_headers)
    assert response.status_code == 201

    # Get users for org1 - should only see org1 users
    response = await async_client.get(
        f"/api/users?organization_id={org1_id}",
        headers=auth_headers,
    )
    assert response.status_code == 200
    users = response.json()["items"]
    assert all(u["organization_id"] == org1_id for u in users)


@pytest.mark.asyncio
async def test_pagination_and_filtering(async_client, auth_headers, test_organization):
    """Test pagination and filtering on list endpoints."""
    # Create multiple users
    for i in range(15):
        user_data = {
            "username": f"paginationuser{i}",
            "email": f"pagination{i}@example.com",
            "password": "SecurePass123!",
            "organization_id": test_organization.id,
        }
        await async_client.post("/api/users", json=user_data, headers=auth_headers)

    # Test pagination
    response = await async_client.get(
        "/api/users?page=1&size=10",
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) <= 10
    assert "total" in data
    assert "pages" in data

    # Test filtering
    response = await async_client.get(
        "/api/users?search=pagination",
        headers=auth_headers,
    )
    assert response.status_code == 200
    users = response.json()["items"]
    assert all("pagination" in u["username"] for u in users)


@pytest.mark.asyncio
async def test_password_change_workflow(async_client, test_user):
    """Test password change workflow."""
    # Login with old password
    login_data = {
        "username": test_user.username,
        "password": "TestPassword123!",
    }
    response = await async_client.post("/api/auth/login", json=login_data)
    assert response.status_code == 200
    tokens = response.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    # Change password
    change_data = {
        "old_password": "TestPassword123!",
        "new_password": "NewSecurePass456!",
    }
    response = await async_client.post(
        "/api/users/me/password",
        json=change_data,
        headers=headers,
    )
    assert response.status_code == 200

    # Try logging in with old password (should fail)
    response = await async_client.post("/api/auth/login", json=login_data)
    assert response.status_code == 401

    # Login with new password
    new_login_data = {
        "username": test_user.username,
        "password": "NewSecurePass456!",
    }
    response = await async_client.post("/api/auth/login", json=new_login_data)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_audit_logging_workflow(async_client, auth_headers, test_organization):
    """Test that operations are properly audit logged."""
    # Perform some operations
    user_data = {
        "username": "audituser",
        "email": "audit@example.com",
        "password": "SecurePass123!",
        "organization_id": test_organization.id,
    }
    await async_client.post("/api/users", json=user_data, headers=auth_headers)

    # Get audit logs
    response = await async_client.get(
        f"/api/audit?organization_id={test_organization.id}",
        headers=auth_headers,
    )
    assert response.status_code == 200
    logs = response.json()["items"]
    assert len(logs) > 0

    # Verify log contains user creation
    assert any(log["action"] == "create_user" for log in logs)


@pytest.mark.asyncio
async def test_error_handling_and_validation(async_client, auth_headers, test_organization):
    """Test API error handling and validation."""
    # 1. Invalid data - missing required fields
    invalid_user = {
        "username": "test",
        # Missing email and password
    }
    response = await async_client.post("/api/users", json=invalid_user, headers=auth_headers)
    assert response.status_code == 422  # Validation error

    # 2. Duplicate username
    user_data = {
        "username": "duplicateuser",
        "email": "dup1@example.com",
        "password": "SecurePass123!",
        "organization_id": test_organization.id,
    }
    await async_client.post("/api/users", json=user_data, headers=auth_headers)

    # Try creating with same username
    duplicate_data = {
        "username": "duplicateuser",
        "email": "dup2@example.com",
        "password": "SecurePass123!",
        "organization_id": test_organization.id,
    }
    response = await async_client.post("/api/users", json=duplicate_data, headers=auth_headers)
    assert response.status_code == 400

    # 3. Non-existent resource
    response = await async_client.get("/api/users/99999", headers=auth_headers)
    assert response.status_code == 404

    # 4. Invalid token
    invalid_headers = {"Authorization": "Bearer invalid_token"}
    response = await async_client.get("/api/users/me", headers=invalid_headers)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_concurrent_operations(async_client, auth_headers, test_organization):
    """Test handling of concurrent operations."""
    import asyncio

    # Create multiple users concurrently
    async def create_user(index):
        user_data = {
            "username": f"concurrent{index}",
            "email": f"concurrent{index}@example.com",
            "password": "SecurePass123!",
            "organization_id": test_organization.id,
        }
        return await async_client.post("/api/users", json=user_data, headers=auth_headers)

    # Create 10 users concurrently
    tasks = [create_user(i) for i in range(10)]
    responses = await asyncio.gather(*tasks, return_exceptions=True)

    # All should succeed
    successful = [r for r in responses if not isinstance(r, Exception) and r.status_code == 201]
    assert len(successful) >= 10


@pytest.mark.asyncio
async def test_transaction_rollback(async_client, auth_headers, test_organization):
    """Test that failed operations properly rollback."""
    # Try to create user with invalid data that will fail validation
    user_data = {
        "username": "a",  # Too short
        "email": "invalid_email",  # Invalid format
        "password": "weak",  # Weak password
        "organization_id": test_organization.id,
    }

    response = await async_client.post("/api/users", json=user_data, headers=auth_headers)
    assert response.status_code in [400, 422]

    # Verify no partial data was created
    response = await async_client.get("/api/users?search=a", headers=auth_headers)
    users = response.json()["items"]
    assert not any(u["username"] == "a" for u in users)


@pytest.mark.asyncio
async def test_system_role_protection(async_client, auth_headers, test_organization, db_session):
    """Test that system roles cannot be modified or deleted."""
    # Create a system role
    from repositories.role_repository import RoleRepository
    from models.schemas import RoleCreate

    role_repo = RoleRepository(db_session)
    system_role = await role_repo.create(
        name="System Admin",
        slug="system-admin-protected",
        organization_id=test_organization.id,
        is_system=True,
    )

    # Try to update system role
    update_data = {"name": "Modified System Role"}
    response = await async_client.put(
        f"/api/roles/{system_role.id}",
        json=update_data,
        headers=auth_headers,
    )
    assert response.status_code == 403

    # Try to delete system role
    response = await async_client.delete(
        f"/api/roles/{system_role.id}",
        headers=auth_headers,
    )
    assert response.status_code == 403
