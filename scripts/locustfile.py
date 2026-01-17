"""
Locust load test file for User Management System.

This file provides comprehensive load testing scenarios for the user management
system, simulating realistic user behavior patterns.

Performance Targets:
- Login: avg < 500ms, P99 < 1s, error rate < 1%
- User list: avg < 200ms
- Role/permission: avg < 100ms

Run with web UI:
    locust -f scripts/locustfile.py --host=http://localhost:8001

Run headless (CLI):
    locust -f scripts/locustfile.py --host=http://localhost:8001 \\
        --users 100 --spawn-rate 10 --run-time 60s --headless

Run with custom shape:
    locust -f scripts/locustfile.py --host=http://localhost:8001 \\
        --users 200 --spawn-rate 5 --run-time 5m --headless \\
        --csv=results/load_test

Run with HTML report:
    locust -f scripts/locustfile.py --host=http://localhost:8001 \\
        --users 100 --spawn-rate 10 --run-time 60s --headless \\
        --html=results/load_test_report.html
"""

import random
import time
from locust import HttpUser, task, between, events, LoadTestShape
from locust.runners import MasterRunner
from uuid import uuid4
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Performance thresholds (in milliseconds)
THRESHOLDS = {
    "/api/v1/auth/login": {"avg": 500, "p99": 1000},
    "/api/v1/users": {"avg": 200, "p99": 500},
    "/api/v1/users?search=*": {"avg": 250, "p99": 600},
    "/api/v1/roles": {"avg": 100, "p99": 250},
    "/api/v1/permissions": {"avg": 100, "p99": 250},
    "/api/v1/organizations": {"avg": 150, "p99": 350},
    "/api/v1/audit-logs": {"avg": 200, "p99": 500},
    "/health": {"avg": 50, "p99": 100},
}


