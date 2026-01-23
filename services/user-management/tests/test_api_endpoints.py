"""
Integration tests for API endpoints.
"""
import pytest
from httpx import AsyncClient
from uuid import uuid4

from main import app
from utils.jwt import create_access_token


@pytest.fixture
async def client():
    """Create async test client."""
    from httpx import ASGITransport
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


@pytest.fixture
def auth_headers(test_user, test_organization):
    """Create authentication headers with JWT token."""
    token, _ = create_access_token(
        user_id=test_user.id,
        username=test_user.username,
        email=test_user.email,
        roles=["admin"],
        permissions=["*:*"],
        organization_id=test_organization.id,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_health_check(client):
    """Test health check endpoint."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


@pytest.mark.asyncio
async def test_login_success(client, test_user):
    """Test login endpoint."""
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "username": "testuser",
            "password": "TestPassword123!",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["user"]["username"] == "testuser"


@pytest.mark.asyncio
async def test_login_invalid_credentials(client):
    """Test login with invalid credentials."""
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "username": "invalid",
            "password": "WrongPassword123!",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_users(client, auth_headers):
    """Test get users endpoint."""
    response = await client.get(
        "/api/v1/users",
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data


@pytest.mark.asyncio
async def test_get_users_unauthorized(client):
    """Test get users without authentication."""
    response = await client.get("/api/v1/users")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_user(client, auth_headers, test_organization):
    """Test create user endpoint."""
    response = await client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "NewPassword123!",
            "full_name": "New User",
            "organization_id": test_organization.id,
            "role_ids": [],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "newuser"


@pytest.mark.asyncio
async def test_get_roles(client, auth_headers):
    """Test get roles endpoint."""
    response = await client.get(
        "/api/v1/roles",
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "items" in data


@pytest.mark.asyncio
async def test_create_role(client, auth_headers, test_organization):
    """Test create role endpoint."""
    response = await client.post(
        "/api/v1/roles",
        headers=auth_headers,
        json={
            "name": "New Role",
            "slug": "new-role",
            "description": "A new role",
            "organization_id": test_organization.id,
            "permissions": {},
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "New Role"


@pytest.mark.asyncio
async def test_get_organizations(client, auth_headers):
    """Test get organizations endpoint."""
    response = await client.get(
        "/api/v1/organizations",
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "items" in data


@pytest.mark.asyncio
async def test_create_organization(client, auth_headers):
    """Test create organization endpoint."""
    response = await client.post(
        "/api/v1/organizations",
        headers=auth_headers,
        json={
            "name": "New Org",
            "slug": "new-org",
            "description": "A new organization",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "New Org"


@pytest.mark.asyncio
async def test_get_audit_logs(client, auth_headers):
    """Test get audit logs endpoint."""
    response = await client.get(
        "/api/v1/audit/logs",
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "items" in data


@pytest.mark.asyncio
async def test_logout(client, auth_headers):
    """Test logout endpoint."""
    response = await client.post(
        "/api/v1/auth/logout",
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "message" in data


@pytest.mark.asyncio
async def test_change_password(client, auth_headers):
    """Test change password endpoint."""
    response = await client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers,
        json={
            "old_password": "TestPassword123!",
            "new_password": "NewPassword456!",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "message" in data


@pytest.mark.asyncio
async def test_rate_limit_login(client):
    """Test login rate limiting."""
    # Try to login 6 times (exceeds limit of 5)
    for i in range(6):
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "wrong",
            },
        )

        if i < 5:
            # First 5 should go through (though may fail auth)
            assert response.status_code in [200, 401]
        else:
            # 6th should be rate limited
            assert response.status_code == 429
