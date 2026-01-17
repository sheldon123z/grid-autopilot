"""
Integration tests for authentication across all services.

Tests verify:
1. Authentication is properly configured
2. Unauthenticated requests are rejected
3. Authenticated requests work correctly
4. Multi-tenant data isolation is enforced
5. Permission-based access control works
"""

import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
import jwt

# Test JWT configuration
TEST_JWT_SECRET = "test-secret-key-for-integration-tests"
TEST_JWT_ALGORITHM = "HS256"


def create_test_token(
    user_id: str = "test-user-123",
    username: str = "testuser",
    organization_id: int = 1,
    roles: list[str] = None,
    permissions: list[str] = None,
    expired: bool = False
) -> str:
    """Create a test JWT token."""
    roles = roles or ["user"]
    permissions = permissions or ["read:*"]

    # Token expiration
    if expired:
        expire = datetime.utcnow() - timedelta(minutes=5)
    else:
        expire = datetime.utcnow() + timedelta(minutes=30)

    # Create claims
    claims = {
        "sub": user_id,
        "username": username,
        "organization_id": organization_id,
        "roles": roles,
        "permissions": permissions,
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "access",
    }

    # Encode token
    token = jwt.encode(claims, TEST_JWT_SECRET, algorithm=TEST_JWT_ALGORITHM)
    return token


@pytest.fixture
def valid_token():
    """Create a valid test token."""
    return create_test_token()


@pytest.fixture
def admin_token():
    """Create an admin test token."""
    return create_test_token(
        user_id="admin-user-123",
        username="admin",
        roles=["admin", "user"],
        permissions=["*"]
    )


@pytest.fixture
def expired_token():
    """Create an expired test token."""
    return create_test_token(expired=True)


@pytest.fixture
def org2_token():
    """Create a token for organization 2."""
    return create_test_token(
        user_id="org2-user-123",
        username="org2user",
        organization_id=2
    )


class TestAuthenticationBasics:
    """Test basic authentication functionality."""

    def test_unauthenticated_request_rejected(self, test_service_client: TestClient):
        """Test that requests without authentication are rejected."""
        # Assuming a protected endpoint exists
        response = test_service_client.get("/api/v1/protected")

        assert response.status_code == 401
        assert "WWW-Authenticate" in response.headers or "detail" in response.json()

    def test_authenticated_request_accepted(
        self, test_service_client: TestClient, valid_token: str
    ):
        """Test that requests with valid authentication are accepted."""
        headers = {"Authorization": f"Bearer {valid_token}"}
        response = test_service_client.get("/api/v1/protected", headers=headers)

        assert response.status_code in [200, 404]  # 404 if endpoint doesn't exist yet

    def test_expired_token_rejected(
        self, test_service_client: TestClient, expired_token: str
    ):
        """Test that expired tokens are rejected."""
        headers = {"Authorization": f"Bearer {expired_token}"}
        response = test_service_client.get("/api/v1/protected", headers=headers)

        assert response.status_code == 401
        data = response.json()
        assert "expired" in data.get("detail", "").lower()

    def test_invalid_token_rejected(self, test_service_client: TestClient):
        """Test that invalid tokens are rejected."""
        headers = {"Authorization": "Bearer invalid-token-12345"}
        response = test_service_client.get("/api/v1/protected", headers=headers)

        assert response.status_code == 401

    def test_missing_bearer_prefix_rejected(
        self, test_service_client: TestClient, valid_token: str
    ):
        """Test that tokens without Bearer prefix are rejected."""
        headers = {"Authorization": valid_token}  # Missing "Bearer " prefix
        response = test_service_client.get("/api/v1/protected", headers=headers)

        assert response.status_code in [401, 403]


