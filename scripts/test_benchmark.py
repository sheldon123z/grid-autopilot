"""
Pytest benchmark tests for User Management System.

This module provides microbenchmarks for critical code paths including:
- Password hashing and verification
- JWT token creation and validation
- Schema validation
- Database query performance (when database is available)

Performance Baselines:
- Password hash: < 200ms (bcrypt is intentionally slow for security)
- Password verify: < 200ms
- JWT create: < 5ms
- JWT decode: < 2ms
- Schema validation: < 1ms

Run benchmarks:
    pytest scripts/test_benchmark.py -v --benchmark-autosave

Compare with previous runs:
    pytest scripts/test_benchmark.py -v --benchmark-compare

Generate JSON report:
    pytest scripts/test_benchmark.py -v --benchmark-json=benchmark_results.json

Run specific benchmark:
    pytest scripts/test_benchmark.py -v -k "password"
"""

import asyncio
import os
import sys
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import pytest

# Add project paths
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "services" / "user-management"))

# Set test environment
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test_benchmark.db")


# Performance baselines (in milliseconds)
BASELINES = {
    "password_hash": 300,  # ms - bcrypt is intentionally slow (12 rounds)
    "password_verify": 300,  # ms - same as hash
    "password_validate": 1,  # ms - string validation only
    "jwt_create_access": 5,  # ms
    "jwt_create_refresh": 5,  # ms
    "jwt_decode": 2,  # ms
    "jwt_verify_type": 0.5,  # ms
    "schema_user_create": 1,  # ms
    "schema_user_response": 1,  # ms
    "schema_login_request": 0.5,  # ms
    "schema_login_response": 2,  # ms
    "uuid_generation": 0.1,  # ms
}


# =============================================================================
# Password Benchmarks
# =============================================================================


class TestPasswordBenchmarks:
    """Benchmark password hashing and verification functions."""

    def test_password_hash_performance(self, benchmark):
        """
        Benchmark password hashing with bcrypt.

        Note: bcrypt is intentionally slow for security.
        12 rounds should take ~200-300ms.
        """
        from utils.password import hash_password

        # Warm up
        hash_password("warmup")

        result = benchmark(hash_password, "TestPassword123!")

        assert result is not None
        assert len(result) > 0

        # Verify result looks like a bcrypt hash
        assert result.startswith("$2")

        # Check performance baseline
        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            print(f"\nPassword hash average: {avg_ms:.2f}ms")

    def test_password_verify_correct_performance(self, benchmark):
        """Benchmark password verification with correct password."""
        from utils.password import hash_password, verify_password

        # Pre-compute hash
        password = "TestPassword123!"
        password_hash = hash_password(password)

        result = benchmark(verify_password, password, password_hash)

        assert result is True

        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            print(f"\nPassword verify (correct) average: {avg_ms:.2f}ms")

    def test_password_verify_incorrect_performance(self, benchmark):
        """Benchmark password verification with incorrect password."""
        from utils.password import hash_password, verify_password

        # Pre-compute hash
        correct_password = "TestPassword123!"
        wrong_password = "WrongPassword456!"
        password_hash = hash_password(correct_password)

        result = benchmark(verify_password, wrong_password, password_hash)

        assert result is False

    def test_password_strength_validation_valid(self, benchmark):
        """Benchmark password strength validation with valid password."""
        from utils.password import validate_password_strength

        password = "TestPassword123!"

        is_valid, errors = benchmark(validate_password_strength, password)

        assert is_valid is True
        assert len(errors) == 0

        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            assert (
                avg_ms < BASELINES["password_validate"]
            ), f"Password validation took {avg_ms:.2f}ms, expected < {BASELINES['password_validate']}ms"

    def test_password_strength_validation_invalid(self, benchmark):
        """Benchmark password strength validation with invalid password."""
        from utils.password import validate_password_strength

        password = "weak"  # Too short, missing requirements

        is_valid, errors = benchmark(validate_password_strength, password)

        assert is_valid is False
        assert len(errors) > 0


# =============================================================================
# JWT Benchmarks
# =============================================================================


