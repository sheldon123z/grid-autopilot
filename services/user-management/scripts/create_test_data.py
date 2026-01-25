#!/usr/bin/env python3
"""
Test Data Seed Script for E2E Testing

This script creates test users, roles, permissions, and organizations
required for running E2E tests with Playwright.

Usage:
    python scripts/create_test_data.py

Environment variables:
    DATABASE_URL: PostgreSQL connection string (default: uses config.py)
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select
from datetime import datetime

from models.database import (
    User,
    Role,
    Permission,
    Organization,
)
from utils.password import hash_password
from config import settings


# Test data matching frontend/e2e/auth-fixtures.ts
TEST_ORGANIZATIONS = [
    {
        "id": 1,
        "name": "System Organization",
        "slug": "system",
        "description": "System organization for E2E tests",
    },
    {
        "id": 2,
        "name": "Test Organization",
        "slug": "test-org",
        "description": "Test organization for E2E tests",
    },
    {
        "id": 3,
        "name": "Another Organization",
        "slug": "another-org",
        "description": "Another organization for E2E tests",
    },
]

TEST_PERMISSIONS = [
    {"name": "user:read", "description": "Read users", "resource": "user", "action": "read"},
    {"name": "user:write", "description": "Write users", "resource": "user", "action": "write"},
    {"name": "user:delete", "description": "Delete users", "resource": "user", "action": "delete"},
    {"name": "role:read", "description": "Read roles", "resource": "role", "action": "read"},
    {"name": "role:write", "description": "Write roles", "resource": "role", "action": "write"},
    {"name": "role:delete", "description": "Delete roles", "resource": "role", "action": "delete"},
    {
        "name": "org:read",
        "description": "Read organizations",
        "resource": "organization",
        "action": "read",
    },
    {
        "name": "org:write",
        "description": "Write organizations",
        "resource": "organization",
        "action": "write",
    },
    {
        "name": "org:delete",
        "description": "Delete organizations",
        "resource": "organization",
        "action": "delete",
    },
    {"name": "audit:read", "description": "Read audit logs", "resource": "audit", "action": "read"},
]

TEST_ROLES = [
    {
        "name": "admin",
        "description": "Administrator role with all permissions",
        "is_system": True,
        "permissions": [
            "user:read",
            "user:write",
            "user:delete",
            "role:read",
            "role:write",
            "role:delete",
            "org:read",
            "org:write",
            "org:delete",
            "audit:read",
        ],
    },
    {
        "name": "user",
        "description": "Regular user role with read permissions",
        "is_system": True,
        "permissions": ["user:read", "role:read", "org:read"],
    },
    {
        "name": "org_admin",
        "description": "Organization admin role",
        "is_system": False,
        "permissions": [
            "user:read",
            "user:write",
            "role:read",
            "org:read",
            "audit:read",
        ],
    },
]

TEST_USERS = [
    {
        "username": "admin",
        "email": "admin@example.com",
        "password": "Admin@123456",
        "full_name": "Admin User",
        "organization_id": 1,
        "roles": ["admin"],
        "is_active": True,
    },
    {
        "username": "test_user",
        "email": "test@example.com",
        "password": "Test@123456",
        "full_name": "Test User",
        "organization_id": 2,
        "roles": ["user"],
        "is_active": True,
    },
    {
        "username": "org_admin",
        "email": "orgadmin@example.com",
        "password": "OrgAdmin@123456",
        "full_name": "Organization Admin",
        "organization_id": 2,
        "roles": ["org_admin"],
        "is_active": True,
    },
    {
        "username": "lock_test",
        "email": "locktest@example.com",
        "password": "LockTest@123456",
        "full_name": "Lock Test User",
        "organization_id": 2,
        "roles": ["user"],
        "is_active": True,
    },
    {
        "username": "inactive_user",
        "email": "inactive@example.com",
        "password": "Inactive@123456",
        "full_name": "Inactive User",
        "organization_id": 2,
        "roles": ["user"],
        "is_active": False,
    },
]


async def create_organizations(session: AsyncSession) -> dict[str, Organization]:
    """Create test organizations."""
    print("\n📋 Creating organizations...")
    orgs = {}

    for org_data in TEST_ORGANIZATIONS:
        # Check if organization already exists
        result = await session.execute(
            select(Organization).where(Organization.slug == org_data["slug"])
        )
        existing_org = result.scalar_one_or_none()

        if existing_org:
            print(f"  ✓ Organization '{org_data['name']}' already exists (id={existing_org.id})")
            orgs[org_data["slug"]] = existing_org
        else:
            org = Organization(
                name=org_data["name"],
                slug=org_data["slug"],
                description=org_data["description"],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            session.add(org)
            await session.flush()
            print(f"  ✓ Created organization '{org_data['name']}' (id={org.id})")
            orgs[org_data["slug"]] = org

    await session.commit()
    return orgs


async def create_permissions(session: AsyncSession) -> dict[str, Permission]:
    """Create test permissions."""
    print("\n🔐 Creating permissions...")
    perms = {}

    for perm_data in TEST_PERMISSIONS:
        # Check if permission already exists
        result = await session.execute(
            select(Permission).where(Permission.name == perm_data["name"])
        )
        existing_perm = result.scalar_one_or_none()

        if existing_perm:
            print(f"  ✓ Permission '{perm_data['name']}' already exists")
            perms[perm_data["name"]] = existing_perm
        else:
            perm = Permission(
                name=perm_data["name"],
                description=perm_data["description"],
                resource=perm_data["resource"],
                action=perm_data["action"],
                created_at=datetime.utcnow(),
            )
            session.add(perm)
            await session.flush()
            print(f"  ✓ Created permission '{perm_data['name']}'")
            perms[perm_data["name"]] = perm

    await session.commit()
    return perms


async def create_roles(
    session: AsyncSession, permissions: dict[str, Permission]
) -> dict[str, Role]:
    """Create test roles with permissions."""
    print("\n👥 Creating roles...")
    roles = {}

    for role_data in TEST_ROLES:
        # Check if role already exists
        result = await session.execute(select(Role).where(Role.name == role_data["name"]))
        existing_role = result.scalar_one_or_none()

        if existing_role:
            print(f"  ✓ Role '{role_data['name']}' already exists")
            roles[role_data["name"]] = existing_role
        else:
            role = Role(
                name=role_data["name"],
                description=role_data["description"],
                is_system=role_data["is_system"],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )

            # Assign permissions to role
            for perm_name in role_data["permissions"]:
                if perm_name in permissions:
                    role.permissions.append(permissions[perm_name])

            session.add(role)
            await session.flush()
            print(
                f"  ✓ Created role '{role_data['name']}' with {len(role_data['permissions'])} permissions"
            )
            roles[role_data["name"]] = role

    await session.commit()
    return roles


async def create_users(session: AsyncSession, roles: dict[str, Role]) -> list[User]:
    """Create test users."""
    print("\n👤 Creating users...")
    users = []

    for user_data in TEST_USERS:
        # Check if user already exists
        result = await session.execute(select(User).where(User.username == user_data["username"]))
        existing_user = result.scalar_one_or_none()

        if existing_user:
            print(f"  ✓ User '{user_data['username']}' already exists")
            users.append(existing_user)
        else:
            user = User(
                username=user_data["username"],
                email=user_data["email"],
                password_hash=hash_password(user_data["password"]),
                full_name=user_data["full_name"],
                organization_id=user_data["organization_id"],
                is_active=user_data["is_active"],
                failed_login_attempts=0,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )

            # Assign roles to user
            for role_name in user_data["roles"]:
                if role_name in roles:
                    user.roles.append(roles[role_name])

            session.add(user)
            await session.flush()
            print(f"  ✓ Created user '{user_data['username']}' (password: {user_data['password']})")
            users.append(user)

    await session.commit()
    return users


async def verify_data(session: AsyncSession):
    """Verify test data was created correctly."""
    print("\n✅ Verifying test data...")

    # Count organizations
    result = await session.execute(select(Organization))
    org_count = len(result.scalars().all())
    print(f"  Organizations: {org_count}")

    # Count permissions
    result = await session.execute(select(Permission))
    perm_count = len(result.scalars().all())
    print(f"  Permissions: {perm_count}")

    # Count roles
    result = await session.execute(select(Role))
    role_count = len(result.scalars().all())
    print(f"  Roles: {role_count}")

    # Count users
    result = await session.execute(select(User))
    user_count = len(result.scalars().all())
    print(f"  Users: {user_count}")

    # Verify specific test users
    print("\n📝 Test user credentials:")
    for user_data in TEST_USERS:
        print(
            f"  - {user_data['username']} / {user_data['password']} (org_id={user_data['organization_id']}, active={user_data['is_active']})"
        )


async def main():
    """Main function to create test data."""
    print("=" * 60)
    print("Test Data Seed Script for E2E Testing")
    print("=" * 60)

    # Create async engine
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=False,
        pool_size=5,
        max_overflow=10,
    )

    # Create session factory
    async_session_factory = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    try:
        async with async_session_factory() as session:
            # Create test data in order
            await create_organizations(session)
            perms = await create_permissions(session)
            roles = await create_roles(session, perms)
            await create_users(session, roles)

            # Verify data
            await verify_data(session)

        print("\n" + "=" * 60)
        print("✅ Test data creation complete!")
        print("=" * 60)
        print("\nYou can now run E2E tests with:")
        print("  cd frontend && npm run test:e2e")
        print("\nBackend service must be running on http://localhost:8001")

    except Exception as e:
        print(f"\n❌ Error creating test data: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