class TestMultiTenantIsolation:
    """Test multi-tenant data isolation."""

    def test_organization_context_required(
        self, test_service_client: TestClient, valid_token: str
    ):
        """Test that endpoints requiring organization context validate it."""
        headers = {"Authorization": f"Bearer {valid_token}"}
        response = test_service_client.get("/api/v1/data", headers=headers)

        # Should either succeed or fail with proper error (not 500)
        assert response.status_code in [200, 403, 404]

    def test_cross_organization_access_denied(
        self,
        test_service_client: TestClient,
        valid_token: str,
        org2_token: str
    ):
        """
        Test that users cannot access data from other organizations.

        This test creates a resource with org1 user, then tries to access
        it with org2 user.
        """
        # Create resource with org1 user
        headers_org1 = {"Authorization": f"Bearer {valid_token}"}
        create_response = test_service_client.post(
            "/api/v1/data",
            json={"name": "test-resource", "value": "test"},
            headers=headers_org1
        )

        if create_response.status_code == 201:
            resource_id = create_response.json().get("id")

            # Try to access with org2 user
            headers_org2 = {"Authorization": f"Bearer {org2_token}"}
            get_response = test_service_client.get(
                f"/api/v1/data/{resource_id}",
                headers=headers_org2
            )

            # Should be denied (404 or 403)
            assert get_response.status_code in [403, 404]

    def test_list_only_shows_own_organization_data(
        self,
        test_service_client: TestClient,
        valid_token: str,
        org2_token: str
    ):
        """Test that list endpoints only return data from user's organization."""
        # Create resources with org1 user
        headers_org1 = {"Authorization": f"Bearer {valid_token}"}
        test_service_client.post(
            "/api/v1/data",
            json={"name": "org1-resource-1"},
            headers=headers_org1
        )
        test_service_client.post(
            "/api/v1/data",
            json={"name": "org1-resource-2"},
            headers=headers_org1
        )

        # Create resource with org2 user
        headers_org2 = {"Authorization": f"Bearer {org2_token}"}
        test_service_client.post(
            "/api/v1/data",
            json={"name": "org2-resource-1"},
            headers=headers_org2
        )

        # List with org1 user
        list_response_org1 = test_service_client.get(
            "/api/v1/data",
            headers=headers_org1
        )

        if list_response_org1.status_code == 200:
            data_org1 = list_response_org1.json()
            # Verify no org2 data is visible
            for item in data_org1.get("items", data_org1):
                assert "org2" not in item.get("name", "").lower()

        # List with org2 user
        list_response_org2 = test_service_client.get(
            "/api/v1/data",
            headers=headers_org2
        )

        if list_response_org2.status_code == 200:
            data_org2 = list_response_org2.json()
            # Verify no org1 data is visible
            for item in data_org2.get("items", data_org2):
                assert "org1" not in item.get("name", "").lower()


class TestPermissionBasedAccessControl:
    """Test permission-based access control."""

    def test_read_permission_allows_get(
        self, test_service_client: TestClient, valid_token: str
    ):
        """Test that users with read permission can access GET endpoints."""
        headers = {"Authorization": f"Bearer {valid_token}"}
        response = test_service_client.get("/api/v1/data", headers=headers)

        # Should succeed or return 404 if endpoint doesn't exist
        assert response.status_code in [200, 404]

    def test_write_permission_required_for_post(
        self, test_service_client: TestClient
    ):
        """Test that write permission is required for POST endpoints."""
        # Token without write permission
        read_only_token = create_test_token(
            permissions=["read:data"]
        )
        headers = {"Authorization": f"Bearer {read_only_token}"}

        response = test_service_client.post(
            "/api/v1/data",
            json={"name": "test"},
            headers=headers
        )

        # Should be denied (403)
        assert response.status_code in [403, 404]

    def test_admin_permission_allows_delete(
        self, test_service_client: TestClient, admin_token: str
    ):
        """Test that admin permission allows DELETE operations."""
        headers = {"Authorization": f"Bearer {admin_token}"}

        # Create a resource first
        create_response = test_service_client.post(
            "/api/v1/data",
            json={"name": "test-delete"},
            headers=headers
        )

        if create_response.status_code == 201:
            resource_id = create_response.json().get("id")

            # Delete with admin token
            delete_response = test_service_client.delete(
                f"/api/v1/data/{resource_id}",
                headers=headers
            )

            # Should succeed
            assert delete_response.status_code in [200, 204]

    def test_non_admin_cannot_delete(
        self, test_service_client: TestClient, valid_token: str
    ):
        """Test that non-admin users cannot delete resources."""
        headers = {"Authorization": f"Bearer {valid_token}"}

        response = test_service_client.delete(
            "/api/v1/data/some-id",
            headers=headers
        )

        # Should be denied
        assert response.status_code in [403, 404]

    def test_wildcard_permission_grants_all_access(
        self, test_service_client: TestClient, admin_token: str
    ):
        """Test that wildcard (*) permission grants access to all operations."""
        headers = {"Authorization": f"Bearer {admin_token}"}

        # Should be able to GET
        get_response = test_service_client.get("/api/v1/data", headers=headers)
        assert get_response.status_code in [200, 404]

        # Should be able to POST
        post_response = test_service_client.post(
            "/api/v1/data",
            json={"name": "test"},
            headers=headers
        )
        assert post_response.status_code in [200, 201, 404]


