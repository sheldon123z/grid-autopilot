"""
Role and Permission API Unit Tests

Tests for role and permission management endpoints including:
- List roles
- Get role by ID
- Create role
- Update role
- Delete role
- Assign/Remove permissions to roles
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from services.user_management.main import app
from services.user_management.models import User, Organization, Role, Permission
from shared.db.base import Base


# Test database setup
TEST_DATABASE_URL = "sqlite:///./test_role_api.db"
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
def admin_user(db_session, test_organization):
    """Create admin user for testing."""
    from services.user_management.services.user_service import hash_password

    user = User(
        username="admin",
        email="admin@example.com",
        full_name="Admin User",
        hashed_password=hash_password("Admin123!@#"),
        organization_id=test_organization.id,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def admin_token(client, admin_user, test_organization):
    """Get admin access token."""
    response = client.post(
        "/api/auth/login",
        json={
            "username": "admin",
            "password": "Admin123!@#",
            "organization_id": test_organization.id
        }
    )
    return response.json()["access_token"]


@pytest.fixture
def test_permissions(db_session, test_organization):
    """Create test permissions."""
    permissions = [
        Permission(
            name="users:read",
            description="Read users",
            organization_id=test_organization.id,
        ),
        Permission(
            name="users:write",
            description="Write users",
            organization_id=test_organization.id,
        ),
        Permission(
            name="users:delete",
            description="Delete users",
            organization_id=test_organization.id,
        ),
    ]
    db_session.add_all(permissions)
    db_session.commit()
    for p in permissions:
        db_session.refresh(p)
    return permissions


class TestListRolesEndpoint:
    """Tests for GET /api/roles endpoint."""

    def test_list_roles_success(self, client, admin_token, db_session, test_organization):
        """Test successful role listing."""
        # Create test roles
        for i in range(3):
            role = Role(
                name=f"Role {i}",
                slug=f"role-{i}",
                description=f"Test role {i}",
                organization_id=test_organization.id,
            )
            db_session.add(role)
        db_session.commit()

        response = client.get(
            "/api/roles",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        assert "items" in data
        assert len(data["items"]) == 3

    def test_list_roles_with_pagination(self, client, admin_token, db_session, test_organization):
        """Test role listing with pagination."""
        # Create 15 roles
        for i in range(15):
            role = Role(
                name=f"Role {i}",
                slug=f"role-{i}",
                description=f"Test role {i}",
                organization_id=test_organization.id,
            )
            db_session.add(role)
        db_session.commit()

        # Get page 1
        response = client.get(
            "/api/roles?page=1&page_size=10",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 10
        assert data["total"] == 15

    def test_list_roles_organization_isolation(self, client, admin_token, db_session):
        """Test that roles from other organizations are not visible."""
        # Create another organization
        other_org = Organization(
            name="Other Organization",
            slug="other-org",
            settings={}
        )
        db_session.add(other_org)
        db_session.commit()

        # Create role in other organization
        other_role = Role(
            name="Other Role",
            slug="other-role",
            description="Role in other org",
            organization_id=other_org.id,
        )
        db_session.add(other_role)
        db_session.commit()

        response = client.get(
            "/api/roles",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Should not see role from other organization
        role_names = [role["name"] for role in data["items"]]
        assert "Other Role" not in role_names

    def test_list_roles_unauthorized(self, client):
        """Test role listing without authentication."""
        response = client.get("/api/roles")

        assert response.status_code == 401


class TestGetRoleEndpoint:
    """Tests for GET /api/roles/{role_id} endpoint."""

    def test_get_role_by_id_success(self, client, admin_token, db_session, test_organization):
        """Test successful role retrieval by ID."""
        role = Role(
            name="Test Role",
            slug="test-role",
            description="Test role description",
            organization_id=test_organization.id,
        )
        db_session.add(role)
        db_session.commit()
        db_session.refresh(role)

        response = client.get(
            f"/api/roles/{role.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["id"] == role.id
        assert data["name"] == "Test Role"
        assert data["slug"] == "test-role"

    def test_get_role_not_found(self, client, admin_token):
        """Test get role with non-existent ID."""
        response = client.get(
            "/api/roles/99999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404


class TestCreateRoleEndpoint:
    """Tests for POST /api/roles endpoint."""

    def test_create_role_success(self, client, admin_token, test_organization):
        """Test successful role creation."""
        response = client.post(
            "/api/roles",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "name": "New Role",
                "slug": "new-role",
                "description": "New test role",
                "organization_id": test_organization.id,
            }
        )

        assert response.status_code == 201
        data = response.json()

        assert data["name"] == "New Role"
        assert data["slug"] == "new-role"
        assert "id" in data

    def test_create_role_duplicate_slug(self, client, admin_token, db_session, test_organization):
        """Test role creation with duplicate slug."""
        # Create existing role
        existing_role = Role(
            name="Existing Role",
            slug="test-role",
            description="Existing",
            organization_id=test_organization.id,
        )
        db_session.add(existing_role)
        db_session.commit()

        # Try to create with same slug
        response = client.post(
            "/api/roles",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "name": "New Role",
                "slug": "test-role",  # Duplicate
                "description": "New role",
                "organization_id": test_organization.id,
            }
        )

        assert response.status_code == 400

    def test_create_role_missing_fields(self, client, admin_token):
        """Test role creation with missing required fields."""
        response = client.post(
            "/api/roles",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"name": "Incomplete Role"}
        )

        assert response.status_code == 422


class TestUpdateRoleEndpoint:
    """Tests for PUT /api/roles/{role_id} endpoint."""

    def test_update_role_success(self, client, admin_token, db_session, test_organization):
        """Test successful role update."""
        role = Role(
            name="Original Role",
            slug="original-role",
            description="Original description",
            organization_id=test_organization.id,
        )
        db_session.add(role)
        db_session.commit()
        db_session.refresh(role)

        response = client.put(
            f"/api/roles/{role.id}",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "name": "Updated Role",
                "description": "Updated description",
            }
        )

        assert response.status_code == 200
        data = response.json()

        assert data["name"] == "Updated Role"
        assert data["description"] == "Updated description"

    def test_update_role_not_found(self, client, admin_token):
        """Test update role with non-existent ID."""
        response = client.put(
            "/api/roles/99999",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"name": "Updated"}
        )

        assert response.status_code == 404


class TestDeleteRoleEndpoint:
    """Tests for DELETE /api/roles/{role_id} endpoint."""

    def test_delete_role_success(self, client, admin_token, db_session, test_organization):
        """Test successful role deletion."""
        role = Role(
            name="To Delete",
            slug="to-delete",
            description="Will be deleted",
            organization_id=test_organization.id,
            is_system_role=False,
        )
        db_session.add(role)
        db_session.commit()
        db_session.refresh(role)

        response = client.delete(
            f"/api/roles/{role.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200

    def test_delete_system_role_forbidden(self, client, admin_token, db_session, test_organization):
        """Test that system roles cannot be deleted."""
        system_role = Role(
            name="Admin",
            slug="admin",
            description="System admin role",
            organization_id=test_organization.id,
            is_system_role=True,
        )
        db_session.add(system_role)
        db_session.commit()
        db_session.refresh(system_role)

        response = client.delete(
            f"/api/roles/{system_role.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 403

    def test_delete_role_not_found(self, client, admin_token):
        """Test delete role with non-existent ID."""
        response = client.delete(
            "/api/roles/99999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404


class TestRolePermissionsEndpoint:
    """Tests for role permission assignment endpoints."""

    def test_assign_permission_to_role(self, client, admin_token, db_session, test_organization, test_permissions):
        """Test assigning permission to role."""
        role = Role(
            name="Test Role",
            slug="test-role",
            description="Test",
            organization_id=test_organization.id,
        )
        db_session.add(role)
        db_session.commit()
        db_session.refresh(role)

        response = client.post(
            f"/api/roles/{role.id}/permissions/{test_permissions[0].id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200

    def test_remove_permission_from_role(self, client, admin_token, db_session, test_organization, test_permissions):
        """Test removing permission from role."""
        role = Role(
            name="Test Role",
            slug="test-role",
            description="Test",
            organization_id=test_organization.id,
        )
        db_session.add(role)
        db_session.commit()
        db_session.refresh(role)

        # First assign permission
        from services.user_management.models import role_permissions
        stmt = role_permissions.insert().values(
            role_id=role.id,
            permission_id=test_permissions[0].id
        )
        db_session.execute(stmt)
        db_session.commit()

        # Then remove it
        response = client.delete(
            f"/api/roles/{role.id}/permissions/{test_permissions[0].id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200

    def test_get_role_permissions(self, client, admin_token, db_session, test_organization, test_permissions):
        """Test getting all permissions for a role."""
        role = Role(
            name="Test Role",
            slug="test-role",
            description="Test",
            organization_id=test_organization.id,
        )
        db_session.add(role)
        db_session.commit()
        db_session.refresh(role)

        # Assign multiple permissions
        from services.user_management.models import role_permissions
        for perm in test_permissions:
            stmt = role_permissions.insert().values(
                role_id=role.id,
                permission_id=perm.id
            )
            db_session.execute(stmt)
        db_session.commit()

        response = client.get(
            f"/api/roles/{role.id}/permissions",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3


class TestListPermissionsEndpoint:
    """Tests for GET /api/permissions endpoint."""

    def test_list_permissions_success(self, client, admin_token, test_permissions):
        """Test successful permission listing."""
        response = client.get(
            "/api/permissions",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        assert "items" in data
        assert len(data["items"]) == 3

    def test_list_permissions_unauthorized(self, client):
        """Test permission listing without authentication."""
        response = client.get("/api/permissions")

        assert response.status_code == 401


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
