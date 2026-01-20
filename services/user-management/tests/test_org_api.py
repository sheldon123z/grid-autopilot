"""
Organization API Unit Tests

Tests for organization management endpoints including:
- List organizations
- Get organization by ID
- Create organization
- Update organization
- Delete organization
- Get/Update organization settings
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from services.user_management.main import app
from services.user_management.models import User, Organization
from shared.db.base import Base


# Test database setup
TEST_DATABASE_URL = "sqlite:///./test_org_api.db"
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
        settings={"is_test": True, "max_users": 100}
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


class TestListOrganizationsEndpoint:
    """Tests for GET /api/organizations endpoint."""

    def test_list_organizations_success(self, client, admin_token, db_session, test_organization):
        """Test successful organization listing."""
        # Create additional organizations
        for i in range(3):
            org = Organization(
                name=f"Organization {i}",
                slug=f"org-{i}",
                settings={}
            )
            db_session.add(org)
        db_session.commit()

        response = client.get(
            "/api/organizations",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        assert "items" in data
        assert len(data["items"]) >= 1  # At least test_organization

    def test_list_organizations_with_pagination(self, client, admin_token, db_session):
        """Test organization listing with pagination."""
        # Create 15 organizations
        for i in range(15):
            org = Organization(
                name=f"Organization {i}",
                slug=f"org-{i}",
                settings={}
            )
            db_session.add(org)
        db_session.commit()

        response = client.get(
            "/api/organizations?page=1&page_size=10",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) <= 10

    def test_list_organizations_search(self, client, admin_token, db_session):
        """Test organization listing with search."""
        # Create organizations with specific names
        special_org = Organization(
            name="Special Company Inc",
            slug="special-company",
            settings={}
        )
        db_session.add(special_org)
        db_session.commit()

        response = client.get(
            "/api/organizations?search=Special",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert any("Special" in org["name"] for org in data["items"])

    def test_list_organizations_unauthorized(self, client):
        """Test organization listing without authentication."""
        response = client.get("/api/organizations")

        assert response.status_code == 401


class TestGetOrganizationEndpoint:
    """Tests for GET /api/organizations/{org_id} endpoint."""

    def test_get_organization_by_id_success(self, client, admin_token, test_organization):
        """Test successful organization retrieval by ID."""
        response = client.get(
            f"/api/organizations/{test_organization.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["id"] == test_organization.id
        assert data["name"] == "Test Organization"
        assert data["slug"] == "test-org"
        assert "settings" in data

    def test_get_organization_not_found(self, client, admin_token):
        """Test get organization with non-existent ID."""
        response = client.get(
            "/api/organizations/99999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404

    def test_get_organization_unauthorized(self, client, test_organization):
        """Test get organization without authentication."""
        response = client.get(f"/api/organizations/{test_organization.id}")

        assert response.status_code == 401


class TestCreateOrganizationEndpoint:
    """Tests for POST /api/organizations endpoint."""

    def test_create_organization_success(self, client, admin_token):
        """Test successful organization creation."""
        response = client.post(
            "/api/organizations",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "name": "New Organization",
                "slug": "new-org",
                "settings": {"max_users": 50}
            }
        )

        assert response.status_code == 201
        data = response.json()

        assert data["name"] == "New Organization"
        assert data["slug"] == "new-org"
        assert data["settings"]["max_users"] == 50
        assert "id" in data

    def test_create_organization_duplicate_slug(self, client, admin_token, test_organization):
        """Test organization creation with duplicate slug."""
        response = client.post(
            "/api/organizations",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "name": "Another Organization",
                "slug": "test-org",  # Duplicate
                "settings": {}
            }
        )

        assert response.status_code == 400

    def test_create_organization_missing_fields(self, client, admin_token):
        """Test organization creation with missing required fields."""
        response = client.post(
            "/api/organizations",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"name": "Incomplete Org"}
        )

        assert response.status_code == 422

    def test_create_organization_invalid_slug(self, client, admin_token):
        """Test organization creation with invalid slug format."""
        response = client.post(
            "/api/organizations",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "name": "Invalid Slug Org",
                "slug": "Invalid Slug!@#",  # Invalid characters
                "settings": {}
            }
        )

        assert response.status_code == 400


class TestUpdateOrganizationEndpoint:
    """Tests for PUT /api/organizations/{org_id} endpoint."""

    def test_update_organization_success(self, client, admin_token, test_organization):
        """Test successful organization update."""
        response = client.put(
            f"/api/organizations/{test_organization.id}",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "name": "Updated Organization Name",
            }
        )

        assert response.status_code == 200
        data = response.json()

        assert data["name"] == "Updated Organization Name"
        assert data["slug"] == "test-org"  # Slug unchanged

    def test_update_organization_settings(self, client, admin_token, test_organization):
        """Test updating organization settings."""
        response = client.put(
            f"/api/organizations/{test_organization.id}",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "settings": {"max_users": 200, "feature_flags": {"new_feature": True}}
            }
        )

        assert response.status_code == 200
        data = response.json()

        assert data["settings"]["max_users"] == 200
        assert data["settings"]["feature_flags"]["new_feature"] is True

    def test_update_organization_not_found(self, client, admin_token):
        """Test update organization with non-existent ID."""
        response = client.put(
            "/api/organizations/99999",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"name": "Updated"}
        )

        assert response.status_code == 404


class TestDeleteOrganizationEndpoint:
    """Tests for DELETE /api/organizations/{org_id} endpoint."""

    def test_delete_organization_success(self, client, admin_token, db_session):
        """Test successful organization deletion."""
        # Create organization to delete
        org = Organization(
            name="To Delete",
            slug="to-delete",
            settings={}
        )
        db_session.add(org)
        db_session.commit()
        db_session.refresh(org)

        response = client.delete(
            f"/api/organizations/{org.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200

    def test_delete_organization_with_users_forbidden(self, client, admin_token, test_organization, admin_user):
        """Test that organization with users cannot be deleted."""
        response = client.delete(
            f"/api/organizations/{test_organization.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        # Should be forbidden because organization has users
        assert response.status_code in [403, 400]

    def test_delete_organization_not_found(self, client, admin_token):
        """Test delete organization with non-existent ID."""
        response = client.delete(
            "/api/organizations/99999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404


class TestOrganizationSettingsEndpoint:
    """Tests for organization settings endpoints."""

    def test_get_organization_settings(self, client, admin_token, test_organization):
        """Test getting organization settings."""
        response = client.get(
            f"/api/organizations/{test_organization.id}/settings",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        assert "is_test" in data
        assert "max_users" in data
        assert data["max_users"] == 100

    def test_update_organization_settings(self, client, admin_token, test_organization):
        """Test updating organization settings."""
        response = client.put(
            f"/api/organizations/{test_organization.id}/settings",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "max_users": 500,
                "feature_flags": {"beta_features": True}
            }
        )

        assert response.status_code == 200
        data = response.json()

        assert data["max_users"] == 500
        assert data["feature_flags"]["beta_features"] is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
