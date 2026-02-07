"""
Performance benchmarks for security modules.

Measures:
- validate_storage_path() throughput
- RateLimiter.check() under high concurrency
- JWT token create + verify round-trip latency
"""

import asyncio
import os
import time

import pytest

from shared.security.input_validation import (
    sanitize_filename,
    validate_storage_path,
    validate_string_input,
)
from shared.security.rate_limiter import RateLimitConfig, RateLimiter


# ===========================================================================
# Input validation benchmarks
# ===========================================================================


class TestValidateStoragePathBenchmarks:
    """Benchmark path validation throughput."""

    @pytest.fixture
    def base_dir(self, tmp_path):
        return str(tmp_path)

    def test_valid_path_throughput(self, base_dir, benchmark):
        """Benchmark validate_storage_path with valid paths."""
        benchmark(validate_storage_path, "uploads/user/report.pdf", base_dir)

    def test_valid_path_throughput_manual(self, base_dir):
        """Manual throughput: validate_storage_path."""
        iterations = 50000
        start = time.perf_counter()
        for _ in range(iterations):
            validate_storage_path("uploads/user/report.pdf", base_dir)
        elapsed = time.perf_counter() - start

        throughput = iterations / elapsed
        per_call_us = (elapsed / iterations) * 1_000_000

        # Path.resolve() involves syscalls; realistic target is > 10k/s
        assert throughput > 10_000, (
            f"validate_storage_path throughput {throughput:.0f}/s < 10k/s"
        )

    def test_traversal_rejection_speed(self, base_dir):
        """Path traversal rejection should not be slower than valid paths."""
        iterations = 10000
        start = time.perf_counter()
        for _ in range(iterations):
            try:
                validate_storage_path("../../etc/passwd", base_dir)
            except ValueError:
                pass
        elapsed_ms = (time.perf_counter() - start) * 1000
        per_call = elapsed_ms / iterations

        # Rejection includes Path.resolve() + logging; allow 0.5ms
        assert per_call < 0.5, (
            f"Traversal rejection {per_call:.4f}ms > 0.5ms"
        )


class TestSanitizeFilenameBenchmarks:
    """Benchmark filename sanitization."""

    def test_normal_filename(self, benchmark):
        benchmark(sanitize_filename, "monthly_report_2026-01.pdf")

    def test_malicious_filename(self, benchmark):
        benchmark(sanitize_filename, "../../../etc/passwd\x00.txt")

    def test_unicode_filename(self, benchmark):
        benchmark(sanitize_filename, "\uff41\uff42\uff43_report.pdf")

    def test_throughput(self):
        """Manual throughput test for sanitize_filename."""
        iterations = 50000
        start = time.perf_counter()
        for _ in range(iterations):
            sanitize_filename("user_upload_report_2026.pdf")
        elapsed = time.perf_counter() - start
        throughput = iterations / elapsed

        assert throughput > 100_000, (
            f"sanitize_filename throughput {throughput:.0f}/s < 100k/s"
        )


class TestValidateStringInputBenchmarks:
    """Benchmark string input validation."""

    def test_short_string(self, benchmark):
        benchmark(validate_string_input, "hello world", "field")

    def test_long_string_with_html(self, benchmark):
        html_content = "<script>alert(1)</script>" + "x" * 500
        benchmark(validate_string_input, html_content, "content")

    def test_pattern_matching(self, benchmark):
        benchmark(
            validate_string_input,
            "abc123def456",
            "code",
            pattern=r"^[a-z0-9]+$",
        )


# ===========================================================================
# Rate limiter benchmarks
# ===========================================================================


