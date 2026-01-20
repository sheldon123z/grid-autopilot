"""Add organization indexes for performance

Revision ID: 002_add_organization_indexes
Revises: 001_add_user_management_tables
Create Date: 2026-01-20

This migration adds optimized indexes for multi-tenant queries.
Implements Phase 2.8.2 performance optimization.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '002_add_organization_indexes'
down_revision = '001_add_user_management_tables'
branch_labels = None
depends_on = None


def upgrade():
    """Add performance indexes for organization_id filtering."""

    # Index 1: Users table - organization_id
    op.create_index(
        'idx_users_organization_id',
        'users',
        ['organization_id'],
        unique=False
    )

    # Index 2: Users table - composite index for common queries
    # Covers: SELECT * FROM users WHERE organization_id = X AND username = Y
    op.create_index(
        'idx_users_org_username',
        'users',
        ['organization_id', 'username'],
        unique=False
    )

    # Index 3: Users table - composite index for email lookups
    op.create_index(
        'idx_users_org_email',
        'users',
        ['organization_id', 'email'],
        unique=False
    )

    # Index 4: Users table - covering index for list queries
    # Includes commonly selected columns to avoid table lookups
    op.execute("""
        CREATE INDEX idx_users_org_list
        ON users (organization_id, is_active, created_at)
        INCLUDE (username, email, full_name);
    """)

    # Index 5: Roles table - organization_id
    op.create_index(
        'idx_roles_organization_id',
        'roles',
        ['organization_id'],
        unique=False
    )

    # Index 6: Roles table - composite index for role lookups
    op.create_index(
        'idx_roles_org_slug',
        'roles',
        ['organization_id', 'slug'],
        unique=True  # Slug is unique within organization
    )

    # Index 7: Permissions table - organization_id
    op.create_index(
        'idx_permissions_organization_id',
        'permissions',
        ['organization_id'],
        unique=False
    )

    # Index 8: Audit logs - organization_id with timestamp
    # Optimizes: SELECT * FROM audit_logs WHERE organization_id = X AND created_at > Y
    op.create_index(
        'idx_audit_logs_org_created',
        'audit_logs',
        ['organization_id', 'created_at'],
        unique=False
    )

    # Index 9: Audit logs - composite index for filtering
    op.create_index(
        'idx_audit_logs_org_action_user',
        'audit_logs',
        ['organization_id', 'action', 'user_id'],
        unique=False
    )

    # Index 10: User roles junction table - composite for fast lookups
    op.create_index(
        'idx_user_roles_user_org',
        'user_roles',
        ['user_id', 'role_id'],
        unique=False
    )

    # Index 11: Role permissions junction table
    op.create_index(
        'idx_role_permissions_role',
        'role_permissions',
        ['role_id', 'permission_id'],
        unique=False
    )

    # Analyze tables to update statistics
    op.execute("ANALYZE users;")
    op.execute("ANALYZE roles;")
    op.execute("ANALYZE permissions;")
    op.execute("ANALYZE audit_logs;")
    op.execute("ANALYZE user_roles;")
    op.execute("ANALYZE role_permissions;")

    print("✅ Performance indexes created successfully")


def downgrade():
    """Remove performance indexes."""

    # Drop in reverse order
    op.drop_index('idx_role_permissions_role', table_name='role_permissions')
    op.drop_index('idx_user_roles_user_org', table_name='user_roles')
    op.drop_index('idx_audit_logs_org_action_user', table_name='audit_logs')
    op.drop_index('idx_audit_logs_org_created', table_name='audit_logs')
    op.drop_index('idx_permissions_organization_id', table_name='permissions')
    op.drop_index('idx_roles_org_slug', table_name='roles')
    op.drop_index('idx_roles_organization_id', table_name='roles')
    op.drop_index('idx_users_org_list', table_name='users')
    op.drop_index('idx_users_org_email', table_name='users')
    op.drop_index('idx_users_org_username', table_name='users')
    op.drop_index('idx_users_organization_id', table_name='users')

    print("✅ Performance indexes removed")
