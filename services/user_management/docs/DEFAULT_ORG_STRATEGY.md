# Default Organization Creation Strategy

**Document Version**: 1.0
**Date**: 2026-01-20
**Status**: Approved

---

## 1. Strategy Options Evaluation

### Option A: Single Default Organization (推荐)

**Approach**: Create one "Default Organization" and assign all existing users to it.

**Characteristics**:
- All existing users belong to same organization initially
- Admins can later create new organizations and reassign users
- Simple and predictable
- Minimal risk

**Pros**:
- ✅ Simple to implement and understand
- ✅ Low risk of data loss or misconfiguration
- ✅ Easy to validate (all users → one org)
- ✅ Clear admin workflow for reorganization
- ✅ Reversible (can split later)

**Cons**:
- ⏱️ Requires manual reassignment if users should be in different orgs
- 📊 Initial state may not match actual organizational structure

### Option B: Auto-Grouping by User Characteristics

**Approach**: Automatically assign users to different organizations based on attributes (e.g., email domain, user type, location).

**Example Rules**:
- Users with email `@substation-a.com` → Organization "Substation A"
- Users with email `@substation-b.com` → Organization "Substation B"
- Users with role "regional_admin" → Organization "Regional HQ"

**Pros**:
- ✅ More accurate initial organization structure
- ✅ Reduces manual reassignment work
- ✅ Leverages existing data

**Cons**:
- ❌ Complex logic with edge cases
- ❌ Risk of misclassification
- ❌ Harder to validate
- ❌ May create orphaned users if rules incomplete
- ❌ Requires detailed knowledge of current user base

---

## 2. Recommendation: Single Default Organization ✅

**Decision**: Use single default organization strategy.

**Rationale**:
1. **Safety First**: Minimal risk of data loss or misconfiguration
2. **Clear State**: All users start in known state
3. **Flexibility**: Admins can reorganize as needed
4. **Simplicity**: Easy to implement, test, and validate
5. **Auditability**: Clear audit trail of who moved where

**Risk Level**: LOW
**Complexity**: LOW

---

## 3. Implementation Plan

### 3.1 Default Organization Specification

**Organization Details**:
```json
{
  "name": "Default Organization",
  "slug": "default",
  "description": "Initial organization for existing users. Administrators can create additional organizations and reassign users as needed.",
  "is_active": true,
  "settings": {
    "is_default": true,
    "created_by_migration": true,
    "migration_date": "2026-01-20"
  }
}
```

**Properties**:
- **Cannot be deleted**: Protected in application logic
- **Always active**: Required for system operation
- **Special flag**: `is_default: true` in settings
- **Audit trail**: Migration metadata preserved

### 3.2 Data Mapping Rules

**Rule 1: All Existing Users**
```sql
-- Assign all users without organization to default
UPDATE users
SET organization_id = (SELECT id FROM organizations WHERE slug = 'default')
WHERE organization_id IS NULL;
```

**Rule 2: All Existing Roles**
```sql
-- Assign all roles without organization to default
UPDATE roles
SET organization_id = (SELECT id FROM organizations WHERE slug = 'default')
WHERE organization_id IS NULL;
```

**Rule 3: All Existing Data**
```sql
-- Apply to all business tables (example: device_data)
UPDATE device_data
SET organization_id = (SELECT id FROM organizations WHERE slug = 'default')
WHERE organization_id IS NULL;
```

**Validation Rule**: After migration, no records should have NULL `organization_id`.

### 3.3 Migration Script

