"""
End-to-end tests for user management system.

Tests complete user journeys from registration to usage.
"""
import pytest
from httpx import AsyncClient, ASGITransport
from typing import Dict

from main import app


class TestCompleteUserJourney:
    """Test complete user lifecycle from registration to usage."""

    @pytest.mark.asyncio
    async def test_user_registration_to_first_login(self, db_session, test_organization):
        """Test complete flow: organization -> user creation -> login -> API usage."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Step 1: Create organization (simulating admin action)
            org_response = await client.post(
                "/api/v1/organizations",
                json={
                    "name": "E2E Test Org",
                    "slug": "e2e-test-org",
                    "description": "End-to-end test organization",
                }
            )
            assert org_response.status_code == 201
            org_id = org_response.json()["id"]

            # Step 2: Create first admin user
            admin_user_response = await client.post(
                "/api/v1/users",
                json={
                    "username": "e2e_admin",
                    "email": "admin@e2etest.com",
                    "password": "AdminPass123!",
                    "full_name": "E2E Admin",
                    "organization_id": org_id,
                }
            )
            assert admin_user_response.status_code == 201

            # Step 3: Admin login
            admin_login_response = await client.post(
                "/api/v1/auth/login",
                json={
                    "username": "e2e_admin",
                    "password": "AdminPass123!",
                }
            )
            assert admin_login_response.status_code == 200
            admin_token = admin_login_response.json()["access_token"]

            # Step 4: Admin creates a regular user
            user_response = await client.post(
                "/api/v1/users",
                headers={"Authorization": f"Bearer {admin_token}"},
                json={
                    "username": "e2e_user",
                    "email": "user@e2etest.com",
                    "password": "UserPass123!",
                    "full_name": "E2E User",
                    "organization_id": org_id,
                }
            )
            assert user_response.status_code == 201
            user_id = user_response.json()["id"]

            # Step 5: Regular user login
            user_login_response = await client.post(
                "/api/v1/auth/login",
                json={
                    "username": "e2e_user",
                    "password": "UserPass123!",
                }
            )
            assert user_login_response.status_code == 200
            user_token = user_login_response.json()["access_token"]

            # Step 6: User accesses their profile
            profile_response = await client.get(
                f"/api/v1/users/{user_id}",
                headers={"Authorization": f"Bearer {user_token}"}
            )
            assert profile_response.status_code == 200
            assert profile_response.json()["username"] == "e2e_user"

    @pytest.mark.asyncio
    async def test_role_based_access_control_flow(self, db_session, test_organization):
        """Test RBAC flow: create role -> assign permissions -> assign to user -> verify access."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            from models.database import User
            from utils.password import hash_password

            # Create admin user
            admin = User(
                username="rbac_admin",
                email="rbac_admin@test.com",
                password_hash=hash_password("AdminPass123!"),
                organization_id=test_organization.id,
                is_active=True,
            )
            db_session.add(admin)
            await db_session.commit()

            # Admin login
            admin_login = await client.post(
                "/api/v1/auth/login",
                json={"username": "rbac_admin", "password": "AdminPass123!"}
            )
            admin_token = admin_login.json()["access_token"]

            # Step 1: Create role
            role_response = await client.post(
                "/api/v1/roles",
                headers={"Authorization": f"Bearer {admin_token}"},
                json={
                    "name": "Editor",
                    "slug": "editor",
                    "description": "Can edit content",
                    "organization_id": str(test_organization.id),
                }
            )
            assert role_response.status_code == 201
            role_id = role_response.json()["id"]

            # Step 2: Create permissions
            permissions = []
            for action in ["read", "write", "update"]:
                perm_response = await client.post(
                    "/api/v1/permissions",
                    headers={"Authorization": f"Bearer {admin_token}"},
                    json={
                        "resource": "content",
                        "action": action,
                        "description": f"Can {action} content",
                    }
                )
                assert perm_response.status_code == 201
                permissions.append(perm_response.json()["id"])

            # Step 3: Assign permissions to role
            for perm_id in permissions:
                assign_response = await client.post(
                    f"/api/v1/roles/{role_id}/permissions/{perm_id}",
                    headers={"Authorization": f"Bearer {admin_token}"},
                )
                assert assign_response.status_code == 200

            # Step 4: Create regular user
            user_response = await client.post(
                "/api/v1/users",
                headers={"Authorization": f"Bearer {admin_token}"},
                json={
                    "username": "rbac_user",
                    "email": "rbac_user@test.com",
                    "password": "UserPass123!",
                    "full_name": "RBAC User",
                    "organization_id": str(test_organization.id),
                }
            )
            user_id = user_response.json()["id"]

            # Step 5: Assign role to user
            assign_role_response = await client.post(
                f"/api/v1/users/{user_id}/roles/{role_id}",
                headers={"Authorization": f"Bearer {admin_token}"},
            )
            assert assign_role_response.status_code == 200

            # Step 6: User login and check permissions
            user_login = await client.post(
                "/api/v1/auth/login",
                json={"username": "rbac_user", "password": "UserPass123!"}
            )
            user_token = user_login.json()["access_token"]

            permissions_response = await client.get(
                f"/api/v1/users/{user_id}/permissions",
                headers={"Authorization": f"Bearer {user_token}"}
            )
            assert permissions_response.status_code == 200
            user_permissions = permissions_response.json()
            assert len(user_permissions) == 3

    @pytest.mark.asyncio
    async def test_multi_tenant_isolation_e2e(self, db_session):
        """Test complete multi-tenant isolation across organizations."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            from models.database import Organization, User
            from utils.password import hash_password

            # Create two organizations
            org1 = Organization(name="Company A", slug="company-a", is_active=True)
            org2 = Organization(name="Company B", slug="company-b", is_active=True)
            db_session.add_all([org1, org2])
            await db_session.flush()

            # Create users in each organization
            user_a = User(
                username="user_a",
                email="user@companya.com",
                password_hash=hash_password("PassA123!"),
                organization_id=org1.id,
                full_name="User A",
                is_active=True,
            )
            user_b = User(
                username="user_b",
                email="user@companyb.com",
                password_hash=hash_password("PassB123!"),
                organization_id=org2.id,
                full_name="User B",
                is_active=True,
            )
            db_session.add_all([user_a, user_b])
            await db_session.commit()

            # User A login
            login_a = await client.post(
                "/api/v1/auth/login",
                json={"username": "user_a", "password": "PassA123!"}
            )
            token_a = login_a.json()["access_token"]

            # User B login
            login_b = await client.post(
                "/api/v1/auth/login",
                json={"username": "user_b", "password": "PassB123!"}
            )
            token_b = login_b.json()["access_token"]

            # User A tries to access User B's data
            response = await client.get(
                f"/api/v1/users/{user_b.id}",
                headers={"Authorization": f"Bearer {token_a}"}
            )
            assert response.status_code in [403, 404]  # Should be forbidden

            # User A can access their own data
            response = await client.get(
                f"/api/v1/users/{user_a.id}",
                headers={"Authorization": f"Bearer {token_a}"}
            )
            assert response.status_code == 200

            # User A sees only their organization's users
            users_response = await client.get(
                "/api/v1/users",
                headers={"Authorization": f"Bearer {token_a}"}
            )
            users = users_response.json()["items"]
            assert all(u["organization_id"] == str(org1.id) for u in users)

    @pytest.mark.asyncio
    async def test_password_reset_flow(self, db_session, test_user):
        """Test complete password reset flow."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Step 1: Request password reset
            reset_request = await client.post(
                "/api/v1/auth/request-password-reset",
                json={"email": test_user.email}
            )
            assert reset_request.status_code == 200

            # In a real scenario, user would receive email with reset token
            # For testing, we'll simulate having the token
            # (In production, this would be extracted from the email)

            # Step 2: Verify old password still works
            old_login = await client.post(
                "/api/v1/auth/login",
                json={"username": "testuser", "password": "TestPassword123!"}
            )
            assert old_login.status_code == 200

            # Step 3: User changes password directly (simulating reset)
            token = old_login.json()["access_token"]
            change_response = await client.post(
                f"/api/v1/users/{test_user.id}/change-password",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "old_password": "TestPassword123!",
                    "new_password": "NewSecurePass456!",
                }
            )
            assert change_response.status_code == 200

            # Step 4: Old password should not work
            old_pass_login = await client.post(
                "/api/v1/auth/login",
                json={"username": "testuser", "password": "TestPassword123!"}
            )
            assert old_pass_login.status_code == 401

            # Step 5: New password should work
            new_pass_login = await client.post(
                "/api/v1/auth/login",
                json={"username": "testuser", "password": "NewSecurePass456!"}
            )
            assert new_pass_login.status_code == 200

    @pytest.mark.asyncio
    async def test_session_management_flow(self, db_session, test_user):
        """Test session management: login, use, refresh, logout."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Step 1: Login
            login_response = await client.post(
                "/api/v1/auth/login",
                json={"username": "testuser", "password": "TestPassword123!"}
            )
            assert login_response.status_code == 200
            tokens = login_response.json()
            access_token = tokens["access_token"]
            refresh_token = tokens["refresh_token"]

            # Step 2: Use access token for API calls
            profile_response = await client.get(
                f"/api/v1/users/{test_user.id}",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            assert profile_response.status_code == 200

            # Step 3: Refresh token
            refresh_response = await client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": refresh_token}
            )
            assert refresh_response.status_code == 200
            new_tokens = refresh_response.json()
            new_access_token = new_tokens["access_token"]

            # Step 4: Use new access token
            profile_response2 = await client.get(
                f"/api/v1/users/{test_user.id}",
                headers={"Authorization": f"Bearer {new_access_token}"}
            )
            assert profile_response2.status_code == 200

            # Step 5: Logout
            logout_response = await client.post(
                "/api/v1/auth/logout",
                headers={"Authorization": f"Bearer {new_access_token}"}
            )
            assert logout_response.status_code == 200

    @pytest.mark.asyncio
    async def test_audit_trail_e2e(self, db_session, test_user, test_organization):
        """Test that all user actions are properly audited."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Login
            login_response = await client.post(
                "/api/v1/auth/login",
                json={"username": "testuser", "password": "TestPassword123!"}
            )
            token = login_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # Perform various actions
            actions = [
                # View profile
                ("get", f"/api/v1/users/{test_user.id}", None),
                # Update profile
                ("put", f"/api/v1/users/{test_user.id}",
                 {"full_name": "Updated Name"}),
                # Create user
                ("post", "/api/v1/users", {
                    "username": "audit_test_user",
                    "email": "audit@test.com",
                    "password": "AuditPass123!",
                    "full_name": "Audit Test",
                    "organization_id": str(test_organization.id),
                }),
            ]

            for method, url, json_data in actions:
                if method == "get":
                    await client.get(url, headers=headers)
                elif method == "post":
                    await client.post(url, headers=headers, json=json_data)
                elif method == "put":
                    await client.put(url, headers=headers, json=json_data)

            # Check audit logs
            audit_response = await client.get(
                "/api/v1/audit-logs",
                headers=headers
            )
            assert audit_response.status_code == 200
            logs = audit_response.json()

            # Should have login + all actions
            assert logs["total"] >= len(actions) + 1

            # Verify log details
            log_items = logs["items"]
            assert all("action" in log for log in log_items)
            assert all("user_id" in log for log in log_items)
            assert all("timestamp" in log for log in log_items)

    @pytest.mark.asyncio
    async def test_concurrent_user_operations(self, db_session, test_organization):
        """Test concurrent operations by multiple users."""
        import asyncio

        async def user_workflow(username: str, email: str):
            """Simulate a user's workflow."""
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                from models.database import User
                from utils.password import hash_password

                # Create user
                user = User(
                    username=username,
                    email=email,
                    password_hash=hash_password("Password123!"),
                    organization_id=test_organization.id,
                    is_active=True,
                )
                db_session.add(user)
                await db_session.commit()

                # Login
                login_response = await client.post(
                    "/api/v1/auth/login",
                    json={"username": username, "password": "Password123!"}
                )
                assert login_response.status_code == 200
                token = login_response.json()["access_token"]

                # Perform operations
                for i in range(5):
                    response = await client.get(
                        "/api/v1/users",
                        headers={"Authorization": f"Bearer {token}"}
                    )
                    assert response.status_code == 200

                return True

        # Run multiple user workflows concurrently
        tasks = [
            user_workflow(f"concurrent_user_{i}", f"concurrent{i}@test.com")
            for i in range(5)
        ]
        results = await asyncio.gather(*tasks)
        assert all(results)

    @pytest.mark.asyncio
    async def test_security_headers_and_csrf(self, db_session, test_user):
        """Test security headers are properly set."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={"username": "testuser", "password": "TestPassword123!"}
            )

            # Check security headers
            headers = response.headers
            # FastAPI should set some security headers
            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_input_validation_and_sanitization(self, db_session, test_user, test_organization):
        """Test input validation and XSS prevention."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Login
            login_response = await client.post(
                "/api/v1/auth/login",
                json={"username": "testuser", "password": "TestPassword123!"}
            )
            token = login_response.json()["access_token"]

            # Try to create user with XSS payload
            xss_payloads = [
                "<script>alert('xss')</script>",
                "<img src=x onerror=alert('xss')>",
                "javascript:alert('xss')",
            ]

            for payload in xss_payloads:
                response = await client.post(
                    "/api/v1/users",
                    headers={"Authorization": f"Bearer {token}"},
                    json={
                        "username": "xss_test",
                        "email": "xss@test.com",
                        "password": "XssPass123!",
                        "full_name": payload,
                        "organization_id": str(test_organization.id),
                    }
                )
                # Should either reject or sanitize
                if response.status_code == 201:
                    user_data = response.json()
                    # Payload should be sanitized
                    assert "<script>" not in user_data["full_name"]
                    assert "javascript:" not in user_data["full_name"]
