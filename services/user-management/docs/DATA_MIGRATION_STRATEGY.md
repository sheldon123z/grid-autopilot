# Data Migration Strategy - User Management System

**Document Version**: 1.0
**Date**: 2026-01-20
**Status**: Approved

---

## 1. Migration Approach Evaluation

### 1.1 Option A: Staged Migration (分阶段迁移)

**Approach**: Gradually introduce multi-tenancy by adding fields first, then migrating data in phases.

**Stages**:
1. Add `organization_id` column to all relevant tables (nullable initially)
2. Create default organization and assign existing data
3. Validate data integrity
4. Make `organization_id` non-nullable
5. Add indexes and constraints

**Pros**:
- ✅ Low risk - can rollback at each stage
- ✅ Minimal downtime - system stays operational
- ✅ Easy to validate at each step
- ✅ Can monitor impact on queries incrementally
- ✅ Allows gradual testing

**Cons**:
- ⏱️ Takes longer (multiple deployments)
- 🔄 Requires careful coordination
- 📊 Need to track migration state

### 1.2 Option B: Dual-Write Mode (双写模式)

**Approach**: Write to both old and new schemas simultaneously during transition.

**Process**:
1. Deploy code that writes to both schemas
2. Backfill historical data
3. Verify consistency
4. Switch reads to new schema
5. Remove old schema

**Pros**:
- ✅ Zero downtime migration
- ✅ Can instantly rollback by switching read source
- ✅ Validates new schema with real traffic

**Cons**:
- ❌ Complex code with dual-write logic
- ❌ Higher operational complexity
- ❌ Temporary performance overhead (2x writes)
- ❌ Risk of data inconsistency
- ❌ Requires extensive testing

### 1.3 Recommendation: **Staged Migration** ✅

**Decision**: Use staged migration for the following reasons:

1. **Lower Complexity**: Simpler to implement and maintain
2. **Better Validation**: Can verify each step thoroughly
3. **Easier Rollback**: Can rollback individual stages
4. **Adequate for Scale**: System is not at massive scale yet
5. **Cleaner Code**: No dual-write logic needed

**Risk Level**: LOW
**Downtime Required**: < 5 minutes (during final constraint addition)

---

## 2. Migration Stages Definition

### Stage 1: Schema Extension (Week 1, Day 1-2)

**Objective**: Add `organization_id` columns to all tables

**Tables to Modify**:
- `users` table
- `roles` table
- `permissions` table
- `audit_logs` table
- All business data tables (via shared migration pattern)

**Actions**:
```sql
-- Add nullable organization_id columns
ALTER TABLE users ADD COLUMN organization_id INTEGER;
ALTER TABLE roles ADD COLUMN organization_id INTEGER;
ALTER TABLE permissions ADD COLUMN organization_id INTEGER;
ALTER TABLE audit_logs ADD COLUMN organization_id INTEGER;

-- Add foreign key constraints (non-enforcing initially)
ALTER TABLE users ADD CONSTRAINT fk_users_organization
  FOREIGN KEY (organization_id) REFERENCES organizations(id)
  ON DELETE SET NULL DEFERRABLE INITIALLY DEFERRED;
```

**Validation Criteria**:
- ✅ All columns added successfully
- ✅ Schema matches design document
- ✅ No broken queries (NULLs handled gracefully)
- ✅ Application still functional

**Rollback**: `ALTER TABLE users DROP COLUMN organization_id;`

### Stage 2: Default Organization Creation (Week 1, Day 3)

**Objective**: Create default organization and assign existing users

**Actions**:
```sql
-- Create default organization
INSERT INTO organizations (name, slug, description, is_active)
VALUES ('Default Organization', 'default', 'Initial organization for existing users', true)
RETURNING id;

-- Update all existing users to default organization
UPDATE users SET organization_id = <default_org_id>
WHERE organization_id IS NULL;

UPDATE roles SET organization_id = <default_org_id>
WHERE organization_id IS NULL;
```

**Validation Criteria**:
- ✅ Default organization created (id stored)
- ✅ All existing users assigned to default org
- ✅ No NULL organization_ids remain
- ✅ Count matches: `SELECT COUNT(*) FROM users WHERE organization_id = <default_org_id>`

**Rollback**:
```sql
UPDATE users SET organization_id = NULL;
DELETE FROM organizations WHERE slug = 'default';
```

### Stage 3: Data Validation (Week 1, Day 4)

**Objective**: Verify data mapping integrity