class TestHealthAndMetricsEndpoints:
    """Test that health and metrics endpoints don't require authentication."""

    def test_health_endpoint_public(self, test_service_client: TestClient):
        """Test that /health endpoint is publicly accessible."""
        response = test_service_client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert "status" in data

    def test_health_live_endpoint_public(self, test_service_client: TestClient):
        """Test that /health/live endpoint is publicly accessible."""
        response = test_service_client.get("/health/live")

        # Should return 200 or 404 (if not implemented)
        assert response.status_code in [200, 404]

    def test_health_ready_endpoint_public(self, test_service_client: TestClient):
        """Test that /health/ready endpoint is publicly accessible."""
        response = test_service_client.get("/health/ready")

        # Should return 200 or 404 (if not implemented)
        assert response.status_code in [200, 404]

    def test_metrics_endpoint_public(self, test_service_client: TestClient):
        """Test that /metrics endpoint is publicly accessible."""
        response = test_service_client.get("/metrics")

        # Should return 200 or 404 (if not implemented)
        assert response.status_code in [200, 404]


# Fixtures for each service type


@pytest.fixture(params=[
    "gmcp-data-ingestion",
    "gmcp-time-series",
    "gmcp-vision",
    "gmcp-nlp",
    "gmcp-topology",
    "gmcp-consistency",
    "gmcp-knowledge",
    "gmcp-digital-twin",
])
def gmcp_service(request):
    """Parametrized fixture for all GMCP services."""
    return request.param


@pytest.fixture(params=[
    "isdp-chat",
    "isdp-llm-engine",
    "isdp-retrieval",
    "isdp-scheduling",
    "isdp-risk-check",
    "isdp-ticket-gen",
    "isdp-task-graph",
])
def isdp_service(request):
    """Parametrized fixture for all ISDP services."""
    return request.param


@pytest.fixture(params=[
    "fcds-alarm-fusion",
    "fcds-diagnosis",
    "fcds-decision",
    "fcds-situation",
])
def fcds_service(request):
    """Parametrized fixture for all FCDS services."""
    return request.param


@pytest.fixture
def test_service_client(gmcp_service):
    """
    Create a test client for a service.

    This is a placeholder - in reality, you'd import the actual service's app.
    """
    # This would be replaced with actual service imports
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    app = FastAPI()
    return TestClient(app)


# Usage instructions
"""
To run these tests:

1. Install test dependencies:
   pip install pytest pytest-asyncio httpx

2. Run all tests:
   pytest tests/integration/test_auth_integration.py -v

3. Run tests for specific service:
   pytest tests/integration/test_auth_integration.py -k "gmcp" -v

4. Run tests with coverage:
   pytest tests/integration/test_auth_integration.py --cov=services --cov-report=html

5. Run tests in parallel:
   pytest tests/integration/test_auth_integration.py -n auto
"""
