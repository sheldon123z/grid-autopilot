"""
Integration tests for health check endpoints.

Tests the health check infrastructure across all Grid AutoPilot services.
"""

import time
import pytest
from typing import Dict, Any
from datetime import datetime
import sys
from pathlib import Path

# Add shared modules to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "shared"))

from health.health_check import HealthChecker, CheckStatus


class TestHealthEndpoints:
    """Test suite for health check endpoints."""

    def test_health_checker_initialization(self):
        """Test HealthChecker initialization."""
        checker = HealthChecker(
            service_name="test-service",
            version="1.0.0"
        )

        assert checker.service_name == "test-service"
        assert checker.version == "1.0.0"
        assert len(checker._checks) == 0

    def test_add_health_check(self):
        """Test adding a health check."""
        checker = HealthChecker("test-service", "1.0.0")

        def test_check() -> tuple[bool, str]:
            return True, "OK"

        checker.add_check(
            name="test_component",
            check_fn=test_check,
            timeout=5.0,
            required_for_readiness=True
        )

        assert "test_component" in checker._checks
        assert checker._check_configs["test_component"]["required_for_readiness"] is True
        assert checker._check_configs["test_component"]["timeout"] == 5.0

    def test_liveness_probe(self):
        """Test liveness probe endpoint."""
        checker = HealthChecker("test-service", "1.0.0")

        result = checker.liveness()

        assert result["status"] == "alive"
        assert result["service"] == "test-service"
        assert "timestamp" in result

    def test_readiness_probe_all_checks_pass(self):
        """Test readiness probe when all checks pass."""
        checker = HealthChecker("test-service", "1.0.0")

        def check_pass() -> tuple[bool, str]:
            return True, "OK"

        checker.add_check("component1", check_pass, required_for_readiness=True)
        checker.add_check("component2", check_pass, required_for_readiness=True)

        result = checker.readiness()

        assert result["status"] == "ready"
        assert result["service"] == "test-service"
        assert "timestamp" in result

    def test_readiness_probe_required_check_fails(self):
        """Test readiness probe when required check fails."""
        checker = HealthChecker("test-service", "1.0.0")

        def check_pass() -> tuple[bool, str]:
            return True, "OK"

        def check_fail() -> tuple[bool, str]:
            return False, "Component unavailable"

        checker.add_check("component1", check_pass, required_for_readiness=True)
        checker.add_check("component2", check_fail, required_for_readiness=True)

        result = checker.readiness()

        assert result["status"] == "not_ready"
        assert result["service"] == "test-service"

    def test_readiness_probe_optional_check_fails(self):
        """Test readiness probe when optional check fails (should still be ready)."""
        checker = HealthChecker("test-service", "1.0.0")

        def check_pass() -> tuple[bool, str]:
            return True, "OK"

        def check_fail() -> tuple[bool, str]:
            return False, "Optional component unavailable"

        checker.add_check("required", check_pass, required_for_readiness=True)
        checker.add_check("optional", check_fail, required_for_readiness=False)

        result = checker.readiness()

        # Should be ready because only optional check failed
        assert result["status"] == "ready"

    def test_health_detailed_all_checks(self):
        """Test detailed health endpoint."""
        checker = HealthChecker("test-service", "1.0.0")

        def check_pass() -> tuple[bool, str]:
            return True, "OK"

        def check_fail() -> tuple[bool, str]:
            return False, "Component failed"

        checker.add_check("component1", check_pass, timeout=2.0)
        checker.add_check("component2", check_fail, timeout=2.0)

        result = checker.health()

        assert result["service"] == "test-service"
        assert result["version"] == "1.0.0"
        assert "timestamp" in result
        assert "checks" in result
        assert len(result["checks"]) == 2

        # Verify check results
        checks = {check["name"]: check for check in result["checks"]}
        assert checks["component1"]["status"] == "pass"
        assert checks["component1"]["message"] == "OK"
        assert checks["component2"]["status"] == "fail"
        assert checks["component2"]["message"] == "Component failed"

    def test_health_check_error_handling(self):
        """Test health check error handling."""
        checker = HealthChecker("test-service", "1.0.0")

        def error_check() -> tuple[bool, str]:
            raise ValueError("Simulated error")

        checker.add_check("error_component", error_check)

        result = checker.health()

        checks = {check["name"]: check for check in result["checks"]}
        assert checks["error_component"]["status"] == "fail"
        assert "error" in checks["error_component"]["message"].lower() or "simulated" in checks["error_component"]["message"].lower()

    def test_health_check_caching(self):
        """Test health check result caching."""
        checker = HealthChecker("test-service", "1.0.0")

        call_count = 0

        def counting_check() -> tuple[bool, str]:
            nonlocal call_count
            call_count += 1
            return True, f"Call {call_count}"

        checker.add_check("cached_component", counting_check)

        # First call - should execute
        result1 = checker.health(force_refresh=True, cache_ttl=5.0)
        assert call_count == 1

        # Second call within TTL - should use cache
        result2 = checker.health(force_refresh=False, cache_ttl=5.0)
        assert call_count == 1  # Not incremented

        # Wait for cache to expire
        time.sleep(0.1)

        # Force refresh - should execute again
        result3 = checker.health(force_refresh=True, cache_ttl=0.05)
        assert call_count == 2


