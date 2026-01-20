"""
User Management API Unit Tests

Tests for user management endpoints including:
- List users (with pagination and filtering)
- Get user by ID
- Create user
- Update user
- Delete user (soft delete)
- Activate/Deactivate user
- Assign/Remove roles
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch

from services.user_management.main import app
from services.user_management.models import User, Organization, Role
from shared.db.base import Base


# Test database setup
TEST_DATABASE_URL = "sqlite:///./test_user_api.db"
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
def test_role(db_session, test_organization):
    """Create test role."""
    role = Role(
        name="Test Role",
        slug="test-role",
        description="Test role for testing",
        organization_id=test_organization.id,
    )
    db_session.add(role)
    db_session.commit()
    db_session.refresh(role)
    return role


class TestListUsersEndpoint:
    """Tests for GET /api/users endpoint."""

    def test_list_users_success(self, client, admin_token, admin_user, db_session, test_organization):
        """Test successful user listing."""
        # Create additional test users
        from services.user_management.services.user_service import hash_password

        for i in range(5):
            user = User(
                username=f"user{i}",
                email=f"user{i}@example.com",
                full_name=f"User {i}",
                hashed_password=hash_password("Test123!@#"),
                organization_id=test_organization.id,
                is_active=True,
            )
            db_session.add(user)
        db_session.commit()

        response = client.get(
            "/api/users",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data
        assert len(data["items"]) == 6  # 5 test users + admin

    def test_list_users_pagination(self, client, admin_token, admin_user, db_session, test_organization):
        """Test user listing with pagination."""
        # Create 15 test users
        from services.user_management.services.user_service import hash_password

        for i in range(15):
            user = User(
                username=f"user{i}",
                email=f"user{i}@example.com",
                full_name=f"User {i}",
                hashed_password=hash_password("Test123!@#"),
                organization_id=test_organization.id,
                is_active=True,
            )
            db_session.add(user)
        db_session.commit()

        # Get page 1 (10 users)
        response = client.get(
            "/api/users?page=1&page_size=10",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 10
        assert data["total"] == 16
        assert data["page"] == 1

        # Get page 2 (remaining 6 users)
        response2 = client.get(
            "/api/users?page=2&page_size=10",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response2.status_code == 200
        data2 = response2.json()
        assert len(data2["items"]) == 6

    def test_list_users_search_by_username(self, client, admin_token, admin_user, db_session, test_organization):
        """Test user listing with username search."""
        from services.user_management.services.user_service import hash_password

        # Create users with specific usernames
        user1 = User(
            username="alice_smith",
            email="alice@example.com",
            full_name="Alice Smith",
            hashed_password=hash_password("Test123!@#"),
            organization_id=test_organization.id,
            is_active=True,
        )
        user2 = User(
            username="bob_jones",
            email="bob@example.com",
            full_name="Bob Jones",
            hashed_password=hash_password("Test123!@#"),
            organization_id=test_organization.id,
            is_active=True,
        )
        db_session.add_all([user1, user2])
        db_session.commit()

        # Search for "alice"
        response = client.get(
            "/api/users?search=alice",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["username"] == "alice_smith"

    def test_list_users_filter_by_active_status(self, client, admin_token, admin_user, db_session, test_organization):
        """Test user listing filtered by active status."""
        from services.user_management.services.user_service import hash_password

        # Create active and inactive users
        active_user = User(
            username="active_user",
            email="active@example.com",
            full_name="Active User",
            hashed_password=hash_password("Test123!@#"),
            organization_id=test_organization.id,
            is_active=True,
        )
        inactive_user = User(
            username="inactive_user",
            email="inactive@example.com",
            full_name="Inactive User",
            hashed_password=hash_password("Test123!@#"),
            organization_id=test_organization.id,
            is_active=False,
        )
        db_session.add_all([active_user, inactive_user])
        db_session.commit()

        # Filter for active users
        response = client.get(
            "/api/users?is_active=true",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert all(user["is_active"] for user in data["items"])

    def test_list_users_unauthorized(self, client):
        """Test user listing without authentication."""
        response = client.get("/api/users")

        assert response.status_code == 401

    def test_list_users_organization_isolation(self, client, admin_token, db_session):
        """Test that users from other organizations are not visible."""
        # Create another organization
        other_org = Organization(
            name="Other Organization",
            slug="other-org",
            settings={}
        )
        db_session.add(other_org)
        db_session.commit()

        # Create user in other organization
        from services.user_management.services.user_service import hash_password
        other_user = User(
            username="other_user",
            email="other@example.com",
            full_name="Other User",
            hashed_password=hash_password("Test123!@#"),
            organization_id=other_org.id,
            is_active=True,
        )
        db_session.add(other_user)
        db_session.commit()

        # List users with admin token (from test_organization)
        response = client.get(
            "/api/users",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Should not see user from other organization
        usernames = [user["username"] for user in data["items"]]
        assert "other_user" not in usernames


class TestGetUserEndpoint:
    """Tests for GET /api/users/{user_id} endpoint."""

    def test_get_user_by_id_success(self, client, admin_token, admin_user):
        """Test successful user retrieval by ID."""
        response = client.get(
            f"/api/users/{admin_user.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["id"] == str(admin_user.id)
        assert data["username"] == "admin"
        assert data["email"] == "admin@example.com"
        assert "hashed_password" not in data  # Password should not be exposed

    def test_get_user_not_found(self, client, admin_token):
        """Test get user with non-existent ID."""
        response = client.get(
            "/api/users/00000000-0000-0000-0000-000000000000",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404

    def test_get_user_unauthorized(self, client, admin_user):
        """Test get user without authentication."""
        response = client.get(f"/api/users/{admin_user.id}")

        assert response.status_code == 401


class TestCreateUserEndpoint:
    """Tests for POST /api/users endpoint."""

    def test_create_user_success(self, client, admin_token, test_organization):
        """Test successful user creation."""
        response = client.post(
            "/api/users",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "username": "newuser",
                "email": "newuser@example.com",
                "full_name": "New User",
                "password": "NewUser123!@#",
                "organization_id": test_organization.id,
            }
        )

        assert response.status_code == 201
        data = response.json()

        assert data["username"] == "newuser"
        assert data["email"] == "newuser@example.com"
        assert data["full_name"] == "New User"
        assert "id" in data
        assert "hashed_password" not in data

    def test_create_user_duplicate_username(self, client, admin_token, admin_user, test_organization):
        """Test user creation with duplicate username."""
        response = client.post(
            "/api/users",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "username": "admin",  # Already exists
                "email": "different@example.com",
                "full_name": "Different User",
                "password": "Test123!@#",
                "organization_id": test_organization.id,
            }
        )

        assert response.status_code == 400
        data = response.json()
        assert "already exists" in data["detail"].lower()

    def test_create_user_duplicate_email(self, client, admin_token, admin_user, test_organization):
        """Test user creation with duplicate email."""
        response = client.post(
            "/api/users",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "username": "differentuser",
                "email": "admin@example.com",  # Already exists
                "full_name": "Different User",
                "password": "Test123!@#",
                "organization_id": test_organization.id,
            }
        )

        assert response.status_code == 400

    def test_create_user_weak_password(self, client, admin_token, test_organization):
        """Test user creation with weak password."""
        response = client.post(
            "/api/users",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "username": "newuser",
                "email": "newuser@example.com",
                "full_name": "New User",
                "password": "weak",  # Too weak
                "organization_id": test_organization.id,
            }
        )

        assert response.status_code == 400

    def test_create_user_missing_fields(self, client, admin_token):
        """Test user creation with missing required fields."""
        response = client.post(
            "/api/users",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"username": "newuser"}
        )

        assert response.status_code == 422  # Validation error


class TestUpdateUserEndpoint:
    """Tests for PUT /api/users/{user_id} endpoint."""

    def test_update_user_success(self, client, admin_token, admin_user):
        """Test successful user update."""
        response = client.put(
            f"/api/users/{admin_user.id}",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "email": "newemail@example.com",
                "full_name": "Updated Name",
            }
        )

        assert response.status_code == 200
        data = response.json()

        assert data["email"] == "newemail@example.com"
        assert data["full_name"] == "Updated Name"
        assert data["username"] == "admin"  # Unchanged

    def test_update_user_not_found(self, client, admin_token):
        """Test update user with non-existent ID."""
        response = client.put(
            "/api/users/00000000-0000-0000-0000-000000000000",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"full_name": "Updated"}
        )

        assert response.status_code == 404

    def test_update_user_duplicate_email(self, client, admin_token, admin_user, db_session, test_organization):
        """Test update user with duplicate email."""
        # Create another user
        from services.user_management.services.user_service import hash_password
        other_user = User(
            username="otheruser",
            email="other@example.com",
            full_name="Other User",
            hashed_password=hash_password("Test123!@#"),
            organization_id=test_organization.id,
            is_active=True,
        )
        db_session.add(other_user)
        db_session.commit()

        # Try to update admin user with other user's email
        response = client.put(
            f"/api/users/{admin_user.id}",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"email": "other@example.com"}
        )

        assert response.status_code == 400


class TestDeleteUserEndpoint:
    """Tests for DELETE /api/users/{user_id} endpoint."""

    def test_delete_user_success(self, client, admin_token, db_session, test_organization):
        """Test successful user soft delete."""
        # Create user to delete
        from services.user_management.services.user_service import hash_password
        user = User(
            username="todelete",
            email="delete@example.com",
            full_name="To Delete",
            hashed_password=hash_password("Test123!@#"),
            organization_id=test_organization.id,
            is_active=True,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        response = client.delete(
            f"/api/users/{user.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200

        # Verify user is soft deleted
        db_session.refresh(user)
        assert user.is_deleted is True
        assert user.deleted_at is not None

    def test_delete_user_not_found(self, client, admin_token):
        """Test delete user with non-existent ID."""
        response = client.delete(
            "/api/users/00000000-0000-0000-0000-000000000000",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404


class TestActivateDeactivateUser:
    """Tests for POST /api/users/{user_id}/activate and /deactivate endpoints."""

    def test_deactivate_user_success(self, client, admin_token, db_session, test_organization):
        """Test successful user deactivation."""
        # Create active user
        from services.user_management.services.user_service import hash_password
        user = User(
            username="activeuser",
            email="active@example.com",
            full_name="Active User",
            hashed_password=hash_password("Test123!@#"),
            organization_id=test_organization.id,
            is_active=True,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        response = client.post(
            f"/api/users/{user.id}/deactivate",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200

        # Verify user is deactivated
        db_session.refresh(user)
        assert user.is_active is False

    def test_activate_user_success(self, client, admin_token, db_session, test_organization):
        """Test successful user activation."""
        # Create inactive user
        from services.user_management.services.user_service import hash_password
        user = User(
            username="inactiveuser",
            email="inactive@example.com",
            full_name="Inactive User",
            hashed_password=hash_password("Test123!@#"),
            organization_id=test_organization.id,
            is_active=False,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        response = client.post(
            f"/api/users/{user.id}/activate",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200

        # Verify user is activated
        db_session.refresh(user)
        assert user.is_active is True


class TestAssignRemoveRoles:
    """Tests for POST /api/users/{user_id}/roles endpoints."""

    def test_assign_role_to_user(self, client, admin_token, admin_user, test_role):
        """Test assigning role to user."""
        response = client.post(
            f"/api/users/{admin_user.id}/roles/{test_role.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200

    def test_remove_role_from_user(self, client, admin_token, admin_user, test_role, db_session):
        """Test removing role from user."""
        # First assign the role
        from services.user_management.models import user_roles
        stmt = user_roles.insert().values(
            user_id=admin_user.id,
            role_id=test_role.id
        )
        db_session.execute(stmt)
        db_session.commit()

        # Then remove it
        response = client.delete(
            f"/api/users/{admin_user.id}/roles/{test_role.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