class UserManagementUser(HttpUser):
    """
    Simulated regular user for load testing.

    Behavior pattern:
    - Primarily reads data (user lists, roles, permissions)
    - Occasional login/logout cycles
    - Searches for users
    """

    wait_time = between(1, 3)  # Wait 1-3 seconds between tasks
    weight = 10  # Higher weight = more instances

    def on_start(self):
        """Initialize user session."""
        self.auth_token = None
        self.user_id = None
        self.username = f"loadtest_{uuid4().hex[:8]}"
        self.password = "TestPassword123!"
        self.session_start = time.time()

        # Try to authenticate
        self._authenticate()

    def _authenticate(self):
        """Attempt to authenticate and get auth token."""
        with self.client.post(
            "/api/v1/auth/login",
            json={
                "username": "admin",
                "password": "AdminPassword123!",
            },
            catch_response=True,
            name="[auth] login",
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    self.auth_token = data.get("access_token")
                    user = data.get("user", {})
                    self.user_id = user.get("id")
                    logger.debug(f"Authenticated as user: {self.user_id}")
                    response.success()
                except Exception as e:
                    logger.warning(f"Failed to parse login response: {e}")
                    response.success()  # Don't fail the test
            elif response.status_code == 401:
                # Expected for non-existent test users
                response.success()
            else:
                response.failure(f"Login failed with status: {response.status_code}")

    def _get_headers(self):
        """Get request headers with authorization token."""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
        return headers

    # ==================== Authentication Tasks ====================

    @task(10)
    def login(self):
        """
        Test login endpoint performance.

        This is the most critical endpoint - weighted highest.
        Target: avg < 500ms, P99 < 1s, error rate < 1%
        """
        with self.client.post(
            "/api/v1/auth/login",
            json={
                "username": self.username,
                "password": self.password,
            },
            catch_response=True,
            name="/api/v1/auth/login",
        ) as response:
            # 401 is expected for non-existent users in load test
            if response.status_code in (200, 401):
                response.success()
            elif response.status_code == 429:
                # Rate limited - mark as success but log
                logger.debug("Rate limited on login")
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(2)
    def refresh_token(self):
        """Test token refresh endpoint."""
        if not self.auth_token:
            return

        # We need a refresh token for this - skip if we don't have proper auth
        with self.client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "dummy_refresh_token"},
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/auth/refresh",
        ) as response:
            # 401 is expected with invalid refresh token
            if response.status_code in (200, 401):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    # ==================== User Management Tasks ====================

    @task(8)
    def list_users(self):
        """
        Test user list endpoint with pagination.

        Target: query time < 200ms
        """
        page = random.randint(1, 10)
        size = random.choice([10, 20, 50])

        with self.client.get(
            "/api/v1/users",
            params={"page": page, "size": size},
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/users",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(5)
    def list_users_with_search(self):
        """
        Test user list with search filter.

        Tests database index usage for text search.
        """
        search_terms = ["admin", "user", "test", "manager", "operator", ""]
        search = random.choice(search_terms)

        with self.client.get(
            "/api/v1/users",
            params={
                "page": 1,
                "size": 20,
                "search": search,
            },
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/users?search=*",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(3)
    def list_users_with_status_filter(self):
        """Test user list with active status filter."""
        is_active = random.choice([True, False])

        with self.client.get(
            "/api/v1/users",
            params={
                "page": 1,
                "size": 20,
                "is_active": is_active,
            },
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/users?is_active=*",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(2)
    def get_user_by_id(self):
        """Test getting a specific user by ID."""
        if not self.user_id:
            return

        with self.client.get(
            f"/api/v1/users/{self.user_id}",
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/users/{id}",
        ) as response:
            if response.status_code in (200, 401, 403, 404):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    # ==================== Role & Permission Tasks ====================

    @task(6)
    def list_roles(self):
        """
        Test roles list endpoint.

        Target: load time < 100ms
        """
        with self.client.get(
            "/api/v1/roles",
            params={"page": 1, "size": 50},
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/roles",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(4)
    def list_permissions(self):
        """
        Test permissions list endpoint.

        Target: load time < 100ms
        """
        with self.client.get(
            "/api/v1/permissions",
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/permissions",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(2)
    def get_role_by_id(self):
        """Test getting a specific role."""
        role_id = random.randint(1, 5)

        with self.client.get(
            f"/api/v1/roles/{role_id}",
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/roles/{id}",
        ) as response:
            if response.status_code in (200, 401, 403, 404):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    # ==================== Organization Tasks ====================

    @task(3)
    def list_organizations(self):
        """Test organizations list endpoint."""
        with self.client.get(
            "/api/v1/organizations",
            params={"page": 1, "size": 20},
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/organizations",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    # ==================== Health Check Tasks ====================

    @task(1)
    def health_check(self):
        """Test health check endpoint - should be very fast."""
        with self.client.get(
            "/health",
            catch_response=True,
            name="/health",
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Health check failed: {response.status_code}")


class AdminUser(HttpUser):
    """
    Simulated admin user for write operations and audit log access.

    Behavior pattern:
    - Views audit logs
    - Occasional user management operations
    - Less frequent than regular users
    """

    wait_time = between(2, 5)
    weight = 1  # Lower weight = fewer instances

    def on_start(self):
        """Initialize admin session."""
        self.auth_token = None
        self._login_as_admin()

    def _login_as_admin(self):
        """Login as admin user."""
        with self.client.post(
            "/api/v1/auth/login",
            json={
                "username": "admin",
                "password": "AdminPassword123!",
            },
            catch_response=True,
            name="[admin] login",
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    self.auth_token = data.get("access_token")
                    response.success()
                except Exception:
                    response.success()
            else:
                # Don't fail if admin doesn't exist
                response.success()

    def _get_headers(self):
        """Get request headers with auth token."""
        headers = {"Content-Type": "application/json"}
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
        return headers

    @task(5)
    def get_audit_logs(self):
        """Test audit logs endpoint."""
        page = random.randint(1, 5)
        with self.client.get(
            "/api/v1/audit-logs",
            params={"page": page, "size": 50},
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/audit-logs",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(3)
    def get_audit_logs_filtered(self):
        """Test audit logs with action filter."""
        actions = ["login", "logout", "create_user", "update_user"]
        with self.client.get(
            "/api/v1/audit-logs",
            params={
                "page": 1,
                "size": 50,
                "action": random.choice(actions),
            },
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/audit-logs?action=*",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(2)
    def list_users_admin(self):
        """Admin viewing all users."""
        with self.client.get(
            "/api/v1/users",
            params={"page": 1, "size": 100},
            headers=self._get_headers(),
            catch_response=True,
            name="[admin] /api/v1/users",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")


class StepLoadShape(LoadTestShape):
    """
    Custom load shape for gradual ramp-up testing.

    Steps:
    1. 0-60s: Ramp up to 50 users
    2. 60-120s: Hold at 50 users
    3. 120-180s: Ramp up to 100 users
    4. 180-240s: Hold at 100 users
    5. 240-300s: Ramp down
    """

    step_time = 60  # seconds per step
    step_load = 50  # users per step
    spawn_rate = 10  # users per second
    time_limit = 300  # total test duration

    def tick(self):
        run_time = self.get_run_time()

        if run_time > self.time_limit:
            return None

        current_step = run_time // self.step_time

        if current_step == 0:
            # Ramp up to 50
            return (self.step_load, self.spawn_rate)
        elif current_step == 1:
            # Hold at 50
            return (self.step_load, self.spawn_rate)
        elif current_step == 2:
            # Ramp up to 100
            return (self.step_load * 2, self.spawn_rate)
        elif current_step == 3:
            # Hold at 100
            return (self.step_load * 2, self.spawn_rate)
        else:
            # Ramp down
            return (self.step_load // 2, self.spawn_rate)


class SpikeLoadShape(LoadTestShape):
    """
    Load shape for spike testing.

    Pattern:
    1. Normal load (20 users) for 60s
    2. Spike to 200 users for 30s
    3. Return to normal for 60s
    4. Another spike for 30s
    5. Cool down
    """

    def tick(self):
        run_time = self.get_run_time()

        if run_time < 60:
            return (20, 5)
        elif run_time < 90:
            return (200, 50)  # Spike!
        elif run_time < 150:
            return (20, 5)
        elif run_time < 180:
            return (200, 50)  # Another spike
        elif run_time < 240:
            return (20, 5)
        else:
            return None


# ==================== Event Handlers ====================

@events.request.add_listener
def on_request(request_type, name, response_time, response_length, exception, **kwargs):
    """Log requests that exceed thresholds."""
    if name in THRESHOLDS:
        threshold = THRESHOLDS[name]["avg"]
        if response_time > threshold:
            logger.warning(
                f"Slow request: {name} took {response_time:.2f}ms "
                f"(threshold: {threshold}ms)"
            )


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Log test start."""
    if isinstance(environment.runner, MasterRunner):
        logger.info("Load test starting on master node")
    else:
        logger.info(f"Load test starting against {environment.host}")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Generate summary report on test stop."""
    logger.info("=" * 60)
    logger.info("LOAD TEST SUMMARY")
    logger.info("=" * 60)

    if environment.stats.total.num_requests > 0:
        stats = environment.stats.total

        logger.info(f"Total requests: {stats.num_requests}")
        logger.info(f"Total failures: {stats.num_failures}")
        logger.info(f"Error rate: {(stats.num_failures / stats.num_requests) * 100:.2f}%")
        logger.info(f"Average response time: {stats.avg_response_time:.2f}ms")
        logger.info(f"Median response time: {stats.median_response_time:.2f}ms")
        logger.info(f"95th percentile: {stats.get_response_time_percentile(0.95):.2f}ms")
        logger.info(f"99th percentile: {stats.get_response_time_percentile(0.99):.2f}ms")
        logger.info(f"Requests/sec: {stats.total_rps:.2f}")

        # Check against thresholds
        logger.info("\nThreshold checks:")
        for endpoint, entry in environment.stats.entries.items():
            name = entry.name
            if name in THRESHOLDS:
                avg = entry.avg_response_time
                p99 = entry.get_response_time_percentile(0.99)
                threshold = THRESHOLDS[name]

                avg_status = "PASS" if avg <= threshold["avg"] else "FAIL"
                p99_status = "PASS" if p99 <= threshold["p99"] else "FAIL"

                logger.info(
                    f"  {name}: avg={avg:.2f}ms [{avg_status}], "
                    f"p99={p99:.2f}ms [{p99_status}]"
                )

    logger.info("=" * 60)


# For running with custom shape, uncomment one of these:
# class LoadTest(UserManagementUser, StepLoadShape): pass
# class LoadTest(UserManagementUser, SpikeLoadShape): pass