```python
# scripts/create_default_organization.py
"""
Create default organization and assign existing users.
"""
import logging
from datetime import datetime
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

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
            result = session.execute(text("""
                SELECT id FROM organizations WHERE slug = 'default';
            """))
            existing = result.scalar()

            if existing:
                logger.info(f"Default organization already exists (id={existing})")
                return existing

            # Create default organization
            logger.info("Creating default organization...")
            result = session.execute(text("""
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
                    '{"is_default": true, "created_by_migration": true, "migration_date": "2026-01-20"}'::jsonb,
                    NOW(),
                    NOW()
                )
                RETURNING id;
            """))
            org_id = result.scalar()

            logger.info(f"Default organization created (id={org_id})")
            return org_id

    except Exception as e:
        logger.error(f"Failed to create default organization: {e}")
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
            result = session.execute(text("""
                SELECT COUNT(*) FROM users WHERE organization_id IS NULL;
            """))
            unassigned_count = result.scalar()

            logger.info(f"Found {unassigned_count} users without organization")

            if unassigned_count == 0:
                logger.info("No users to assign")
                return {"users_assigned": 0, "roles_assigned": 0}

            # Assign users
            logger.info(f"Assigning users to default organization (id={org_id})...")
            result = session.execute(text(f"""
                UPDATE users
                SET organization_id = {org_id}, updated_at = NOW()
                WHERE organization_id IS NULL;
            """))
            users_assigned = result.rowcount

            # Assign roles
            logger.info(f"Assigning roles to default organization (id={org_id})...")
            result = session.execute(text(f"""
                UPDATE roles
                SET organization_id = {org_id}, updated_at = NOW()
                WHERE organization_id IS NULL;
            """))
            roles_assigned = result.rowcount

            # Verify no orphans
            result = session.execute(text("""
                SELECT COUNT(*) FROM users WHERE organization_id IS NULL;
            """))
            remaining = result.scalar()

            if remaining > 0:
                raise ValueError(f"Still have {remaining} users without organization!")

            logger.info(f"Assignment complete: {users_assigned} users, {roles_assigned} roles")

            return {
                "users_assigned": users_assigned,
                "roles_assigned": roles_assigned,
                "organization_id": org_id
            }

    except Exception as e:
        logger.error(f"Failed to assign users to default organization: {e}")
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
            # Check for orphaned users
            result = session.execute(text("""
                SELECT COUNT(*) FROM users WHERE organization_id IS NULL;
            """))
            orphaned_users = result.scalar()

            if orphaned_users > 0:
                raise ValueError(f"Found {orphaned_users} users without organization!")

            # Check for invalid org references
            result = session.execute(text("""
                SELECT COUNT(*)
                FROM users u
                WHERE u.organization_id NOT IN (SELECT id FROM organizations);
            """))
            invalid_refs = result.scalar()

            if invalid_refs > 0:
                raise ValueError(f"Found {invalid_refs} users with invalid organization_id!")

            # Get assignment summary
            result = session.execute(text("""
                SELECT o.name, COUNT(u.id) as user_count
                FROM organizations o
                LEFT JOIN users u ON u.organization_id = o.id
                GROUP BY o.id, o.name
                ORDER BY user_count DESC;
            """))
            summary = result.fetchall()

            logger.info("Organization assignment summary:")
            for org_name, user_count in summary:
                logger.info(f"  {org_name}: {user_count} users")

            logger.info("✅ Validation passed")
            return True

    except Exception as e:
        logger.error(f"Validation failed: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO)

    if len(sys.argv) < 2:
        print("Usage: python create_default_organization.py <db_url>")
        sys.exit(1)

    db_url = sys.argv[1]

    # Step 1: Create default organization
    org_id = create_default_organization(db_url)

    # Step 2: Assign users
    result = assign_users_to_default_org(db_url, org_id)
    print(f"✅ Assigned {result['users_assigned']} users and {result['roles_assigned']} roles")

    # Step 3: Validate
    validate_default_org_assignment(db_url)
    print("✅ All validations passed")
```

---

## 4. User Reassignment Tool

After migration, administrators need a tool to reassign users to proper organizations.

### 4.1 Admin UI Requirements

**Features**:
- View all users in default organization
- Bulk select users for reassignment
- Create new organizations
- Move users to new/existing organizations
- Audit trail of all movements

**Workflow**:
1. Admin creates new organization (e.g., "Substation A")
2. Admin filters users by criteria (email, role, etc.)
3. Admin selects users to move
4. Admin confirms reassignment
5. System updates organization_id and logs audit

### 4.2 CLI Tool for Bulk Reassignment