class TestJWTBenchmarks:
    """Benchmark JWT token operations."""

    def test_jwt_create_access_token(self, benchmark):
        """Benchmark access token creation."""
        from utils.jwt import create_access_token

        user_id = uuid4()

        result = benchmark(
            create_access_token,
            user_id=user_id,
            username="testuser",
            email="test@example.com",
            roles=["admin", "user", "operator"],
            permissions=["users:read", "users:write", "roles:read"],
            organization_id=1,
        )

        # create_access_token returns (token, jti) tuple
        assert result is not None
        assert isinstance(result, tuple)
        assert len(result) == 2

        token, jti = result
        assert token is not None
        assert jti is not None

        # Verify it's a JWT (3 parts separated by dots)
        parts = token.split(".")
        assert len(parts) == 3

        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            print(f"\nJWT create access token average: {avg_ms:.2f}ms")
            assert (
                avg_ms < BASELINES["jwt_create_access"]
            ), f"JWT creation took {avg_ms:.2f}ms, expected < {BASELINES['jwt_create_access']}ms"

    def test_jwt_create_refresh_token(self, benchmark):
        """Benchmark refresh token creation."""
        from utils.jwt import create_refresh_token

        user_id = uuid4()

        result = benchmark(
            create_refresh_token,
            user_id=user_id,
            organization_id=1,
        )

        # create_refresh_token returns (token, jti) tuple
        assert result is not None
        assert isinstance(result, tuple)
        assert len(result) == 2

        token, jti = result
        assert token is not None
        assert jti is not None

        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            assert (
                avg_ms < BASELINES["jwt_create_refresh"]
            ), f"Refresh token creation took {avg_ms:.2f}ms"

    def test_jwt_decode_token(self, benchmark):
        """Benchmark token decoding."""
        from utils.jwt import create_access_token, decode_token

        # Pre-create token (returns tuple)
        user_id = uuid4()
        token, _ = create_access_token(
            user_id=user_id,
            username="testuser",
            email="test@example.com",
            roles=["admin"],
            permissions=["read"],
            organization_id=1,
        )

        result = benchmark(decode_token, token)

        assert result is not None
        assert "sub" in result
        assert result["username"] == "testuser"

        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            print(f"\nJWT decode average: {avg_ms:.2f}ms")
            assert (
                avg_ms < BASELINES["jwt_decode"]
            ), f"JWT decode took {avg_ms:.2f}ms, expected < {BASELINES['jwt_decode']}ms"

    def test_jwt_verify_token_type(self, benchmark):
        """Benchmark token type verification."""
        from utils.jwt import (create_access_token, decode_token,
                               verify_token_type)

        # Pre-create and decode token (create_access_token returns tuple)
        user_id = uuid4()
        token, _ = create_access_token(
            user_id=user_id,
            username="testuser",
            email="test@example.com",
            roles=["admin"],
            permissions=["read"],
            organization_id=1,
        )
        payload = decode_token(token)

        result = benchmark(verify_token_type, payload, "access")

        assert result is True


# =============================================================================
# Schema Validation Benchmarks
# =============================================================================


class TestSchemaBenchmarks:
    """Benchmark Pydantic schema validation."""

    def test_user_create_schema_valid(self, benchmark):
        """Benchmark UserCreate schema validation with valid data."""
        from models.schemas import UserCreate

        data = {
            "username": "testuser",
            "email": "test@example.com",
            "password": "TestPassword123!",
            "organization_id": 1,
            "full_name": "Test User",
            "phone": "+1234567890",
            "settings": {"theme": "dark", "language": "en"},
            "role_ids": [1, 2, 3],
        }

        result = benchmark(UserCreate.model_validate, data)

        assert result.username == "testuser"
        assert result.email == "test@example.com"

        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            assert (
                avg_ms < BASELINES["schema_user_create"]
            ), f"UserCreate validation took {avg_ms:.2f}ms"

    def test_user_create_schema_minimal(self, benchmark):
        """Benchmark UserCreate schema with minimal required fields."""
        from models.schemas import UserCreate

        data = {
            "username": "testuser",
            "email": "test@example.com",
            "password": "TestPassword123!",
            "organization_id": 1,
        }

        result = benchmark(UserCreate.model_validate, data)
        assert result.username == "testuser"

    def test_user_response_schema(self, benchmark):
        """Benchmark UserResponse schema validation."""
        from models.schemas import UserResponse

        data = {
            "id": uuid4(),
            "username": "testuser",
            "email": "test@example.com",
            "full_name": "Test User",
            "phone": "+1234567890",
            "avatar_url": "https://example.com/avatar.jpg",
            "organization_id": 1,
            "is_active": True,
            "is_locked": False,
            "last_login_at": datetime.utcnow(),
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "settings": {"theme": "light"},
            "roles": ["admin", "user", "operator"],
            "permissions": ["users:read", "users:write", "roles:read", "roles:write"],
        }

        result = benchmark(UserResponse.model_validate, data)

        assert result.username == "testuser"
        assert len(result.roles) == 3

        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            assert (
                avg_ms < BASELINES["schema_user_response"]
            ), f"UserResponse validation took {avg_ms:.2f}ms"

    def test_login_request_schema(self, benchmark):
        """Benchmark LoginRequest schema validation."""
        from models.schemas import LoginRequest

        data = {
            "username": "testuser",
            "password": "TestPassword123!",
            "organization_slug": "test-org",
        }

        result = benchmark(LoginRequest.model_validate, data)

        assert result.username == "testuser"

        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            assert (
                avg_ms < BASELINES["schema_login_request"]
            ), f"LoginRequest validation took {avg_ms:.2f}ms"

    def test_login_response_schema(self, benchmark):
        """Benchmark LoginResponse schema validation."""
        from models.schemas import LoginResponse

        user_data = {
            "id": uuid4(),
            "username": "testuser",
            "email": "test@example.com",
            "full_name": "Test User",
            "phone": None,
            "avatar_url": None,
            "organization_id": 1,
            "is_active": True,
            "is_locked": False,
            "last_login_at": None,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "settings": {},
            "roles": ["user"],
            "permissions": ["users:read"],
        }

        data = {
            "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.test.signature",
            "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.refresh.signature",
            "token_type": "bearer",
            "expires_in": 1800,
            "user": user_data,
        }

        result = benchmark(LoginResponse.model_validate, data)

        assert result.token_type == "bearer"
        assert result.user.username == "testuser"

    def test_role_response_schema(self, benchmark):
        """Benchmark RoleResponse schema validation."""
        from models.schemas import RoleResponse

        data = {
            "id": 1,
            "name": "Administrator",
            "slug": "admin",
            "description": "Full system access",
            "organization_id": 1,
            "is_system": True,
            "is_default": False,
            "permissions": {
                "users": ["create", "read", "update", "delete"],
                "roles": ["create", "read", "update", "delete"],
            },
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "user_count": 10,
        }

        result = benchmark(RoleResponse.model_validate, data)
        assert result.name == "Administrator"