**Validation Checks**:
```sql
-- Check 1: No orphaned users
SELECT COUNT(*) FROM users WHERE organization_id NOT IN (SELECT id FROM organizations);
-- Expected: 0

-- Check 2: All users have organization
SELECT COUNT(*) FROM users WHERE organization_id IS NULL;
-- Expected: 0

-- Check 3: Referential integrity
SELECT u.id, u.username, o.name
FROM users u
LEFT JOIN organizations o ON u.organization_id = o.id
WHERE o.id IS NULL;
-- Expected: Empty result

-- Check 4: Count consistency
SELECT
  (SELECT COUNT(*) FROM users) as total_users,
  (SELECT COUNT(*) FROM users WHERE organization_id IS NOT NULL) as assigned_users;
-- Expected: total_users = assigned_users
```

**Acceptance**: All validation queries pass

### Stage 4: Constraint Enforcement (Week 1, Day 5)

**Objective**: Make `organization_id` non-nullable and add indexes

**Actions**:
```sql
-- Make NOT NULL (requires brief downtime ~1-2 mins)
ALTER TABLE users ALTER COLUMN organization_id SET NOT NULL;
ALTER TABLE roles ALTER COLUMN organization_id SET NOT NULL;

-- Add indexes for performance
CREATE INDEX idx_users_organization_id ON users(organization_id);
CREATE INDEX idx_roles_organization_id ON roles(organization_id);
CREATE INDEX idx_audit_logs_organization_id ON audit_logs(organization_id);

-- Add composite indexes for common queries
CREATE INDEX idx_users_org_username ON users(organization_id, username);
CREATE INDEX idx_roles_org_slug ON roles(organization_id, slug);
```

**Validation Criteria**:
- ✅ NOT NULL constraints active
- ✅ Indexes created successfully
- ✅ Query performance improved (verify with EXPLAIN ANALYZE)

**Rollback**:
```sql
ALTER TABLE users ALTER COLUMN organization_id DROP NOT NULL;
DROP INDEX idx_users_organization_id;
```

### Stage 5: Application Deployment (Week 2, Day 1-2)

**Objective**: Deploy updated application code with multi-tenant logic

**Actions**:
1. Deploy backend with organization filtering
2. Deploy frontend with organization selector
3. Enable multi-tenant mode in config
4. Monitor error rates and query performance

**Validation Criteria**:
- ✅ Users can switch organizations
- ✅ Data isolation verified (cross-org access blocked)
- ✅ Performance within acceptable range (<20% degradation)
- ✅ No authentication errors

---

## 3. Risk Assessment and Mitigation

### 3.1 Data Loss Risk

**Risk**: Migration script fails mid-execution, losing data

**Probability**: LOW
**Impact**: CRITICAL

**Mitigation**:
1. Full database backup before Stage 1 (`pg_dump`)
2. Test migration on staging with production-like data
3. Use transactions for atomic operations
4. Implement idempotent migration scripts
5. Maintain rollback scripts for each stage

### 3.2 Performance Degradation

**Risk**: Queries slow down significantly after adding `organization_id` filtering

**Probability**: MEDIUM
**Impact**: HIGH

**Mitigation**:
1. Add indexes immediately after data migration (Stage 4)
2. Use EXPLAIN ANALYZE to verify query plans
3. Monitor query performance in staging
4. Optimize slow queries before production
5. Have connection pooling ready

**Expected Impact**:
- Read queries: +10-20% latency (acceptable with indexes)
- Write queries: +5-10% latency (minimal impact)
- Login queries: <500ms (critical path optimized)

### 3.3 Application Downtime

**Risk**: Extended downtime during migration

**Probability**: LOW
**Impact**: MEDIUM

**Mitigation**:
1. Stages 1-3: Zero downtime (columns nullable)
2. Stage 4: < 5 minutes downtime (NOT NULL constraint)
3. Schedule maintenance window for Stage 4
4. Prepare rollback plan for quick recovery

### 3.4 Data Inconsistency

**Risk**: Users end up in wrong organizations or orphaned

**Probability**: LOW
**Impact**: HIGH

**Mitigation**:
1. Comprehensive validation after each stage
2. Default organization strategy (all existing users → default)
3. Admin tool to reassign users if needed
4. Audit trail of all migrations

---

## 4. Rollback Plan

### 4.1 Stage-Specific Rollback

Each stage has a specific rollback procedure (documented above in each stage).

### 4.2 Complete Rollback

If full rollback is needed:

```sql
-- 1. Remove constraints
ALTER TABLE users ALTER COLUMN organization_id DROP NOT NULL;

-- 2. Drop indexes
DROP INDEX IF EXISTS idx_users_organization_id;
DROP INDEX IF EXISTS idx_roles_organization_id;
DROP INDEX IF EXISTS idx_users_org_username;

-- 3. Clear organization assignments
UPDATE users SET organization_id = NULL;
UPDATE roles SET organization_id = NULL;

-- 4. Delete default organization
DELETE FROM organizations WHERE slug = 'default';

-- 5. Drop columns (optional - can keep for future retry)
ALTER TABLE users DROP COLUMN organization_id;
ALTER TABLE roles DROP COLUMN organization_id;
```