```python
# scripts/reassign_users.py
"""
CLI tool for bulk user reassignment.
"""
import click
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

@click.command()
@click.option('--db-url', required=True, help='Database connection URL')
@click.option('--from-org', required=True, help='Source organization slug')
@click.option('--to-org', required=True, help='Target organization slug')
@click.option('--filter-email', help='Filter users by email pattern (e.g., %@substation-a.com)')
@click.option('--dry-run', is_flag=True, help='Preview without executing')
def reassign_users(db_url, from_org, to_org, filter_email, dry_run):
    """Reassign users from one organization to another."""
    engine = create_engine(db_url)
    session = Session(engine)

    try:
        # Get organization IDs
        result = session.execute(text(f"""
            SELECT id FROM organizations WHERE slug = '{from_org}';
        """))
        from_org_id = result.scalar()

        result = session.execute(text(f"""
            SELECT id FROM organizations WHERE slug = '{to_org}';
        """))
        to_org_id = result.scalar()

        if not from_org_id or not to_org_id:
            click.echo("❌ Source or target organization not found")
            return

        # Build query
        query = f"SELECT id, username, email FROM users WHERE organization_id = {from_org_id}"
        if filter_email:
            query += f" AND email LIKE '{filter_email}'"

        result = session.execute(text(query))
        users = result.fetchall()

        click.echo(f"Found {len(users)} users to reassign:")
        for user_id, username, email in users:
            click.echo(f"  - {username} ({email})")

        if dry_run:
            click.echo("\n[DRY RUN] No changes made")
            return

        if not click.confirm(f"\nReassign {len(users)} users from '{from_org}' to '{to_org}'?"):
            click.echo("Cancelled")
            return

        # Execute reassignment
        with session.begin():
            user_ids = [user[0] for user in users]
            session.execute(text(f"""
                UPDATE users
                SET organization_id = {to_org_id}, updated_at = NOW()
                WHERE id = ANY(ARRAY{user_ids}::UUID[]);
            """))

            # Log audit
            for user_id in user_ids:
                session.execute(text(f"""
                    INSERT INTO audit_logs (
                        user_id, action, resource_type, resource_id,
                        old_values, new_values, created_at
                    )
                    VALUES (
                        '{user_id}', 'reassign_organization', 'user', '{user_id}',
                        '{{"organization_id": {from_org_id}}}'::jsonb,
                        '{{"organization_id": {to_org_id}}}'::jsonb,
                        NOW()
                    );
                """))

        click.echo(f"✅ Successfully reassigned {len(users)} users")

    finally:
        session.close()

if __name__ == "__main__":
    reassign_users()
```

**Usage Example**:
```bash
# Preview reassignment
python reassign_users.py \
  --db-url postgresql://localhost/grid_autopilot \
  --from-org default \
  --to-org substation-a \
  --filter-email '%@substation-a.com' \
  --dry-run

# Execute reassignment
python reassign_users.py \
  --db-url postgresql://localhost/grid_autopilot \
  --from-org default \
  --to-org substation-a \
  --filter-email '%@substation-a.com'
```

---

## 5. Rollback Plan

If default organization strategy needs to be reversed:

```sql
-- Step 1: Backup current state
CREATE TABLE users_backup AS SELECT * FROM users;

-- Step 2: Clear organization assignments
UPDATE users SET organization_id = NULL;
UPDATE roles SET organization_id = NULL;

-- Step 3: Delete default organization (optional)
DELETE FROM organizations WHERE slug = 'default';

-- Step 4: Restore from backup if needed
INSERT INTO users SELECT * FROM users_backup ON CONFLICT DO NOTHING;
```

---

## 6. Success Criteria

Default organization strategy is successful when:

✅ Default organization created with proper metadata
✅ All existing users assigned to default organization
✅ No orphaned users (organization_id IS NULL)
✅ All foreign key constraints valid
✅ Admin tool available for reassignment
✅ Audit trail complete
✅ Documentation updated

---

## 7. Timeline

| Task | Duration | Owner |
|------|----------|-------|
| Write migration script | 0.5 day | Backend Dev |
| Test on staging | 0.5 day | QA |
| Execute migration | 1 hour | DevOps |
| Validate results | 2 hours | QA |
| Document results | 1 hour | Backend Dev |
| **Total** | **2 days** | - |

---

**Document Status**: ✅ Approved for Implementation
**Implementation Date**: Week 1, Day 3 (per DATA_MIGRATION_STRATEGY.md)
