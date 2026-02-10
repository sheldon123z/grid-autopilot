#!/usr/bin/env python3
"""
Create Default Organization and Assign Users

This script implements the default organization creation strategy
as documented in services/user_management/docs/DEFAULT_ORG_STRATEGY.md

Usage:
    python scripts/create_default_organization.py <db_url>

Example:
    python scripts/create_default_organization.py postgresql://user:pass@localhost/grid_autopilot
"""
import logging
import sys
from datetime import datetime
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def create_default_organization(db_url: str) -> int:
    """
    Create default organization and return its ID.

    Args:
        db_url: Database connection URL

    Returns:
        ID of default organization

    Raises:
        ValueError: If organization creation fails
    """
    engine = create_engine(db_url)
    session = Session(engine)

    try:
        with session.begin():
            # Check if default org already exists
            logger.info("Checking if default organization exists...")
            result = session.execute(
                text(
                    """
                SELECT id FROM organizations WHERE slug = 'default';
            """
                )
            )
            existing = result.scalar()

            if existing:
                logger.info(f"✅ Default organization already exists (id={existing})")
                return existing

            # Create default organization
            logger.info("Creating default organization...")
            migration_date = datetime.now().strftime("%Y-%m-%d")
            result = session.execute(
                text(
                    f"""
                INSERT INTO organizations (
                    name,
                    slug,
                    description,
                    is_active,
                    settings,
                    created_at,
                    updated_at
                )
                VALUES (
                    'Default Organization',
                    'default',
                    'Initial organization for existing users. Administrators can create additional organizations and reassign users as needed.',
                    true,
                    '{{"is_default": true, "created_by_migration": true, "migration_date": "{migration_date}"}}'::jsonb,
                    NOW(),
                    NOW()
                )
                RETURNING id;
            """
                )
            )
            org_id = result.scalar()

            logger.info(f"✅ Default organization created (id={org_id})")
            return org_id

    except Exception as e:
        logger.error(f"❌ Failed to create default organization: {e}")
        raise
    finally:
        session.close()


def assign_users_to_default_org(db_url: str, org_id: int) -> dict:
    """
    Assign all existing users to default organization.

    Args:
        db_url: Database connection URL
        org_id: Default organization ID

    Returns:
        Dictionary with assignment counts

    Raises:
        ValueError: If assignment fails
    """
    engine = create_engine(db_url)
    session = Session(engine)

    try:
        with session.begin():
            # Count users before assignment
            logger.info("Counting users without organization...")
            result = session.execute(
                text(
                    """
                SELECT COUNT(*) FROM users WHERE organization_id IS NULL;
            """
                )
            )
            unassigned_count = result.scalar()

            logger.info(f"Found {unassigned_count} users without organization")

            if unassigned_count == 0:
                logger.info("✅ No users to assign")
                return {"users_assigned": 0, "roles_assigned": 0}

            # Assign users
            logger.info(f"Assigning users to default organization (id={org_id})...")
            result = session.execute(
                text(
                    f"""
                UPDATE users
                SET organization_id = {org_id}, updated_at = NOW()
                WHERE organization_id IS NULL;
            """
                )
            )
            users_assigned = result.rowcount

            # Assign roles
            logger.info(f"Assigning roles to default organization (id={org_id})...")
            result = session.execute(
                text(
                    f"""
                UPDATE roles
                SET organization_id = {org_id}, updated_at = NOW()
                WHERE organization_id IS NULL;
            """
                )
            )
            roles_assigned = result.rowcount

            # Verify no orphans
            logger.info("Verifying no orphaned users remain...")
            result = session.execute(
                text(
                    """
                SELECT COUNT(*) FROM users WHERE organization_id IS NULL;
            """
                )
            )
            remaining = result.scalar()

            if remaining > 0:
                raise ValueError(f"Still have {remaining} users without organization!")

            logger.info(f"✅ Assignment complete: {users_assigned} users, {roles_assigned} roles")

            return {
                "users_assigned": users_assigned,
                "roles_assigned": roles_assigned,
                "organization_id": org_id,
            }

    except Exception as e:
        logger.error(f"❌ Failed to assign users to default organization: {e}")
        raise
    finally:
        session.close()


