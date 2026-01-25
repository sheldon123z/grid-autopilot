#!/usr/bin/env python3
"""
Migration Validation and Rollback Script

Validates data integrity after multi-tenant migration and provides rollback capability.

Usage:
    # Validate migration
    python scripts/validate_migration.py <db_url> --validate

    # Backup before migration
    python scripts/validate_migration.py <db_url> --backup

    # Rollback migration
    python scripts/validate_migration.py <db_url> --rollback
"""
import argparse
import logging
import sys
import subprocess
from datetime import datetime
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def backup_database(db_url: str, backup_dir: str = "backups") -> str:
    """
    Create database backup using pg_dump.

    Args:
        db_url: Database connection URL
        backup_dir: Directory to store backups

    Returns:
        Path to backup file

    Raises:
        RuntimeError: If backup fails
    """
    # Create backup directory
    backup_path = Path(backup_dir)
    backup_path.mkdir(exist_ok=True)

    # Generate backup filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = backup_path / f"migration_backup_{timestamp}.sql"

    logger.info(f"Creating database backup: {backup_file}")

    try:
        # Extract components from db_url
        # Format: postgresql://user:pass@host:port/database
        parts = db_url.replace("postgresql://", "").split("@")
        user_pass = parts[0].split(":")
        host_db = parts[1].split("/")

        username = user_pass[0]
        host_port = host_db[0].split(":")
        host = host_port[0]
        port = host_port[1] if len(host_port) > 1 else "5432"
        database = host_db[1]

        # Run pg_dump
        cmd = [
            "pg_dump",
            "-h",
            host,
            "-p",
            port,
            "-U",
            username,
            "-d",
            database,
            "-F",
            "p",  # Plain text format
            "-f",
            str(backup_file),
            "--no-password",  # Use .pgpass or environment variable
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            raise RuntimeError(f"pg_dump failed: {result.stderr}")

        logger.info(f"✅ Backup created successfully: {backup_file}")
        logger.info(f"Backup size: {backup_file.stat().st_size / 1024 / 1024:.2f} MB")

        return str(backup_file)

    except Exception as e:
        logger.error(f"❌ Backup failed: {e}")
        raise


def validate_migration(db_url: str) -> dict:
    """
    Comprehensive validation of multi-tenant migration.

    Args:
        db_url: Database connection URL

    Returns:
        Dictionary with validation results

    Raises:
        ValueError: If validation fails
    """
    engine = create_engine(db_url)
    session = Session(engine)

    results = {"passed": [], "failed": [], "warnings": []}

    try:
        with session.begin():
            logger.info("\n" + "=" * 60)
            logger.info("MIGRATION VALIDATION")
            logger.info("=" * 60)

            # Validation 1: No orphaned users
            logger.info("\n[Check 1/8] Checking for orphaned users...")
            result = session.execute(
                text(
                    """
                SELECT COUNT(*) FROM users WHERE organization_id IS NULL;
            """
                )
            )
            orphaned = result.scalar()

            if orphaned > 0:
                results["failed"].append(f"Found {orphaned} users without organization")
                logger.error(f"❌ Found {orphaned} users without organization")
            else:
                results["passed"].append("No orphaned users")
                logger.info("✅ No orphaned users")

            # Validation 2: Invalid org references
            logger.info("\n[Check 2/8] Checking for invalid organization references...")
            result = session.execute(
                text(
                    """
                SELECT COUNT(*)
                FROM users u
                WHERE u.organization_id NOT IN (SELECT id FROM organizations);
            """
                )
            )
            invalid = result.scalar()

            if invalid > 0:
                results["failed"].append(f"Found {invalid} users with invalid organization_id")
                logger.error(f"❌ Found {invalid} users with invalid organization_id")
            else:
                results["passed"].append("All organization references valid")
                logger.info("✅ All organization references valid")

            # Validation 3: Default organization exists
            logger.info("\n[Check 3/8] Checking default organization...")
            result = session.execute(
                text(
                    """
                SELECT id, name FROM organizations WHERE slug = 'default';
            """
                )
            )
            default_org = result.fetchone()

            if not default_org:
                results["failed"].append("Default organization not found")
                logger.error("❌ Default organization not found")
            else:
                results["passed"].append(f"Default organization exists (id={default_org[0]})")
                logger.info(f"✅ Default organization exists (id={default_org[0]})")

            # Validation 4: NOT NULL constraints
            logger.info("\n[Check 4/8] Checking NOT NULL constraints...")
            result = session.execute(
                text(
                    """
                SELECT
                    column_name,
                    is_nullable
                FROM information_schema.columns
                WHERE table_name = 'users'
                AND column_name = 'organization_id';
            """
                )
            )
            constraint = result.fetchone()

            if constraint and constraint[1] == "YES":
                results["warnings"].append(
                    "organization_id is still nullable (Stage 4 not complete)"
                )
                logger.warning("⚠️  organization_id is still nullable (Stage 4 not complete)")
            elif constraint:
                results["passed"].append("NOT NULL constraint active")
                logger.info("✅ NOT NULL constraint active")
            else:
                results["failed"].append("organization_id column not found")
                logger.error("❌ organization_id column not found")

            # Validation 5: Indexes exist
            logger.info("\n[Check 5/8] Checking indexes...")
            result = session.execute(
                text(
                    """
                SELECT indexname
                FROM pg_indexes
                WHERE tablename = 'users'
                AND indexname LIKE '%organization%';
            """
                )
            )
            indexes = result.fetchall()

            if len(indexes) == 0:
                results["warnings"].append("No organization indexes found (Stage 4 not complete)")
                logger.warning("⚠️  No organization indexes found (Stage 4 not complete)")
            else:
                index_names = [idx[0] for idx in indexes]
                results["passed"].append(f"Indexes found: {', '.join(index_names)}")
                logger.info(f"✅ Indexes found: {', '.join(index_names)}")

            # Validation 6: Data count consistency
            logger.info("\n[Check 6/8] Checking data count consistency...")
            result = session.execute(
                text(
                    """
                SELECT
                    (SELECT COUNT(*) FROM users) as total_users,
                    (SELECT COUNT(*) FROM users WHERE organization_id IS NOT NULL) as assigned_users,
                    (SELECT COUNT(*) FROM organizations) as total_orgs;
            """
                )
            )
            counts = result.fetchone()

            if counts[0] != counts[1]:
                results["failed"].append(
                    f"User count mismatch: {counts[0]} total, {counts[1]} assigned"
                )
                logger.error(f"❌ User count mismatch: {counts[0]} total, {counts[1]} assigned")
            else:
                results["passed"].append(f"All {counts[0]} users assigned to organizations")
                logger.info(f"✅ All {counts[0]} users assigned to organizations")

            # Validation 7: Foreign key constraints
            logger.info("\n[Check 7/8] Checking foreign key constraints...")
            result = session.execute(
                text(
                    """
                SELECT constraint_name
                FROM information_schema.table_constraints
                WHERE table_name = 'users'
                AND constraint_type = 'FOREIGN KEY'
                AND constraint_name LIKE '%organization%';
            """
                )
            )
            fk_constraints = result.fetchall()

            if len(fk_constraints) == 0:
                results["warnings"].append("No foreign key constraints found")
                logger.warning("⚠️  No foreign key constraints found")
            else:
                fk_names = [fk[0] for fk in fk_constraints]
                results["passed"].append(f"Foreign keys found: {', '.join(fk_names)}")
                logger.info(f"✅ Foreign keys found: {', '.join(fk_names)}")

            # Validation 8: Organization distribution
            logger.info("\n[Check 8/8] Checking organization distribution...")
            result = session.execute(
                text(
                    """
                SELECT
                    o.name,
                    o.slug,
                    COUNT(u.id) as user_count,
                    COUNT(r.id) as role_count
                FROM organizations o
                LEFT JOIN users u ON u.organization_id = o.id
                LEFT JOIN roles r ON r.organization_id = o.id
                GROUP BY o.id, o.name, o.slug
                ORDER BY user_count DESC;
            """
                )
            )
            distribution = result.fetchall()

            logger.info("Organization distribution:")
            for org_name, org_slug, user_count, role_count in distribution:
                logger.info(f"  • {org_name} ({org_slug}): {user_count} users, {role_count} roles")

            if len(distribution) == 0:
                results["failed"].append("No organizations found")
                logger.error("❌ No organizations found")
            else:
                results["passed"].append(f"{len(distribution)} organizations with users")

            # Summary
            logger.info("\n" + "=" * 60)
            logger.info("VALIDATION SUMMARY")
            logger.info("=" * 60)
            logger.info(f"✅ Passed: {len(results['passed'])}")
            logger.info(f"❌ Failed: {len(results['failed'])}")
            logger.info(f"⚠️  Warnings: {len(results['warnings'])}")
            logger.info("=" * 60)

            if results["failed"]:
                logger.error("\nFailed checks:")
                for failure in results["failed"]:
                    logger.error(f"  • {failure}")
                raise ValueError("Validation failed - see errors above")

            if results["warnings"]:
                logger.warning("\nWarnings:")
                for warning in results["warnings"]:
                    logger.warning(f"  • {warning}")

            logger.info("\n✅ Validation passed!")
            return results

    except Exception as e:
        logger.error(f"\n❌ Validation error: {e}")
        raise
    finally:
        session.close()


def rollback_migration(db_url: str) -> None:
    """
    Rollback multi-tenant migration.

    Args:
        db_url: Database connection URL

    Raises:
        RuntimeError: If rollback fails
    """
    engine = create_engine(db_url)
    session = Session(engine)

    try:
        logger.info("\n" + "=" * 60)
        logger.info("MIGRATION ROLLBACK")
        logger.info("=" * 60)
        logger.warning("\n⚠️  WARNING: This will remove all organization assignments!")
        logger.warning("Make sure you have a backup before proceeding.")

        response = input("\nType 'ROLLBACK' to confirm: ")
        if response != "ROLLBACK":
            logger.info("Rollback cancelled")
            return

        with session.begin():
            # Step 1: Drop NOT NULL constraint
            logger.info("\n[Step 1/5] Dropping NOT NULL constraint...")
            session.execute(
                text(
                    """
                ALTER TABLE users ALTER COLUMN organization_id DROP NOT NULL;
            """
                )
            )
            logger.info("✅ NOT NULL constraint dropped")

            # Step 2: Drop indexes
            logger.info("\n[Step 2/5] Dropping indexes...")
            session.execute(
                text(
                    """
                DROP INDEX IF EXISTS idx_users_organization_id;
                DROP INDEX IF EXISTS idx_roles_organization_id;
                DROP INDEX IF EXISTS idx_users_org_username;
                DROP INDEX IF EXISTS idx_roles_org_slug;
            """
                )
            )
            logger.info("✅ Indexes dropped")

            # Step 3: Clear organization assignments
            logger.info("\n[Step 3/5] Clearing organization assignments...")
            result = session.execute(
                text(
                    """
                UPDATE users SET organization_id = NULL;
            """
                )
            )
            users_cleared = result.rowcount

            result = session.execute(
                text(
                    """
                UPDATE roles SET organization_id = NULL;
            """
                )
            )
            roles_cleared = result.rowcount

            logger.info(f"✅ Cleared {users_cleared} users, {roles_cleared} roles")

            # Step 4: Delete default organization
            logger.info("\n[Step 4/5] Deleting default organization...")
            result = session.execute(
                text(
                    """
                DELETE FROM organizations WHERE slug = 'default';
            """
                )
            )
            logger.info("✅ Default organization deleted")

            # Step 5: Drop column (optional - commented out for safety)
            logger.info("\n[Step 5/5] Keeping organization_id column for future use...")
            logger.info("(To fully remove, run: ALTER TABLE users DROP COLUMN organization_id)")

        logger.info("\n" + "=" * 60)
        logger.info("✅ ROLLBACK COMPLETE")
        logger.info("=" * 60)
        logger.info(f"Users cleared: {users_cleared}")
        logger.info(f"Roles cleared: {roles_cleared}")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"\n❌ Rollback failed: {e}")
        raise
    finally:
        session.close()


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description="Migration validation and rollback tool")
    parser.add_argument("db_url", help="Database connection URL")
    parser.add_argument("--validate", action="store_true", help="Validate migration")
    parser.add_argument("--backup", action="store_true", help="Create database backup")
    parser.add_argument("--rollback", action="store_true", help="Rollback migration")

    args = parser.parse_args()

    if not any([args.validate, args.backup, args.rollback]):
        parser.print_help()
        sys.exit(1)

    try:
        if args.backup:
            backup_file = backup_database(args.db_url)
            print(f"\n✅ Backup created: {backup_file}")

        if args.validate:
            results = validate_migration(args.db_url)
            sys.exit(0 if not results["failed"] else 1)

        if args.rollback:
            rollback_migration(args.db_url)
            sys.exit(0)

    except Exception as e:
        logger.error(f"\n❌ Operation failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
