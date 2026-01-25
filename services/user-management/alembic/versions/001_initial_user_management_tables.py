"""Initial user management tables

Revision ID: 001
Revises:
Create Date: 2026-01-17 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all user management tables."""

    # ==========================================
    # Create organizations table
    # ==========================================
    op.create_table(
        "organizations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("logo_url", sa.String(length=500), nullable=True),
        sa.Column(
            "settings", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_organizations_slug", "organizations", ["slug"], unique=False)
    op.create_index("idx_organizations_active", "organizations", ["is_active"], unique=False)
    op.create_index(op.f("ix_organizations_slug"), "organizations", ["slug"], unique=True)

    # ==========================================
    # Create users table
    # ==========================================
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("username", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=50), nullable=True),
        sa.Column("avatar_url", sa.String(length=500), nullable=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("is_locked", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("failed_login_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "settings", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_users_username", "users", ["username"], unique=True)
    op.create_index("idx_users_email", "users", ["email"], unique=True)
    op.create_index("idx_users_organization", "users", ["organization_id"], unique=False)
    op.create_index("idx_users_active", "users", ["organization_id", "is_active"], unique=False)

    # ==========================================
    # Create roles table
    # ==========================================
    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("is_system", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "permissions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug", "organization_id", name="roles_slug_org_unique"),
    )
    op.create_index("idx_roles_organization", "roles", ["organization_id"], unique=False)
    op.create_index("idx_roles_slug", "roles", ["slug"], unique=False)

    # ==========================================
    # Create permissions table
    # ==========================================
    op.create_table(
        "permissions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("resource", sa.String(length=100), nullable=False),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_system", sa.Boolean(), nullable=False, server_default="false"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("resource", "action", name="idx_permissions_resource_action"),
    )

    # ==========================================
    # Create role_permissions table
    # ==========================================
    op.create_table(
        "role_permissions",
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("permission_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["permission_id"], ["permissions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("role_id", "permission_id"),
    )

    # ==========================================
    # Create user_roles table
    # ==========================================
    op.create_table(
        "user_roles",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column(
            "assigned_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("assigned_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["assigned_by"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "role_id", "organization_id"),
    )
    op.create_index("idx_user_roles_user", "user_roles", ["user_id"], unique=False)
    op.create_index("idx_user_roles_org", "user_roles", ["organization_id"], unique=False)

    # ==========================================
    # Create audit_logs table
    # ==========================================
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("organization_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("resource_type", sa.String(length=100), nullable=True),
        sa.Column("resource_id", sa.String(length=255), nullable=True),
        sa.Column("old_values", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("new_values", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("ip_address", postgresql.INET(), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_audit_logs_user", "audit_logs", ["user_id"], unique=False)
    op.create_index("idx_audit_logs_org", "audit_logs", ["organization_id"], unique=False)
    op.create_index("idx_audit_logs_action", "audit_logs", ["action"], unique=False)
    op.create_index("idx_audit_logs_created", "audit_logs", ["created_at"], unique=False)
    op.create_index(
        "idx_audit_logs_resource", "audit_logs", ["resource_type", "resource_id"], unique=False
    )

    # ==========================================
    # Create password_reset_tokens table
    # ==========================================
    op.create_table(
        "password_reset_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token", sa.String(length=255), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "idx_password_reset_tokens_user", "password_reset_tokens", ["user_id"], unique=False
    )
    op.create_index(
        "idx_password_reset_tokens_token", "password_reset_tokens", ["token"], unique=True
    )

    # ==========================================
    # Insert default data
    # ==========================================

    # Create default organization
    op.execute(
        """
        INSERT INTO organizations (name, slug, description, is_active)
        VALUES ('Default Organization', 'default', 'Default organization for existing data', True)
    """
    )

    # Create system permissions
    permissions_data = [
        ("data", "read", "Read data", True),
        ("data", "write", "Write data", True),
        ("data", "delete", "Delete data", True),
        ("data", "export", "Export data", True),
        ("reports", "read", "Read reports", True),
        ("reports", "write", "Write reports", True),
        ("reports", "export", "Export reports", True),
        ("users", "read", "Read users", True),
        ("users", "create", "Create users", True),
        ("users", "update", "Update users", True),
        ("users", "delete", "Delete users", True),
        ("roles", "read", "Read roles", True),
        ("roles", "create", "Create roles", True),
        ("roles", "update", "Update roles", True),
        ("roles", "delete", "Delete roles", True),
        ("permissions", "read", "Read permissions", True),
        ("organizations", "read", "Read organizations", True),
        ("organizations", "create", "Create organizations", True),
        ("organizations", "update", "Update organizations", True),
        ("organizations", "delete", "Delete organizations", True),
        ("settings", "read", "Read settings", True),
        ("settings", "write", "Write settings", True),
        ("audit", "read", "Read audit logs", True),
    ]

    for resource, action, description, is_system in permissions_data:
        op.execute(
            f"""
            INSERT INTO permissions (resource, action, description, is_system)
            VALUES ('{resource}', '{action}', '{description}', {is_system})
        """
        )

    # Create system roles for default organization
    op.execute(
        """
        INSERT INTO roles (name, slug, description, organization_id, is_system, is_default, permissions)
        VALUES
            ('Administrator', 'admin', 'Full system access',
             (SELECT id FROM organizations WHERE slug = 'default'), True, FALSE,
             '["read:*", "write:*", "delete:*", "export:*", "create:*", "update:*"]'::jsonb),
            ('Operator', 'operator', 'Operational access to data and reports',
             (SELECT id FROM organizations WHERE slug = 'default'), True, FALSE,
             '["data:read", "data:write", "reports:read", "reports:write", "reports:export"]'::jsonb),
            ('Viewer', 'viewer', 'Read-only access to data and reports',
             (SELECT id FROM organizations WHERE slug = 'default'), True, True,
             '["data:read", "reports:read"]'::jsonb)
    """
    )

    # Assign all permissions to admin role
    op.execute(
        """
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT r.id, p.id
        FROM roles r
        CROSS JOIN permissions p
        WHERE r.slug = 'admin' AND r.organization_id = (SELECT id FROM organizations WHERE slug = 'default')
    """
    )

    # Assign specific permissions to operator role
    op.execute(
        """
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT r.id, p.id
        FROM roles r
        CROSS JOIN permissions p
        WHERE r.slug = 'operator'
          AND r.organization_id = (SELECT id FROM organizations WHERE slug = 'default')
          AND (
              (p.resource = 'data' AND p.action IN ('read', 'write', 'export'))
              OR (p.resource = 'reports' AND p.action IN ('read', 'write', 'export'))
          )
    """
    )

    # Assign read permissions to viewer role
    op.execute(
        """
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT r.id, p.id
        FROM roles r
        CROSS JOIN permissions p
        WHERE r.slug = 'viewer'
          AND r.organization_id = (SELECT id FROM organizations WHERE slug = 'default')
          AND p.action = 'read'
          AND p.resource IN ('data', 'reports')
    """
    )


def downgrade() -> None:
    """Drop all user management tables."""
    op.drop_table("password_reset_tokens")
    op.drop_table("audit_logs")
    op.drop_table("user_roles")
    op.drop_table("role_permissions")
    op.drop_table("permissions")
    op.drop_table("roles")
    op.drop_table("users")
    op.drop_table("organizations")