### 4.3 Rollback Triggers

Trigger rollback if:
- ❌ Data validation fails (orphaned records found)
- ❌ Performance degradation > 50%
- ❌ Error rate > 5% after deployment
- ❌ Critical functionality broken
- ❌ Security vulnerability discovered

---

## 5. Validation and Testing Plan

### 5.1 Pre-Migration Validation

Before starting migration:
- [x] Backup verified and restorable
- [x] Staging environment ready
- [x] Migration scripts reviewed
- [x] Rollback plan documented
- [x] Team notified of maintenance window

### 5.2 Post-Stage Validation

After each stage:
- Run SQL validation queries
- Check application logs for errors
- Verify query performance (EXPLAIN ANALYZE)
- Test critical user flows (login, CRUD operations)
- Confirm data counts match expectations

### 5.3 End-to-End Testing

After full migration:
- User can login and see correct organization
- Admin can create users in different orgs
- Data isolation verified (no cross-org access)
- Performance benchmarks meet targets
- All features functional

---

## 6. Timeline

| Stage | Duration | Downtime | Dependencies |
|-------|----------|----------|--------------|
| 1. Schema Extension | 2 days | 0 min | - |
| 2. Default Org Creation | 1 day | 0 min | Stage 1 |
| 3. Data Validation | 1 day | 0 min | Stage 2 |
| 4. Constraint Enforcement | 1 day | 5 min | Stage 3 |
| 5. Application Deployment | 2 days | 0 min | Stage 4 |
| **Total** | **7 days** | **5 min** | - |

**Recommended Schedule**:
- Week 1 Mon-Tue: Stage 1 (schema)
- Week 1 Wed: Stage 2 (data)
- Week 1 Thu: Stage 3 (validation)
- Week 1 Fri: Stage 4 (constraints) - **Maintenance Window**
- Week 2 Mon-Tue: Stage 5 (deployment)

---

## 7. Success Criteria

Migration is considered successful when:

✅ All existing users assigned to organizations
✅ No data loss (record counts match)
✅ Query performance within acceptable range (<20% degradation)
✅ Data isolation verified (cross-org access blocked)
✅ Application fully functional with multi-tenant mode
✅ Rollback capability verified and documented
✅ Team trained on new multi-tenant features

---

## Appendix A: Migration Script Template

```python
# scripts/migrate_to_multi_tenant.py
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

class MultiTenantMigration:
    def __init__(self, db_url: str):
        self.engine = create_engine(db_url)
        self.session = Session(self.engine)

    def stage_1_add_columns(self):
        """Add organization_id columns to all tables."""
        logger.info("Starting Stage 1: Schema Extension")
        with self.session.begin():
            self.session.execute(text("""
                ALTER TABLE users ADD COLUMN IF NOT EXISTS organization_id INTEGER;
                ALTER TABLE roles ADD COLUMN IF NOT EXISTS organization_id INTEGER;
            """))
        logger.info("Stage 1 complete")

    def stage_2_create_default_org(self):
        """Create default organization and assign users."""
        logger.info("Starting Stage 2: Default Organization")
        with self.session.begin():
            result = self.session.execute(text("""
                INSERT INTO organizations (name, slug, description, is_active)
                VALUES ('Default Organization', 'default', 'Initial organization', true)
                ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name
                RETURNING id;
            """))
            org_id = result.scalar()

            self.session.execute(text(f"""
                UPDATE users SET organization_id = {org_id}
                WHERE organization_id IS NULL;
            """))
        logger.info(f"Stage 2 complete, org_id={org_id}")
        return org_id

    def stage_3_validate(self):
        """Validate data integrity."""
        logger.info("Starting Stage 3: Validation")
        with self.session.begin():
            orphaned = self.session.execute(text("""
                SELECT COUNT(*) FROM users WHERE organization_id IS NULL;
            """)).scalar()

            if orphaned > 0:
                raise ValueError(f"Found {orphaned} users without organization!")
        logger.info("Stage 3 complete, validation passed")

    def stage_4_add_constraints(self):
        """Add NOT NULL constraints and indexes."""
        logger.info("Starting Stage 4: Constraints")
        with self.session.begin():
            self.session.execute(text("""
                ALTER TABLE users ALTER COLUMN organization_id SET NOT NULL;
                CREATE INDEX IF NOT EXISTS idx_users_organization_id ON users(organization_id);
            """))
        logger.info("Stage 4 complete")

if __name__ == "__main__":
    migration = MultiTenantMigration("postgresql://localhost/grid_autopilot")
    migration.stage_1_add_columns()
    migration.stage_2_create_default_org()
    migration.stage_3_validate()
    migration.stage_4_add_constraints()
```

---

**Document Status**: ✅ Approved for Implementation
**Next Review Date**: After Stage 3 completion