class TestRateLimiterBenchmarks:
    """Benchmark RateLimiter under load."""

    @pytest.fixture
    def limiter(self):
        return RateLimiter(limits={
            "bench": RateLimitConfig(name="bench", max_requests=10000, window_seconds=60),
        })

    @pytest.mark.asyncio
    async def test_check_latency_single_user(self, limiter):
        """Single-user check latency."""
        iterations = 5000
        start = time.perf_counter()
        for _ in range(iterations):
            await limiter.check("bench", "user-1")
        elapsed_ms = (time.perf_counter() - start) * 1000
        per_call = elapsed_ms / iterations

        assert per_call < 0.1, (
            f"RateLimiter.check single user {per_call:.4f}ms > 0.1ms"
        )

    @pytest.mark.asyncio
    async def test_check_latency_many_users(self, limiter):
        """Many-user check latency (tests dict scaling)."""
        # Pre-populate with 100 users
        for i in range(100):
            await limiter.check("bench", f"user-{i}")

        iterations = 5000
        start = time.perf_counter()
        for i in range(iterations):
            await limiter.check("bench", f"user-{i % 100}")
        elapsed_ms = (time.perf_counter() - start) * 1000
        per_call = elapsed_ms / iterations

        assert per_call < 0.2, (
            f"RateLimiter.check 100 users {per_call:.4f}ms > 0.2ms"
        )

    @pytest.mark.asyncio
    async def test_concurrent_check_latency(self, limiter):
        """Concurrent check latency with asyncio.Lock contention."""
        async def batch():
            tasks = [limiter.check("bench", f"user-{i}") for i in range(50)]
            await asyncio.gather(*tasks)

        iterations = 100
        start = time.perf_counter()
        for _ in range(iterations):
            await batch()
        elapsed_ms = (time.perf_counter() - start) * 1000
        per_batch = elapsed_ms / iterations

        # 50 concurrent checks per batch should complete quickly
        assert per_batch < 10.0, (
            f"50-concurrent batch {per_batch:.2f}ms > 10ms"
        )

    @pytest.mark.asyncio
    async def test_check_with_expired_cleanup(self):
        """Check performance when entries need expiration."""
        limiter = RateLimiter(limits={
            "bench": RateLimitConfig(name="bench", max_requests=100000, window_seconds=1),
        })

        # Fill with entries
        for i in range(200):
            await limiter.check("bench", f"user-{i}")

        # Wait for expiration
        await asyncio.sleep(1.1)

        # Measure check with expired entries
        iterations = 1000
        start = time.perf_counter()
        for _ in range(iterations):
            await limiter.check("bench", "new-user")
        elapsed_ms = (time.perf_counter() - start) * 1000
        per_call = elapsed_ms / iterations

        assert per_call < 0.5, (
            f"Check with expired entries {per_call:.4f}ms > 0.5ms"
        )


# ===========================================================================
# JWT benchmarks
# ===========================================================================


class TestJWTBenchmarks:
    """Benchmark JWT token creation and verification."""

    @pytest.fixture
    def jwt_auth(self):
        from auth.jwt_auth import JWTAuth, JWTConfig
        config = JWTConfig(secret_key="benchmark-secret-key-32chars-long!")
        return JWTAuth(config)

    def test_create_access_token_speed(self, jwt_auth, benchmark):
        """Benchmark access token creation."""
        benchmark(
            jwt_auth.create_access_token,
            user_id="user-bench-001",
            username="benchuser",
            roles=["operator"],
            permissions=["alarm:read", "topology:read"],
        )

    def test_verify_token_speed(self, jwt_auth, benchmark):
        """Benchmark token verification."""
        token = jwt_auth.create_access_token(
            user_id="user-bench-001",
            username="benchuser",
            roles=["operator"],
            permissions=["alarm:read", "topology:read"],
        )
        benchmark(jwt_auth.verify_token, token)

    def test_create_verify_roundtrip_latency(self, jwt_auth):
        """Create + verify round-trip should be < 5ms."""
        iterations = 1000
        start = time.perf_counter()
        for _ in range(iterations):
            token = jwt_auth.create_access_token(
                user_id="user-bench-001",
                username="benchuser",
                roles=["operator"],
                permissions=["alarm:read"],
            )
            jwt_auth.verify_token(token)
        elapsed_ms = (time.perf_counter() - start) * 1000
        per_call = elapsed_ms / iterations

        assert per_call < 5.0, (
            f"JWT create+verify {per_call:.3f}ms > 5ms target"
        )

    def test_verify_token_throughput(self, jwt_auth):
        """Token verification throughput."""
        token = jwt_auth.create_access_token(
            user_id="user-bench-001",
            username="benchuser",
        )

        iterations = 10000
        start = time.perf_counter()
        for _ in range(iterations):
            jwt_auth.verify_token(token)
        elapsed = time.perf_counter() - start
        throughput = iterations / elapsed

        # Should verify > 5000 tokens/second
        assert throughput > 5000, (
            f"JWT verify throughput {throughput:.0f}/s < 5000/s"
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--benchmark-enable"])