# =============================================================================
# Utility Benchmarks
# =============================================================================


class TestUtilityBenchmarks:
    """Benchmark utility functions."""

    def test_uuid_generation(self, benchmark):
        """Benchmark UUID generation."""
        result = benchmark(uuid4)

        assert result is not None

        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            assert avg_ms < BASELINES["uuid_generation"], f"UUID generation took {avg_ms:.2f}ms"

    def test_uuid_string_conversion(self, benchmark):
        """Benchmark UUID to string conversion."""
        test_uuid = uuid4()

        result = benchmark(str, test_uuid)

        assert result is not None
        assert len(result) == 36  # Standard UUID string length

    def test_datetime_iso_format(self, benchmark):
        """Benchmark datetime ISO formatting."""
        dt = datetime.utcnow()

        result = benchmark(dt.isoformat)

        assert result is not None


# =============================================================================
# Batch Operation Benchmarks
# =============================================================================


class TestBatchBenchmarks:
    """Benchmark batch operations."""

    def test_batch_password_hash(self, benchmark):
        """Benchmark hashing multiple passwords."""
        from utils.password import hash_password

        passwords = [f"Password{i}!" for i in range(10)]

        def hash_all():
            return [hash_password(p) for p in passwords]

        results = benchmark(hash_all)

        assert len(results) == 10
        assert all(r.startswith("$2") for r in results)

    def test_batch_jwt_create(self, benchmark):
        """Benchmark creating multiple JWT tokens."""
        from utils.jwt import create_access_token

        user_ids = [uuid4() for _ in range(100)]

        def create_all():
            # create_access_token returns (token, jti) tuples
            return [
                create_access_token(
                    user_id=uid,
                    username=f"user_{i}",
                    email=f"user{i}@example.com",
                    roles=["user"],
                    permissions=["read"],
                    organization_id=1,
                )[
                    0
                ]  # Get just the token from the tuple
                for i, uid in enumerate(user_ids)
            ]

        results = benchmark(create_all)

        assert len(results) == 100
        # Verify each result is a token string
        assert all(isinstance(r, str) for r in results)

        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            per_token_ms = avg_ms / 100
            print(f"\nBatch JWT creation: {per_token_ms:.4f}ms per token")

    def test_batch_schema_validation(self, benchmark):
        """Benchmark validating multiple user schemas."""
        from models.schemas import UserCreate

        users = [
            {
                "username": f"user_{i}",
                "email": f"user{i}@example.com",
                "password": "TestPassword123!",
                "organization_id": 1,
            }
            for i in range(100)
        ]

        def validate_all():
            return [UserCreate.model_validate(u) for u in users]

        results = benchmark(validate_all)

        assert len(results) == 100

        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            per_schema_ms = avg_ms / 100
            print(f"\nBatch schema validation: {per_schema_ms:.4f}ms per schema")


# =============================================================================
# Memory Benchmarks
# =============================================================================


class TestMemoryBenchmarks:
    """Benchmark memory usage of operations."""

    def test_user_response_memory(self, benchmark):
        """Benchmark memory usage of UserResponse objects."""
        import sys

        from models.schemas import UserResponse

        data = {
            "id": uuid4(),
            "username": "testuser",
            "email": "test@example.com",
            "full_name": "Test User",
            "phone": None,
            "avatar_url": None,
            "organization_id": 1,
            "is_active": True,
            "is_locked": False,
            "last_login_at": None,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "settings": {},
            "roles": ["admin"],
            "permissions": ["read"],
        }

        def create_and_measure():
            obj = UserResponse.model_validate(data)
            return sys.getsizeof(obj)

        size = benchmark(create_and_measure)

        # Just verify it runs - size varies by Python version
        assert size > 0


# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# =============================================================================
# Benchmark Configuration
# =============================================================================


def pytest_benchmark_group_stats(config, benchmarks, group_by):
    """Custom benchmark grouping."""
    return benchmarks


def pytest_benchmark_compare_machine_info(config, benchmarklist, machine_info):
    """Compare machine info for consistent benchmarking."""
    pass
