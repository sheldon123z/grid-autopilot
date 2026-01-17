"""
Pytest configuration and fixtures.
"""
import asyncio
import sys
import os
from pathlib import Path
import pytest
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Set test database URL before importing config
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test.db"

from config import settings
from database import Base, get_db
from models.database import Organization, User, Role, Permission
from repositories import UserRepository


# Test database URL (use SQLite for testing)
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    """Create test database engine."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        pool_size=5,
        max_overflow=10,
    )
    yield engine
    await engine.dispose()


@pytest.fixture(scope="session")
async def test_db_setup(test_engine):
    """Setup test database tables."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def db_session(test_engine, test_db_setup) -> AsyncGenerator[AsyncSession, None]:
    """Create database session for tests."""
    # Clear all tables before each test
    async with test_engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            await conn.execute(table.delete())

    async_session = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with async_session() as session:
        yield session


@pytest.fixture(autouse=True)
async def override_get_db(db_session):
    """Override get_db dependency for all tests."""
    from main import app

    async def override_dependency():
        yield db_session

    app.dependency_overrides[get_db] = override_dependency
    yield
    app.dependency_overrides.clear()


@pytest.fixture
async def test_organization(db_session: AsyncSession) -> Organization:
    """Create test organization."""
    org = Organization(
        name="Test Organization",
        slug="test-org",
        description="Test organization for unit tests",
        is_active=True,
    )
    db_session.add(org)
    await db_session.flush()
    await db_session.refresh(org)
    return org


@pytest.fixture
async def test_user(db_session: AsyncSession, test_organization: Organization) -> User:
    """Create test user."""
    from utils.password import hash_password

    user = User(
        username="testuser",
        email="testuser@example.com",
        password_hash=hash_password("TestPassword123!"),
        organization_id=test_organization.id,
        full_name="Test User",
        is_active=True,
        is_locked=False,
        failed_login_attempts=0,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def test_role(db_session: AsyncSession, test_organization: Organization) -> Role:
    """Create test role."""
    role = Role(
        name="Test Role",
        slug="test-role",
        organization_id=test_organization.id,
        description="Test role for unit tests",
        is_system=False,
        is_default=False,
    )
    db_session.add(role)
    await db_session.flush()
    await db_session.refresh(role)
    return role


@pytest.fixture
async def test_permission(db_session: AsyncSession) -> Permission:
    """Create test permission."""
    permission = Permission(
        resource="test_resource",
        action="read",
        description="Test permission",
        is_system=False,
    )
    db_session.add(permission)
    await db_session.flush()
    await db_session.refresh(permission)
    return permission