def validate_default_org_assignment(db_url: str) -> bool:
    """
    Validate that all users are assigned to an organization.

    Args:
        db_url: Database connection URL

    Returns:
        True if validation passes

    Raises:
        ValueError: If validation fails
    """
    engine = create_engine(db_url)
    session = Session(engine)

    try:
        with session.begin():
            logger.info("Running validation checks...")

            # Check 1: Orphaned users
            result = session.execute(
                text(
                    """
                SELECT COUNT(*) FROM users WHERE organization_id IS NULL;
            """
                )
            )
            orphaned_users = result.scalar()

            if orphaned_users > 0:
                raise ValueError(f"Found {orphaned_users} users without organization!")
            logger.info("✓ Check 1: No orphaned users")

            # Check 2: Invalid org references
            result = session.execute(
                text(
                    """
                SELECT COUNT(*)
                FROM users u
                WHERE u.organization_id NOT IN (SELECT id FROM organizations);
            """
                )
            )
            invalid_refs = result.scalar()

            if invalid_refs > 0:
                raise ValueError(f"Found {invalid_refs} users with invalid organization_id!")
            logger.info("✓ Check 2: All organization references valid")

            # Check 3: Default org exists
            result = session.execute(
                text(
                    """
                SELECT id, name FROM organizations WHERE slug = 'default';
            """
                )
            )
            default_org = result.fetchone()

            if not default_org:
                raise ValueError("Default organization not found!")
            logger.info(
                f"✓ Check 3: Default organization exists (id={default_org[0]}, name={default_org[1]})"
            )

            # Get assignment summary
            logger.info("\nOrganization assignment summary:")
            result = session.execute(
                text(
                    """
                SELECT o.name, COUNT(u.id) as user_count
                FROM organizations o
                LEFT JOIN users u ON u.organization_id = o.id
                GROUP BY o.id, o.name
                ORDER BY user_count DESC;
            """
                )
            )
            summary = result.fetchall()

            for org_name, user_count in summary:
                logger.info(f"  • {org_name}: {user_count} users")

            logger.info("\n✅ All validation checks passed!")
            return True

    except Exception as e:
        logger.error(f"❌ Validation failed: {e}")
        raise
    finally:
        session.close()


def main():
    """Main execution function."""
    if len(sys.argv) < 2:
        print("Error: Missing database URL argument")
        print("\nUsage: python create_default_organization.py <db_url>")
        print("\nExample:")
        print(
            "  python create_default_organization.py postgresql://user:pass@localhost/grid_autopilot"
        )
        sys.exit(1)

    db_url = sys.argv[1]

    logger.info("=" * 60)
    logger.info("Default Organization Creation Script")
    logger.info("=" * 60)
    logger.info(f"Database: {db_url.split('@')[-1] if '@' in db_url else 'hidden'}")
    logger.info("=" * 60)

    try:
        # Step 1: Create default organization
        logger.info("\n[Step 1/3] Creating default organization...")
        org_id = create_default_organization(db_url)

        # Step 2: Assign users
        logger.info("\n[Step 2/3] Assigning users to default organization...")
        result = assign_users_to_default_org(db_url, org_id)
        logger.info(
            f"\n✅ Assigned {result['users_assigned']} users and {result['roles_assigned']} roles"
        )

        # Step 3: Validate
        logger.info("\n[Step 3/3] Validating assignments...")
        validate_default_org_assignment(db_url)

        # Success summary
        logger.info("\n" + "=" * 60)
        logger.info("✅ MIGRATION COMPLETE!")
        logger.info("=" * 60)
        logger.info(f"Organization ID: {org_id}")
        logger.info(f"Users assigned: {result['users_assigned']}")
        logger.info(f"Roles assigned: {result['roles_assigned']}")
        logger.info("=" * 60)
        logger.info("\nNext steps:")
        logger.info("  1. Review assignment summary above")
        logger.info("  2. Test multi-tenant functionality")
        logger.info("  3. Use admin UI to reassign users if needed")
        logger.info("=" * 60)

        sys.exit(0)

    except Exception as e:
        logger.error(f"\n❌ MIGRATION FAILED: {e}")
        logger.error("\nRollback instructions:")
        logger.error("  1. Review logs above for error details")
        logger.error("  2. Restore from backup if needed")
        logger.error("  3. Contact support if issue persists")
        sys.exit(1)


if __name__ == "__main__":
    main()