class TestHealthEndpointIntegration:
    """Integration tests for actual service health endpoints."""

    # Service configurations for testing
    SERVICES = [
        {"name": "isdp-llm-engine", "port": 8000, "checks": ["inference_service", "prompt_manager"]},
        {"name": "isdp-retrieval", "port": 8001, "checks": ["milvus", "embedding_generator"]},
        {"name": "gmcp-data-ingestion", "port": 9000, "checks": ["normalizer", "quality_checker"]},
        {"name": "fcds-alarm-fusion", "port": 7000, "checks": ["processor", "correlator"]},
    ]

    @pytest.mark.skip(reason="Requires running services")
    def test_liveness_endpoint_format(self):
        """Test liveness endpoint response format (requires running service)."""
        import requests

        service = self.SERVICES[0]  # Test with one service
        url = f"http://localhost:{service['port']}/health/live"

        try:
            response = requests.get(url, timeout=2)
            assert response.status_code == 200

            data = response.json()
            assert data["status"] == "alive"
            assert data["service"] == service["name"]
            assert "version" in data
            assert "timestamp" in data
        except requests.exceptions.RequestException:
            pytest.skip(f"Service {service['name']} not running")

    @pytest.mark.skip(reason="Requires running services")
    def test_readiness_endpoint_format(self):
        """Test readiness endpoint response format (requires running service)."""
        import requests

        service = self.SERVICES[0]
        url = f"http://localhost:{service['port']}/health/ready"

        try:
            response = requests.get(url, timeout=2)
            # May be 200 (ready) or 503 (not ready)
            assert response.status_code in [200, 503]

            data = response.json()
            assert data["status"] in ["ready", "not_ready"]
            assert data["service"] == service["name"]
            assert "timestamp" in data
        except requests.exceptions.RequestException:
            pytest.skip(f"Service {service['name']} not running")

    @pytest.mark.skip(reason="Requires running services")
    def test_health_endpoint_format(self):
        """Test detailed health endpoint response format (requires running service)."""
        import requests

        service = self.SERVICES[0]
        url = f"http://localhost:{service['port']}/health"

        try:
            response = requests.get(url, timeout=2)
            assert response.status_code == 200

            data = response.json()
            assert data["service"] == service["name"]
            assert "version" in data
            assert "timestamp" in data
            assert "checks" in data
            assert isinstance(data["checks"], list)

            # Verify check structure
            if len(data["checks"]) > 0:
                check = data["checks"][0]
                assert "name" in check
                assert "healthy" in check
                assert "message" in check
                assert "last_check_time" in check
        except requests.exceptions.RequestException:
            pytest.skip(f"Service {service['name']} not running")

    @pytest.mark.skip(reason="Requires running services")
    def test_all_services_liveness(self):
        """Test liveness for all configured services (requires running services)."""
        import requests

        results = []
        for service in self.SERVICES:
            url = f"http://localhost:{service['port']}/health/live"
            try:
                response = requests.get(url, timeout=2)
                results.append({
                    "service": service["name"],
                    "alive": response.status_code == 200,
                    "response": response.json() if response.status_code == 200 else None
                })
            except requests.exceptions.RequestException:
                results.append({
                    "service": service["name"],
                    "alive": False,
                    "error": "Connection failed"
                })

        # At least log results even if services aren't running
        for result in results:
            print(f"Service: {result['service']}, Alive: {result['alive']}")

        # Skip test if no services are running
        if not any(r["alive"] for r in results):
            pytest.skip("No services running")


class TestKubernetesProbeCompatibility:
    """Test Kubernetes probe compatibility."""

    def test_liveness_probe_fast_response(self):
        """Test that liveness probe responds quickly (< 100ms)."""
        checker = HealthChecker("test-service", "1.0.0")

        start = time.time()
        result = checker.liveness()
        elapsed = (time.time() - start) * 1000  # Convert to ms

        assert result["status"] == "alive"
        assert elapsed < 100, f"Liveness probe took {elapsed:.2f}ms (should be < 100ms)"

    def test_health_probe_status_codes(self):
        """Test that health probes return appropriate status codes."""
        checker = HealthChecker("test-service", "1.0.0")

        # Liveness always returns success (as long as service is running)
        liveness = checker.liveness()
        assert liveness["status"] == "alive"

        # Readiness returns ready/not_ready based on checks
        def failing_check() -> tuple[bool, str]:
            return False, "Not ready"

        checker.add_check("test", failing_check, required_for_readiness=True)
        readiness = checker.readiness()
        assert readiness["status"] == "not_ready"


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "-s"])
