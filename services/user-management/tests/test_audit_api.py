"""
Audit Log API Unit Tests

Tests for audit log endpoints including:
- List audit logs (with filtering)
- Get audit log by ID
- Export audit logs
- Filter by date range, action, user
"""
import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from services.user_management.main import app
from services.user_management.models import User, Organization, AuditLog
from shared.db.base import Base


# Test database setup
TEST_DATABASE_URL = "sqlite:///./test_audit_api.db"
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
def test_audit_logs(db_session, admin_user, test_organization):
    """Create test audit logs."""
    actions = ["user.login", "user.logout", "user.create", "user.update", "user.delete"]
    logs = []

    for i, action in enumerate(actions):
        log = AuditLog(
            action=action,
            user_id=admin_user.id,
            organization_id=test_organization.id,
            resource_type="user",
            resource_id=str(admin_user.id),
            details={"test": f"detail_{i}"},
            ip_address="127.0.0.1",
            user_agent="TestClient/1.0",
            created_at=datetime.utcnow() - timedelta(hours=i),
        )
        logs.append(log)
        db_session.add(log)

    db_session.commit()
    for log in logs:
        db_session.refresh(log)
    return logs


class TestListAuditLogsEndpoint:
    """Tests for GET /api/audit-logs endpoint."""

    def test_list_audit_logs_success(self, client, admin_token, test_audit_logs):
        """Test successful audit log listing."""
        response = client.get(
            "/api/audit-logs",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        assert "items" in data
        assert "total" in data
        assert len(data["items"]) == 5

    def test_list_audit_logs_with_pagination(self, client, admin_token, db_session, admin_user, test_organization):
        """Test audit log listing with pagination."""
        # Create 20 audit logs
        for i in range(20):
            log = AuditLog(
                action="user.view",
                user_id=admin_user.id,
                organization_id=test_organization.id,
                resource_type="user",
                resource_id=str(admin_user.id),
                details={"index": i},
                ip_address="127.0.0.1",
                user_agent="TestClient/1.0",
            )
            db_session.add(log)
        db_session.commit()

        # Get page 1
        response = client.get(
            "/api/audit-logs?page=1&page_size=10",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 10
        assert data["total"] == 20

    def test_list_audit_logs_filter_by_action(self, client, admin_token, test_audit_logs):
        """Test audit log listing filtered by action."""
        response = client.get(
            "/api/audit-logs?action=user.login",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        assert len(data["items"]) == 1
        assert data["items"][0]["action"] == "user.login"

    def test_list_audit_logs_filter_by_user(self, client, admin_token, admin_user, test_audit_logs):
        """Test audit log listing filtered by user ID."""
        response = client.get(
            f"/api/audit-logs?user_id={admin_user.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        assert all(log["user_id"] == str(admin_user.id) for log in data["items"])

    def test_list_audit_logs_filter_by_date_range(self, client, admin_token, test_audit_logs):
        """Test audit log listing filtered by date range."""
        # Filter for logs from last 2 hours
        start_date = (datetime.utcnow() - timedelta(hours=2)).isoformat()
        end_date = datetime.utcnow().isoformat()

        response = client.get(
            f"/api/audit-logs?start_date={start_date}&end_date={end_date}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Should return logs from the last 2 hours
        assert len(data["items"]) >= 2

    def test_list_audit_logs_organization_isolation(self, client, admin_token, db_session, admin_user):
        """Test that audit logs from other organizations are not visible."""
        # Create another organization
        other_org = Organization(
            name="Other Organization",
            slug="other-org",
            settings={}
        )
        db_session.add(other_org)
        db_session.commit()

        # Create audit log in other organization
        other_log = AuditLog(
            action="user.secret",
            user_id=admin_user.id,
            organization_id=other_org.id,
            resource_type="user",
            resource_id=str(admin_user.id),
            details={"secret": "data"},
            ip_address="127.0.0.1",
            user_agent="TestClient/1.0",
        )
        db_session.add(other_log)
        db_session.commit()

        response = client.get(
            "/api/audit-logs",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Should not see audit log from other organization
        actions = [log["action"] for log in data["items"]]
        assert "user.secret" not in actions

    def test_list_audit_logs_unauthorized(self, client):
        """Test audit log listing without authentication."""
        response = client.get("/api/audit-logs")

        assert response.status_code == 401


class TestGetAuditLogEndpoint:
    """Tests for GET /api/audit-logs/{log_id} endpoint."""

    def test_get_audit_log_by_id_success(self, client, admin_token, test_audit_logs):
        """Test successful audit log retrieval by ID."""
        log = test_audit_logs[0]

        response = client.get(
            f"/api/audit-logs/{log.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["id"] == log.id
        assert data["action"] == log.action
        assert "details" in data
        assert "ip_address" in data

    def test_get_audit_log_not_found(self, client, admin_token):
        """Test get audit log with non-existent ID."""
        response = client.get(
            "/api/audit-logs/99999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404

    def test_get_audit_log_unauthorized(self, client, test_audit_logs):
        """Test get audit log without authentication."""
        log = test_audit_logs[0]

        response = client.get(f"/api/audit-logs/{log.id}")

        assert response.status_code == 401


class TestExportAuditLogsEndpoint:
    """Tests for GET /api/audit-logs/export endpoint."""

    def test_export_audit_logs_csv(self, client, admin_token, test_audit_logs):
        """Test exporting audit logs as CSV."""
        response = client.get(
            "/api/audit-logs/export?format=csv",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        assert "text/csv" in response.headers["content-type"]
        assert "attachment" in response.headers["content-disposition"]

    def test_export_audit_logs_json(self, client, admin_token, test_audit_logs):
        """Test exporting audit logs as JSON."""
        response = client.get(
            "/api/audit-logs/export?format=json",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        assert "application/json" in response.headers["content-type"]

    def test_export_audit_logs_with_filters(self, client, admin_token, test_audit_logs):
        """Test exporting audit logs with filters applied."""
        response = client.get(
            "/api/audit-logs/export?format=csv&action=user.login",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        content = response.content.decode("utf-8")

        # Should only contain user.login actions
        assert "user.login" in content
        assert "user.delete" not in content


class TestAuditLogRetention:
    """Tests for audit log retention policies."""

    def test_audit_log_retention_cleanup(self, client, admin_token, db_session, admin_user, test_organization):
        """Test that old audit logs can be cleaned up."""
        # Create old audit log (>90 days)
        old_log = AuditLog(
            action="user.old_action",
            user_id=admin_user.id,
            organization_id=test_organization.id,
            resource_type="user",
            resource_id=str(admin_user.id),
            details={"old": True},
            ip_address="127.0.0.1",
            user_agent="TestClient/1.0",
            created_at=datetime.utcnow() - timedelta(days=91),
        )
        db_session.add(old_log)
        db_session.commit()

        # Call retention cleanup endpoint
        response = client.post(
            "/api/audit-logs/cleanup?days=90",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "deleted_count" in data
        assert data["deleted_count"] >= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
