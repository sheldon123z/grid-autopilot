"""Debug script for testing login."""

import asyncio
import os

# Set test database
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test.db"

from database import Base, get_db
from httpx import ASGITransport, AsyncClient
from main import app
from models.database import Organization, User
from sqlalchemy.ext.asyncio import (AsyncSession, async_sessionmaker,
                                    create_async_engine)
from utils.password import hash_password


async def main():
    """Test login."""
    # Setup test DB
    engine = create_async_engine(
        "sqlite+aiosqlite:///./test.db",
        echo=False,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    # Create session
    async_session = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session() as session:
        # Create test organization
        org = Organization(
            name="Test Organization",
            slug="test-org",
            description="Test organization",
            is_active=True,
        )
        session.add(org)
        await session.flush()

        # Create test user
        user = User(
            username="testuser",
            email="testuser@example.com",
            password_hash=hash_password("TestPassword123!"),
            organization_id=org.id,
            full_name="Test User",
            is_active=True,
            is_locked=False,
            failed_login_attempts=0,
        )
        session.add(user)
        await session.commit()

        # Override get_db
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        # Test login
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={
                    "username": "testuser",
                    "password": "TestPassword123!",
                },
            )
            print(f"Status: {response.status_code}")
            if response.status_code == 200:
                print(f"Response: {response.json()}")
            else:
                print(f"Error: {response.text}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
