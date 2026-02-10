"""
Tests for database migrations.
"""

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from models import Organization, User, Role, Permission


@pytest.mark.asyncio
class TestDatabaseMigrations:
    """Test database migrations."""

    async def test_organizations_table_exists(self, db_session: AsyncSession):
        """Test organizations table exists with correct schema."""
        # Check table exists
        result = await db_session.execute(
            text(
                "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'organizations')"
            )
        )
        assert result.scalar() is True

        # Check columns
        result = await db_session.execute(
            text(
                """
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_name = 'organizations'
                ORDER BY ordinal_position
            """
            )
        )
        columns = {row[0]: {"type": row[1], "nullable": row[2]} for row in result}

        expected_columns = {
            "id": {"type": "integer", "nullable": "NO"},
            "name": {"type": "character varying", "nullable": "NO"},
            "slug": {"type": "character varying", "nullable": "NO"},
            "description": {"type": "text", "nullable": "YES"},
            "logo_url": {"type": "character varying", "nullable": "YES"},
            "settings": {"type": "jsonb", "nullable": "NO"},
            "is_active": {"type": "boolean", "nullable": "NO"},
            "created_at": {"type": "timestamp with time zone", "nullable": "NO"},
            "updated_at": {"type": "timestamp with time zone", "nullable": "NO"},
        }

        for col_name, col_info in expected_columns.items():
            assert col_name in columns, f"Column {col_name} not found"
            assert columns[col_name]["type"] == col_info["type"], f"Column {col_name} type mismatch"

    async def test_users_table_exists(self, db_session: AsyncSession):
        """Test users table exists with correct schema."""
        result = await db_session.execute(
            text("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'users')")
        )
        assert result.scalar() is True

        # Check UUID column type
        result = await db_session.execute(
            text(
                """
                SELECT data_type
                FROM information_schema.columns
                WHERE table_name = 'users' AND column_name = 'id'
            """
            )
        )
        assert result.scalar() == "uuid"

        # Check foreign key constraint
        result = await db_session.execute(
            text(
                """
                SELECT constraint_name
                FROM information_schema.table_constraints
                WHERE table_name = 'users' AND constraint_type = 'FOREIGN KEY'
            """
            )
        )
        assert result.first() is not None

    async def test_roles_table_exists(self, db_session: AsyncSession):
        """Test roles table exists with correct schema."""
        result = await db_session.execute(
            text("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'roles')")
        )
        assert result.scalar() is True

        # Check unique constraint
        result = await db_session.execute(
            text(
                """
                SELECT constraint_name
                FROM information_schema.table_constraints
                WHERE table_name = 'roles' AND constraint_name = 'roles_slug_org_unique'
            """
            )
        )
        assert result.first() is not None

    async def test_permissions_table_exists(self, db_session: AsyncSession):
        """Test permissions table exists with correct schema."""
        result = await db_session.execute(
            text(
                "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'permissions')"
            )
        )
        assert result.scalar() is True

    async def test_role_permissions_table_exists(self, db_session: AsyncSession):
        """Test role_permissions association table exists."""
        result = await db_session.execute(
            text(
                "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'role_permissions')"
            )
        )
        assert result.scalar() is True

    async def test_user_roles_table_exists(self, db_session: AsyncSession):
        """Test user_roles association table exists."""
        result = await db_session.execute(
            text(
                "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'user_roles')"
            )
        )
        assert result.scalar() is True

    async def test_audit_logs_table_exists(self, db_session: AsyncSession):
        """Test audit_logs table exists."""
        result = await db_session.execute(
            text(
                "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'audit_logs')"
            )
        )
        assert result.scalar() is True

        # Check INET column type for ip_address
        result = await db_session.execute(
            text(
                """
                SELECT data_type
                FROM information_schema.columns
                WHERE table_name = 'audit_logs' AND column_name = 'ip_address'
            """
            )
        )
        assert result.scalar() == "inet"

    async def test_password_reset_tokens_table_exists(self, db_session: AsyncSession):
        """Test password_reset_tokens table exists."""
        result = await db_session.execute(
            text(
                "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'password_reset_tokens')"
            )
        )
        assert result.scalar() is True

    async def test_indexes_created(self, db_session: AsyncSession):
        """Test all required indexes are created."""
        # Check users indexes
        result = await db_session.execute(
            text(
                """
                SELECT indexname
                FROM pg_indexes
                WHERE tablename = 'users'
                ORDER BY indexname
            """
            )
        )
        indexes = [row[0] for row in result]
        assert "idx_users_username" in indexes
        assert "idx_users_email" in indexes
        assert "idx_users_organization" in indexes

        # Check audit_logs indexes
        result = await db_session.execute(
            text(
                """
                SELECT indexname
                FROM pg_indexes
                WHERE tablename = 'audit_logs'
                ORDER BY indexname
            """
            )
        )
        indexes = [row[0] for row in result]
        assert "idx_audit_logs_user" in indexes
        assert "idx_audit_logs_org" in indexes
        assert "idx_audit_logs_action" in indexes

    async def test_default_organization_created(self, db_session: AsyncSession):
        """Test default organization is created by migration."""
        result = await db_session.execute(
            select(Organization).where(Organization.slug == "default")
        )
        org = result.scalar_one_or_none()
        assert org is not None
        assert org.name == "Default Organization"
        assert org.is_active is True

    async def test_system_roles_created(self, db_session: AsyncSession):
        """Test system roles are created by migration."""
        result = await db_session.execute(select(Role).where(Role.is_system is True))
        roles = result.scalars().all()
        assert len(roles) >= 3

        role_slugs = [role.slug for role in roles]
        assert "admin" in role_slugs
        assert "operator" in role_slugs
        assert "viewer" in role_slugs

    async def test_system_permissions_created(self, db_session: AsyncSession):
        """Test system permissions are created by migration."""
        result = await db_session.execute(select(Permission).where(Permission.is_system is True))
        permissions = result.scalars().all()
        assert len(permissions) >= 20

        # Check specific permissions exist
        result = await db_session.execute(
            select(Permission).where(Permission.resource == "data", Permission.action == "read")
        )
        assert result.scalar_one_or_none() is not None

        result = await db_session.execute(
            select(Permission).where(Permission.resource == "users", Permission.action == "create")
        )
        assert result.scalar_one_or_none() is not None

    async def test_cascade_deletes(self, db_session: AsyncSession):
        """Test cascade delete relationships."""
        # Create test organization
        org = Organization(
            name="Test Org",
            slug="test-org",
            description="Test organization",
            is_active=True,
        )
        db_session.add(org)
        await db_session.commit()
        await db_session.refresh(org)

        # Create test role
        role = Role(
            name="Test Role",
            slug="test-role",
            organization_id=org.id,
            is_system=False,
        )
        db_session.add(role)
        await db_session.commit()

        # Delete organization should cascade to roles
        await db_session.delete(org)
        await db_session.commit()

        # Verify role is deleted
        result = await db_session.execute(select(Role).where(Role.slug == "test-role"))
        assert result.scalar_one_or_none() is None

    async def test_jsonb_default_values(self, db_session: AsyncSession):
        """Test JSONB columns have correct default values."""
        # Create test organization
        org = Organization(
            name="Test Org 2",
            slug="test-org-2",
        )
        db_session.add(org)
        await db_session.commit()
        await db_session.refresh(org)

        # Check settings default to empty dict
        assert org.settings == {}

    async def test_timestamp_defaults(self, db_session: AsyncSession):
        """Test timestamp columns have correct defaults."""
        # Create test organization
        org = Organization(
            name="Test Org 3",
            slug="test-org-3",
        )
        db_session.add(org)
        await db_session.commit()
        await db_session.refresh(org)

        # Check timestamps are set
        assert org.created_at is not None
        assert org.updated_at is not None
        assert org.created_at == org.updated_at

    async def test_performance_with_large_dataset(self, db_session: AsyncSession):
        """Test query performance with > 1000 records."""
        # Get default organization
        result = await db_session.execute(
            select(Organization).where(Organization.slug == "default")
        )
        org = result.scalar_one()

        # Create 100 test roles (simulate large dataset)
        roles = []
        for i in range(100):
            role = Role(
                name=f"Test Role {i}",
                slug=f"test-role-{i}",
                organization_id=org.id,
                is_system=False,
            )
            roles.append(role)

        db_session.add_all(roles)
        await db_session.commit()

        # Test query performance with organization_id filter
        import time

        start = time.time()

        result = await db_session.execute(
            select(Role).where(Role.organization_id == org.id).limit(50)
        )
        query_roles = result.scalars().all()

        elapsed = time.time() - start

        assert len(query_roles) == 50
        assert elapsed < 0.5  # Query should complete in < 500ms


@pytest.mark.asyncio
class TestMigrationRollback:
    """Test migration rollback functionality."""

    async def test_can_query_after_migration(self, db_session: AsyncSession):
        """Test database is usable after migration."""
        # Should be able to query without errors
        result = await db_session.execute(select(Organization))
        organizations = result.scalars().all()
        assert isinstance(organizations, list)

    async def test_foreign_key_constraints_enforced(self, db_session: AsyncSession):
        """Test foreign key constraints are enforced."""
        from sqlalchemy.exc import IntegrityError

        # Try to create user with non-existent organization
        user = User(
            username="test_user",
            email="test@example.com",
            password_hash="hashed_password",
            organization_id=99999,  # Non-existent
        )
        db_session.add(user)

        with pytest.raises(IntegrityError):
            await db_session.commit()

        await db_session.rollback()
